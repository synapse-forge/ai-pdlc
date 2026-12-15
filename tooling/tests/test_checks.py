"""Preflight and Use Case L0/L1 regressions; no L2/L3 execution is claimed."""

import copy
import json
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator, FormatChecker, ValidationError
import yaml

from checks_preflight import ConfigurationError, load_yaml, preflight, schema_family, validate_configuration


PACKAGE = Path(__file__).resolve().parents[2] / 'templates' / 'use-case'
SCHEMA = json.loads((PACKAGE / 'schema.json').read_text(encoding='utf-8'))
META = json.loads((PACKAGE / 'checks-schema.json').read_text(encoding='utf-8'))
CONFIG = load_yaml(PACKAGE / 'checks.yaml')[0]
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


class PreflightTests(unittest.TestCase):
    def test_current_package(self):
        preflight(PACKAGE)

    def test_family_contract_rejects_optional_or_unfixed_membership(self):
        for mutation in ('optional header', 'optional family', 'unknown family', 'missing const',
                         'alternative const', 'alternative required', 'nullable header'):
            schema = copy.deepcopy(SCHEMA)
            header = schema['$defs']['header']
            family = header['properties']['family']
            if mutation == 'optional header':
                schema['required'].remove('header')
            elif mutation == 'optional family':
                header['required'].remove('family')
            elif mutation == 'unknown family':
                family['const'] = 'invented'
            elif mutation == 'missing const':
                header['properties']['family'] = {'enum': ['scenario', 'catalog']}
            elif mutation == 'alternative const':
                header['properties']['family'] = {'anyOf': [family.copy(), {'type': 'string'}]}
            elif mutation == 'alternative required':
                header['required'].remove('family')
                header['anyOf'] = [{'required': ['family']}, {}]
            elif mutation == 'nullable header':
                header['type'] = ['object', 'null']
            with self.subTest(mutation=mutation), self.assertRaises(ConfigurationError):
                validate_configuration(schema, META, CONFIG)

    def test_family_contract_supports_local_refs_and_unconditional_allof(self):
        for family in ('scenario', 'catalog', 'scoped_specification', 'context_and_rationale'):
            schema = copy.deepcopy(SCHEMA)
            schema['$defs']['header']['properties']['family'] = {'allOf': [{'const': family}]}
            with self.subTest(family=family):
                self.assertEqual(schema_family(schema), family)
                validate_configuration(schema, META, CONFIG)

    def test_seed_family_is_checked_by_package_preflight(self):
        with tempfile.TemporaryDirectory() as temp:
            package = Path(temp) / 'package'
            shutil.copytree(PACKAGE, package)
            original = load_yaml(package / 'template.yaml')[0]
            for value in ('{{catalog}}', '{{family}}', 'scenario', None):
                seed = copy.deepcopy(original)
                seed['header']['family'] = value
                (package / 'template.yaml').write_text(yaml.safe_dump(seed), encoding='utf-8')
                with self.subTest(value=value), self.assertRaisesRegex(ConfigurationError, 'family marker'):
                    preflight(package)
            (package / 'template.yaml').write_text(yaml.safe_dump(original), encoding='utf-8')
            preflight(package)

    def test_invalid_configurations(self):
        mutations = {}
        c = copy.deepcopy(CONFIG)
        c['checks'].append(copy.deepcopy(c['checks'][0]))
        mutations['duplicate ID'] = c
        c = copy.deepcopy(CONFIG)
        del c['operations']['unique']
        mutations['missing operation definition'] = c
        c = copy.deepcopy(CONFIG)
        c['schema_ref'] = 'urn:other-package'
        mutations['wrong schema reference'] = c
        for field, value, name in (
            ('values', 'missing', 'unknown collection'),
            ('operation', 'invented', 'unknown operation'),
            ('invented', True, 'unknown parameter'),
        ):
            c = copy.deepcopy(CONFIG)
            c['checks'][0][field] = value
            mutations[name] = c
        for path, name in (
            ('$.header.nonexistent', 'missing property'),
            ('$.use_case.actors[0].id', 'unsupported array index'),
            ('$.header.author[*]', 'wildcard on scalar'),
            ('$.use_case.actors[*].id', 'multiple values for scalar parameter'),
        ):
            c = copy.deepcopy(CONFIG)
            c['checks'][1]['left'] = path
            mutations[name] = c
        c = copy.deepcopy(CONFIG)
        c['collections']['local_ids'] = ['$.use_case.actors[*]']
        mutations['object used as scalar collection'] = c
        c = copy.deepcopy(CONFIG)
        next(x for x in c['checks'] if x['operation'] == 'review_if_empty')['select'] = '$.header.author'
        mutations['scalar used as array'] = c
        c = copy.deepcopy(CONFIG)
        next(x for x in c['checks'] if x['operation'] == 'reachable_groups')['members'] = 'steps[*].missing'
        mutations['unresolvable relative path'] = c
        c = copy.deepcopy(CONFIG)
        c['format'] = 'ai-pdlc-checks/future'
        mutations['unsupported format'] = c
        for name, config in mutations.items():
            with self.subTest(name=name):
                with self.assertRaises((ConfigurationError, ValidationError)):
                    validate_configuration(SCHEMA, META, config)

    def test_non_json_yaml_rejected(self):
        cases = ['a: 1\na: 2', 'a: &x [1]\nb: *x', 'a: !invented x',
                 'a: .nan', '1: value', 'a: !!timestamp 2026-12-11']
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'probe.yaml'
            for content in cases:
                with self.subTest(content=content):
                    path.write_text(content, encoding='utf-8')
                    with self.assertRaises((ValueError, yaml.YAMLError)):
                        load_yaml(path)

    def test_cli_outputs_configuration_only(self):
        tool = Path(__file__).resolve().parents[1] / 'checks_preflight.py'
        for path, code, status in ((PACKAGE, 0, 'pass'), (PACKAGE / 'missing', 2, 'error')):
            result = subprocess.run([sys.executable, str(tool), str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, code, result.stderr)
            output = json.loads(result.stdout)
            self.assertEqual(output['configuration'], status)
            self.assertNotIn('L2', output)


class PackageTests(unittest.TestCase):
    def test_examples_l0_l1(self):
        for path in sorted((PACKAGE / 'examples').glob('*.yaml')):
            for number, doc in enumerate(load_yaml(path), 1):
                with self.subTest(file=path.name, number=number):
                    expected_error = path.name == 'invalid.yaml' and number in {1, 2, 3, 4, 19}
                    self.assertEqual(bool(list(VALIDATOR.iter_errors(doc))), expected_error)
                    self.assertEqual(doc['header']['schema_ref'], SCHEMA['$id'])
                    self.assertEqual(doc['header']['template_version'], SCHEMA['$defs']['header']['properties']['template_version']['const'])

    def test_seed_markers_and_text_boundaries(self):
        def strings(value):
            if isinstance(value, str):
                yield value
            elif isinstance(value, dict):
                for child in value.values():
                    yield from strings(child)
            elif isinstance(value, list):
                for child in value:
                    yield from strings(child)
        seed = load_yaml(PACKAGE / 'template.yaml')[0]
        markers = set(strings(seed))
        self.assertEqual(markers, set(SCHEMA['$defs']['text']['not']['enum']))
        doc = load_yaml(PACKAGE / 'examples' / 'valid-export.yaml')[0]
        for marker in sorted(markers):
            with self.subTest(marker=marker):
                doc['use_case']['main_flow']['steps'][0]['action'] = marker
                self.assertFalse(VALIDATOR.is_valid(doc))
        for text, accepted in (("Display '{{title}}' literally.", True),
                               ('{{customer_name}}', True), ('', False), ('   ', False)):
            with self.subTest(text=text):
                doc['use_case']['main_flow']['steps'][0]['action'] = text
                self.assertEqual(VALIDATOR.is_valid(doc), accepted)

    def test_markers_in_metadata_and_optional_text(self):
        for path, marker in ((('header', 'author'), '{{author}}'),
                             (('header', 'producer'), '{{producer}}'),
                             (('header', 'revision'), '{{artifact_revision}}'),
                             (('use_case', 'goal'), '{{optional_goal_clarification}}'),
                             (('use_case', 'scope'), '{{system_boundary}}')):
            doc = load_yaml(PACKAGE / 'examples' / 'valid-export.yaml')[0]
            doc[path[0]][path[1]] = marker
            with self.subTest(path=path):
                self.assertFalse(VALIDATOR.is_valid(doc))

    def test_calendar_date_assertions(self):
        doc = load_yaml(PACKAGE / 'examples' / 'valid-export.yaml')[0]
        doc['header']['updated_at'] = '2026-02-30'
        self.assertFalse(VALIDATOR.is_valid(doc))


if __name__ == '__main__':
    unittest.main()
