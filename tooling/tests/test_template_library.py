"""Package boundaries and synthetic routing; no real source/model quality claims."""

from copy import deepcopy
import json
import re
import unittest

from checks_preflight import preflight, validate_configuration, ConfigurationError
from validate_artifact import validate_document
from validate_records import FRAMEWORK, PACKAGES, PRODUCERS, package_for, read, save
from trace_catalog import element_ids, validate_links, rebuild_projection
from orchestrate import run
import test_file_orchestration as fixtures


NEW = sorted(set(PACKAGES) - {'use_case', 'project_context', 'scoped_specification'})


def document(kind):
    return deepcopy(read(package_for(kind) / 'examples/valid.yaml'))


def local(kind, value):
    package = package_for(kind)
    checks = []
    validate_document(value, read(package / 'schema.json'), read(package / 'checks.yaml'), checks)
    return {entry['result'] for entry in checks}


class PackageTests(unittest.TestCase):
    def test_registry_routes_and_assignment_versions_match_packages(self):
        text = (FRAMEWORK / 'templates/TEMPLATE-RULES.md').read_text(encoding='utf-8')
        rows = re.findall(r'^\| \[[^\]]+\]\(([^/]+)/[^)]+\) ([\d.]+) \| `([^`]+)` \| ([^|]+) \|$', text, re.M)
        registry = {folder: (version, family, route.strip()) for folder, version, family, route in rows}
        self.assertEqual(len(rows), len(registry))
        self.assertEqual(set(registry), set(PACKAGES.values()))
        versions = {}
        for kind, folder in PACKAGES.items():
            header = read(package_for(kind) / 'schema.json')['$defs']['header']['properties']
            version, family, route = registry[folder]
            self.assertEqual((version, family), (header['template_version']['const'], header['family']['const']))
            if kind in PRODUCERS:
                self.assertEqual(route, PRODUCERS[kind])
                versions[kind] = version
            else:
                self.assertTrue(route.startswith('Producer not implemented'))
        alternatives = read(FRAMEWORK / 'schemas/records.schema.json')['$defs']['assignment']['properties']['packages']['items']['oneOf']
        assigned = {a['properties']['artifact_type']['const']: a['properties']['template_version']['const'] for a in alternatives}
        self.assertEqual(assigned, versions)

    def test_examples_and_declared_target_rules(self):
        for kind in NEW:
            with self.subTest(kind=kind):
                package = package_for(kind)
                preflight(package)
                for name, result in [('valid', 'incomplete' if kind in ('interface_contract', 'design_tokens') else 'pass'),
                                     ('valid-draft', 'incomplete'), ('invalid', 'error')]:
                    outcomes = local(kind, read(package / 'examples' / (name + '.yaml')))
                    self.assertIn(result, outcomes)
                    if result != 'error':
                        self.assertNotIn('error', outcomes)

    def test_schema_rejects_unrecognized_content_for_every_package(self):
        for kind in NEW:
            with self.subTest(kind=kind):
                value = document(kind)
                value[kind]['imagined_rule'] = True
                self.assertEqual(local(kind, value), {'error'})

    def test_null_requires_exact_question_for_every_package(self):
        for kind in NEW:
            with self.subTest(kind=kind):
                value = document(kind)
                value[kind]['scope'] = None
                self.assertIn('error', local(kind, value))

    def test_glossary_language_is_unique_within_concept_not_across_concepts(self):
        value = document('glossary')
        first = value['glossary']['terms'][0]
        second = deepcopy(first)
        second['id'] = 'TERM-2'; second['labels'][0]['id'] = 'LABEL-2'
        value['glossary']['terms'].append(second)
        for identity in ('TERM-2', 'LABEL-2'):
            value['header']['traceability'].append({**value['header']['traceability'][0], 'from': identity})
        self.assertEqual(local('glossary', value), {'pass'})
        first['labels'].append({**first['labels'][0], 'id': 'LABEL-3'})
        value['header']['traceability'].append({**value['header']['traceability'][0], 'from': 'LABEL-3'})
        self.assertIn('error', local('glossary', value))

    def test_local_reference_types_and_duplicate_keys(self):
        cases = [
            ('domain_model', lambda b: b['relationships'][0].update(target='STATE-1')),
            ('metric', lambda b: b['metrics'][0]['inputs'][1].update(name='completed')),
            ('architecture_decision', lambda b: b.update(selected_option='MISSING')),
            ('architecture_specification', lambda b: b['connections'][0].update(target='ARCH-RULE-1')),
            ('navigation_specification', lambda b: b['transitions'][0].update(target='NAV-1')),
            ('delivery_plan', lambda b: b['stages'][0].update(depends_on=['DEL-2'])),
        ]
        for kind, mutate in cases:
            with self.subTest(kind=kind):
                value = document(kind); mutate(value[kind])
                self.assertIn('error', local(kind, value))

    def test_unique_within_preflight_rejects_unknown_selector_and_old_dialect(self):
        package = package_for('glossary')
        schema, meta, config = [read(package / n) for n in ('schema.json', 'checks-schema.json', 'checks.yaml')]
        config['checks'][-1]['key'] = 'missing[*].name'
        with self.assertRaises(ConfigurationError):
            validate_configuration(schema, meta, config)
        config['checks'][-1]['key'] = 'labels[*].language'
        config['format'] = 'ai-pdlc-checks/0.3'; meta['properties']['format']['const'] = config['format']
        with self.assertRaises(ConfigurationError):
            validate_configuration(schema, meta, config)

    def test_message_key_is_unique_per_language(self):
        value = document('system_message')
        second = deepcopy(value['system_message']['messages'][0]); second['id'] = 'MSG-2'
        value['system_message']['messages'].append(second)
        value['header']['traceability'].append({**value['header']['traceability'][0], 'from': 'MSG-2'})
        self.assertIn('error', local('system_message', value))
        second['language'] = 'fr'; second['text'] = 'Cette ressource est indisponible.'
        self.assertEqual(local('system_message', value), {'pass'})

    def test_native_json_schema_errors_dependencies_and_literal_nulls(self):
        value = document('data_schema'); body = value['data_schema']
        native = json.loads(body['content'])
        native['properties']['reservationId']['default'] = None
        native['examples'] = [{'$ref': 'literal-data-not-a-schema-reference'}]
        body['content'] = json.dumps(native)
        self.assertEqual(local('data_schema', value), {'pass'})
        native['properties']['reservationId']['$ref'] = '#/$defs/missing'
        body['content'] = json.dumps(native)
        self.assertIn('error', local('data_schema', value))
        native['properties']['reservationId']['$ref'] = 'https://example.invalid/schema'
        body['content'] = json.dumps(native)
        self.assertEqual(local('data_schema', value), {'pass', 'incomplete'})
        native['properties']['reservationId'] = {'$id': 'nested', '$ref': '#/$defs/local', '$defs': {'local': {'type': 'string'}}}
        body['content'] = json.dumps(native)
        self.assertEqual(local('data_schema', value), {'pass', 'incomplete'})
        body['content'] = '{"type":"string","type":"number"}'
        self.assertIn('error', local('data_schema', value))
        value = document('data_schema'); body = value['data_schema']
        body['content'] = json.dumps({'$schema': 'https://json-schema.org/draft/2020-12/schema',
                                      'title': 'Not a schema', '$ref': '#/title'})
        body['bindings'] = body['bindings'][:1]
        value['header']['traceability'] = value['header']['traceability'][:1]
        self.assertIn('error', local('data_schema', value))
        body['content'] = 'false'
        self.assertEqual(local('data_schema', value), {'pass'})
        body['content'] = json.dumps({'$schema': 'https://json-schema.org/draft/2020-12/schema',
                                      '$defs': {'space name': {'type': 'string'}}, '$ref': '#/$defs/space%20name'})
        self.assertEqual(local('data_schema', value), {'pass'})

    def test_native_bindings_reject_missing_and_invalid_pointer_escapes(self):
        for kind in ('data_schema', 'interface_contract', 'design_tokens'):
            for pointer in ('/missing', '/~2bad'):
                with self.subTest(kind=kind, pointer=pointer):
                    value = document(kind); value[kind]['bindings'][0]['locator'] = pointer
                    self.assertIn('error', local(kind, value))

    def test_gherkin_syntax_and_exact_scenario_binding(self):
        value = document('gherkin_tests')
        value['gherkin_tests']['content'] += '\n  @reservation-confirmed\n  Scenario: Another\n    Then a result appears\n'
        self.assertIn('error', local('gherkin_tests', value))
        value = document('gherkin_tests')
        value['gherkin_tests']['content'] = 'Feature: Example\n  nonsense syntax\n'
        self.assertIn('error', local('gherkin_tests', value))
        value = document('gherkin_tests')
        value['gherkin_tests']['content'] = value['gherkin_tests']['content'].replace('@reservation-confirmed', '@different')
        self.assertIn('error', local('gherkin_tests', value))


class LibraryIntegrationTests(unittest.TestCase):
    def fixture(self):
        fixture = fixtures.FileOrchestrationTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        return fixture

    def route(self, kind):
        fixture = self.fixture()
        role = PRODUCERS[kind]
        fixture.assignment['packages'] = [{'artifact_type': kind, 'template_version': document(kind)['header']['template_version']}]
        fixture.assignment['executors'][role] = deepcopy(fixture.assignment['executors']['requirements'])
        if kind == 'user_story':
            spec = read(package_for('scoped_specification') / 'examples/valid.yaml')
            spec['header'].update(artifact_id='ART-9000', product=fixture.config['product'])
            save(fixture.root / 'workspace/artifacts/scoped-specification/art-9000-r1.yaml', spec)
            fixture.assignment['scope']['artifact_refs'] = [{'artifact_id': 'ART-9000', 'revision': '1'}]
        fixture.persist_assignment()
        test = self

        class Adapter:
            def respond(self, data, executor, exchange):
                if data['output_contract']['payload']['$ref'].endswith('payload_knowledge'):
                    payload = fixture.knowledge({'model_input': data})
                    payload['groups'][0]['pod'] = role
                else:
                    test.assertIn('instructions', data['records']['package'])
                    value = document(kind); body = value[kind]
                    replacements = {identity: 'new:' + identity for identity in element_ids(body)}

                    def rename(v):
                        if isinstance(v, dict): return {k: rename(x) for k, x in v.items()}
                        if isinstance(v, list): return [rename(x) for x in v]
                        return replacements.get(v, v) if isinstance(v, str) else v

                    body = rename(body)
                    links = [{'from': identity, 'relation': 'derived_from', **ref}
                             for identity in element_ids(body) for ref in data['scope']]
                    if kind == 'user_story':
                        links.append({'from': body['acceptance_criteria'][0]['id'], 'relation': 'constrained_by',
                                      'artifact_id': 'ART-9000', 'revision': '1',
                                      'element_id': spec['scoped_specification']['requirements'][0]['id']})
                    payload = {'processed': data['scope'], 'candidates': [{
                        'artifact_id': next(iter(data['headers'])), 'title': 'Synthetic package route',
                        'description': 'Tests transport and validation, not source fidelity.',
                        'traceability': links, kind: body}], 'findings': [], 'handling': [], 'ownership': 'Fixture owner.'}
                    if role == 'requirements': payload['context_selection'] = []
                return {'status': 'completed', 'message': 'Synthetic route.', 'payload': payload}

        result = run(fixture.root, fixtures.WI, reasoning=Adapter())
        self.assertEqual(result['action'], 'completed', result)
        path = fixture.root / result['outputs'][0]['location']
        self.assertEqual(validate_links(fixture.root, path)['result'], 'pass')
        self.assertEqual(read(path)['header']['artifact_type'], kind)
        self.assertTrue((fixture.root / result['outputs'][0]['location'].replace('workspace/artifacts/', 'projection/specifications/')).exists())
        return fixture, path

    def test_seven_packages_use_existing_agents_checks_and_projection(self):
        for kind in ('glossary', 'domain_model', 'data_schema', 'user_story', 'metric', 'idea', 'project_risk'):
            with self.subTest(kind=kind): self.route(kind)

    def test_new_target_types_are_not_unrestricted_links(self):
        fixture, target = self.route('glossary')
        glossary = read(target)
        value = read(FRAMEWORK / 'templates/use-case/examples/valid-reservation.yaml')
        value['header']['product'] = fixture.config['product']
        value['header']['traceability'] = [{'from': value['use_case']['main_flow']['steps'][0]['id'],
            'relation': 'uses', 'artifact_id': glossary['header']['artifact_id'], 'revision': glossary['header']['revision'],
            'element_id': glossary['glossary']['terms'][0]['id']}]
        path = fixture.root / 'workspace/artifacts/use-case/linked.yaml'; save(path, value)
        self.assertEqual(validate_links(fixture.root, path)['result'], 'pass')
        value['header']['traceability'][0]['element_id'] = glossary['glossary']['terms'][0]['labels'][0]['id']
        save(path, value)
        self.assertEqual(validate_links(fixture.root, path)['result'], 'error')
        value['header']['traceability'][0]['revision'] = '999'
        save(path, value)
        self.assertEqual(validate_links(fixture.root, path)['result'], 'incomplete')

    def test_all_package_views_and_native_content_are_rebuildable(self):
        fixture, _ = self.route('idea')
        for index, kind in enumerate(NEW, 5000):
            value = document(kind)
            value['header'].update(artifact_id='ART-' + str(index), product=fixture.config['product'])
            path = fixture.root / 'workspace/artifacts' / PACKAGES[kind] / ('art-' + str(index) + '-r1.yaml')
            save(path, value)
        rebuild_projection(fixture.root)
        for path in (fixture.root / 'workspace/artifacts').glob('*/*.yaml'):
            projected = fixture.root / 'projection/specifications' / path.relative_to(fixture.root / 'workspace/artifacts')
            self.assertEqual(path.read_bytes(), projected.read_bytes())
        features = list((fixture.root / 'projection/specifications/gherkin-tests').glob('*.feature'))
        self.assertEqual(len(features), 1)
        self.assertEqual(features[0].read_text(encoding='utf-8'), document('gherkin_tests')['gherkin_tests']['content'])
        before = (fixture.root / 'projection/manifest.yaml').read_bytes()
        rebuild_projection(fixture.root)
        self.assertEqual(before, (fixture.root / 'projection/manifest.yaml').read_bytes())
        invalid = document('data_schema'); invalid['header'].update(artifact_id='ART-9999', product=fixture.config['product'])
        invalid['data_schema'] = None
        save(fixture.root / 'workspace/artifacts/data-schema/art-9999-r1.yaml', invalid)
        rebuild_projection(fixture.root)
        self.assertTrue((fixture.root / 'projection/specifications/data-schema/art-9999-r1.yaml').exists())

    def test_story_and_test_require_typed_canonical_links(self):
        fixture, _ = self.route('idea')
        source = read(fixture.root / 'workspace/context-packs/maps/source-processing.yaml')['sources'][0]
        source_ref = {'artifact_id': source['artifact_id'], 'revision': source['revision'],
                      'element_id': source['fragments'][0]['element_id']}

        def retain(kind, identity):
            value = document(kind)
            value['header'].update(artifact_id=identity, product=fixture.config['product'])
            value['header']['traceability'] = [{'from': ident, 'relation': 'derived_from', **source_ref}
                                               for ident in element_ids(value[kind])]
            path = fixture.root / 'workspace/artifacts' / PACKAGES[kind] / (identity.lower() + '-r1.yaml')
            save(path, value)
            return path, value

        spec_path = fixture.root / 'workspace/artifacts/scoped-specification/art-6000-r1.yaml'
        spec = read(package_for('scoped_specification') / 'examples/valid.yaml')
        spec['header'].update(artifact_id='ART-6000', product=fixture.config['product'])
        save(spec_path, spec)
        story_path, story = retain('user_story', 'ART-6001')
        self.assertEqual(validate_links(fixture.root, story_path)['result'], 'incomplete')
        story['header']['traceability'].append({'from': 'AC-1', 'relation': 'constrained_by',
            'artifact_id': 'ART-6000', 'revision': '1', 'element_id': spec['scoped_specification']['requirements'][0]['id']})
        save(story_path, story)
        self.assertEqual(validate_links(fixture.root, story_path)['result'], 'pass')
        test_path, test = retain('gherkin_tests', 'ART-6002')
        self.assertEqual(validate_links(fixture.root, test_path)['result'], 'incomplete')
        test['header']['traceability'].append({'from': 'TEST-1', 'relation': 'derived_from',
                                             'artifact_id': 'ART-6001', 'revision': '1', 'element_id': 'AC-1'})
        save(test_path, test)
        self.assertEqual(validate_links(fixture.root, test_path)['result'], 'pass')
        test['header']['traceability'][-1].pop('element_id')
        save(test_path, test)
        self.assertEqual(validate_links(fixture.root, test_path)['result'], 'error')


if __name__ == '__main__':
    unittest.main()
