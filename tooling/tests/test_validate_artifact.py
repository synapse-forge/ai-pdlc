"""Conformance and failure-boundary tests for the declared L0-L2 contract."""

import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

from checks_preflight import load_yaml
from validate_artifact import Value, UNKNOWN, select, validate_artifact, validate_document


PACKAGE = Path(__file__).resolve().parents[2] / 'templates/use-case'
SCHEMA = json.loads((PACKAGE / 'schema.json').read_text(encoding='utf-8'))
CONFIG = load_yaml(PACKAGE / 'checks.yaml')[0]


def example(name='valid-export.yaml'):
    return load_yaml(PACKAGE / 'examples' / name)[0]


def results(doc):
    return {r['check']: r for r in validate_document(doc, SCHEMA, CONFIG)}


class LocalChecksTests(unittest.TestCase):
    def test_all_package_examples(self):
        for name in ('valid-export.yaml', 'valid-reservation.yaml'):
            with self.subTest(name=name):
                checks = results(example(name))
                self.assertEqual(len(checks), 12)
                self.assertTrue(all(c['result'] == 'pass' for c in checks.values()))
        primary_errors = {5: 'UC-ID-UNIQUE', 6: 'UC-REVIEWER', 7: 'UC-PERFORMER', 8: 'UC-POSTCONDITION',
                          9: 'UC-OPEN-ISSUES', 10: 'UC-OPEN-ISSUES', 11: 'UC-OPEN-ISSUES',
                          12: 'UC-BRANCH', 13: 'UC-RETURN', 14: 'UC-LINK-SOURCE', 15: 'UC-LINK-UNIQUE',
                          16: 'UC-FLOW-REACHABILITY', 17: 'UC-FLOW-REACHABILITY', 18: 'UC-FLOW-REACHABILITY'}
        for i, doc in enumerate(load_yaml(PACKAGE / 'examples/invalid.yaml'), 1):
            with self.subTest(number=i):
                checks = results(doc)
                if i in (1, 2, 3, 4, 19):
                    self.assertEqual(list(checks), ['L1'])
                    self.assertEqual(checks['L1']['result'], 'error')
                else:
                    self.assertEqual(checks[primary_errors[i]]['result'], 'error')
                    self.assertEqual(len(checks), 12)
        draft = results(example('valid-draft.yaml'))
        self.assertEqual(draft['UC-REVIEWER']['result'], 'pass')
        self.assertEqual(draft['UC-OPEN-ISSUES']['result'], 'incomplete')
        self.assertEqual(draft['UC-ALTERNATIVES-REVIEW']['result'], 'review')
        self.assertNotIn('error', [c['result'] for c in draft.values()])
        incomplete = results(example('valid-incomplete-flow.yaml'))
        self.assertEqual(incomplete['UC-FLOW-REACHABILITY']['result'], 'incomplete')
        self.assertNotIn('error', [c['result'] for c in incomplete.values()])

    def test_missing_optional_and_unknown_selectors(self):
        root = Value({'ending': {'postconditions': ['POST']}, 'unknown': None, 'items': []}, '$')
        self.assertEqual(select(root, '$.ending.resumes_at'), [])
        self.assertIsNone(select(root, '$.unknown')[0].value)
        self.assertIs(select(root, '$.unknown.child')[0].value, UNKNOWN)
        self.assertEqual(select(root, '$.items[*].id'), [])

    def test_resolved_reference_survives_unknown_targets(self):
        doc = example()
        doc['use_case']['preconditions'] = None
        doc['use_case']['open_issues'] = [{'id': 'Q-PRE', 'element_id': doc['header']['artifact_id'],
                                         'field': 'preconditions', 'question': 'Which initial states apply?'}]
        checks = results(doc)
        self.assertEqual(checks['UC-ID-UNIQUE']['result'], 'incomplete')
        self.assertEqual(checks['UC-LINK-SOURCE']['result'], 'pass')
        doc['header']['traceability'][0]['from'] = 'MISSING'
        self.assertEqual(results(doc)['UC-LINK-SOURCE']['result'], 'incomplete')
        doc['use_case']['preconditions'] = []
        self.assertEqual(results(doc)['UC-LINK-SOURCE']['result'], 'error')

    def test_error_retains_incomplete_findings(self):
        doc = example('valid-draft.yaml')
        doc['use_case']['actors'][0]['id'] = doc['header']['artifact_id']
        check = results(doc)['UC-ID-UNIQUE']
        self.assertEqual(check['result'], 'error')
        self.assertEqual({f['result'] for f in check['findings']}, {'error', 'incomplete'})

    def test_schema_error_locates_the_affected_element(self):
        doc = example()
        step = doc['use_case']['main_flow']['steps'][0]
        step['action'] = '{{observable_action}}'
        check = results(doc)['L1']
        self.assertEqual(check['result'], 'error')
        # main_flow is an object/null anyOf: JSON Schema reports that owning boundary.
        self.assertEqual(check['findings'][0]['path'], '$.use_case.main_flow')
        self.assertEqual(check['findings'][0]['element_ids'], [doc['use_case']['main_flow']['id']])

    def test_null_requires_exact_nearest_owner_and_field(self):
        doc = example()
        step = doc['use_case']['main_flow']['steps'][0]
        step['action'] = None
        question = {'id': 'Q-ACTION', 'element_id': step['id'], 'field': 'action', 'question': 'What happens?'}
        doc['use_case']['open_issues'] = [question]
        self.assertEqual(results(doc)['UC-OPEN-ISSUES']['result'], 'incomplete')
        del question['field']
        self.assertEqual(results(doc)['UC-OPEN-ISSUES']['result'], 'error')
        question.update(element_id=doc['header']['artifact_id'], field='main_flow.steps')
        self.assertEqual(results(doc)['UC-OPEN-ISSUES']['result'], 'error')

    def test_unknown_ending_and_alternatives(self):
        doc = example()
        alt = doc['use_case']['alternative_flows'][0]
        alt['ending'] = None
        doc['use_case']['open_issues'] = [{'id': 'Q-END', 'element_id': alt['id'], 'field': 'ending', 'question': 'Where does this flow end?'}]
        checks = results(doc)
        self.assertEqual(checks['UC-OPEN-ISSUES']['result'], 'incomplete')
        self.assertEqual(checks['UC-FLOW-REACHABILITY']['result'], 'incomplete')
        doc['use_case']['alternative_flows'] = None
        doc['use_case']['open_issues'] = [{'id': 'Q-ALT', 'element_id': doc['header']['artifact_id'], 'field': 'alternative_flows', 'question': 'Which alternatives apply?'}]
        checks = results(doc)
        self.assertEqual(checks['UC-FLOW-REACHABILITY']['result'], 'incomplete')
        self.assertEqual(checks['UC-ALTERNATIVES-REVIEW']['result'], 'incomplete')

    def test_known_member_is_not_reassigned_to_unknown_group(self):
        doc = load_yaml(PACKAGE / 'examples/invalid.yaml')[15]
        doc['use_case']['main_flow']['steps'] = None
        # ALT-STEP is known to belong to ALT-1: unknown main members cannot own it too.
        self.assertEqual(results(doc)['UC-FLOW-REACHABILITY']['result'], 'error')

    def test_different_trace_revisions_are_not_duplicates(self):
        doc = example()
        link = copy.deepcopy(doc['header']['traceability'][0])
        link['revision'] += '-another-version'
        doc['header']['traceability'].append(link)
        self.assertEqual(results(doc)['UC-LINK-UNIQUE']['result'], 'pass')


class RunnerTests(unittest.TestCase):
    def test_evidence_and_unfinished_l3(self):
        path = PACKAGE / 'examples/valid-reservation.yaml'
        report = validate_artifact(PACKAGE, path)
        self.assertEqual(report, validate_artifact(PACKAGE, path))
        self.assertEqual(report['local_result'], 'pass')
        self.assertEqual(len(report['checks']), 13)
        self.assertEqual(len(report['rule_refs']), 3)
        self.assertTrue(report['input_refs'][0]['digest'].startswith('sha256:'))
        self.assertEqual([x['check'] for x in report['unfinished']], ['L3'])

    def test_configuration_failure_precedes_artifact_read(self):
        with tempfile.TemporaryDirectory() as temp:
            package = Path(temp) / 'package'
            shutil.copytree(PACKAGE, package)
            c = copy.deepcopy(CONFIG)
            c['checks'].append(copy.deepcopy(c['checks'][0]))
            (package / 'checks.yaml').write_text(yaml.safe_dump(c), encoding='utf-8')
            report = validate_artifact(package, Path(temp) / 'absent.yaml')
            self.assertEqual(report['execution'], 'configuration_error')
            self.assertEqual(report['input_refs'], [])
            self.assertEqual(report['checks'], [])
            self.assertIsNone(report['local_result'])

    def test_l0_failures_stop_l1_l2(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'input.yaml'
            for content in (b'a: 1\na: 2', b'---\na: 1\n---\na: 2', b'\xff'):
                with self.subTest(content=content):
                    path.write_bytes(content)
                    report = validate_artifact(PACKAGE, path)
                    self.assertEqual(report['execution'], 'completed')
                    self.assertEqual(report['local_result'], 'error')
                    self.assertEqual([c['check'] for c in report['checks']], ['L0'])

    def test_missing_file_is_tool_failure(self):
        report = validate_artifact(PACKAGE, PACKAGE / 'missing.yaml')
        self.assertEqual(report['execution'], 'tool_error')
        self.assertEqual(report['checks'], [])
        self.assertIsNone(report['local_result'])

    def test_executor_failure_keeps_completed_checks(self):
        with patch('validate_artifact.run_check', side_effect=RuntimeError('checker failed')):
            report = validate_artifact(PACKAGE, PACKAGE / 'examples/valid-export.yaml')
        self.assertEqual(report['execution'], 'tool_error')
        self.assertEqual([c['check'] for c in report['checks']], ['L0', 'L1'])
        self.assertIsNone(report['local_result'])
        self.assertIn('UC-ID-UNIQUE', [x['check'] for x in report['unfinished']])

    def test_cli_exit_codes_and_no_evidence_overwrite(self):
        tool = Path(__file__).resolve().parents[1] / 'validate_artifact.py'
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'evidence.json'
            for name, code in [('valid-export.yaml', 0), ('valid-draft.yaml', 1), ('missing.yaml', 2)]:
                result = subprocess.run([sys.executable, str(tool), str(PACKAGE), str(PACKAGE / 'examples' / name)],
                                        capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertIn('unfinished', json.loads(result.stdout))
            args = [sys.executable, str(tool), str(PACKAGE), str(PACKAGE / 'examples/valid-export.yaml'), '--output', str(output)]
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 0)
            saved = output.read_bytes()
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
            self.assertEqual(output.read_bytes(), saved)


class ProjectContextChecksTests(unittest.TestCase):
    def test_context_examples_and_claim_evidence(self):
        package = PACKAGE.parent / 'project-context'
        for name, expected in [('valid.yaml', 'pass'), ('valid-incomplete.yaml', 'incomplete'), ('invalid.yaml', 'error')]:
            with self.subTest(name=name):
                result = validate_artifact(package, package / 'examples' / name)
                self.assertEqual(result['execution'], 'completed', result)
                self.assertEqual(result['local_result'], expected, result)
        schema = json.loads((package / 'schema.json').read_text(encoding='utf-8'))
        config = load_yaml(package / 'checks.yaml')[0]
        doc = load_yaml(package / 'examples/valid.yaml')[0]
        doc['project_context']['goals_and_success_criteria'][0]['success_criteria'] = None
        checks = {c['check']: c for c in validate_document(doc, schema, config)}
        self.assertEqual(checks['PC-OPEN-ISSUES']['result'], 'error')
        doc = load_yaml(package / 'examples/valid.yaml')[0]
        doc['project_context']['problem_and_purpose'][0]['basis'] = 'proven_by_model'
        self.assertEqual(validate_document(doc, schema, config)[0]['result'], 'error')


class ScopedSpecificationChecksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = PACKAGE.parent / 'scoped-specification'
        cls.schema = json.loads((cls.package / 'schema.json').read_text(encoding='utf-8'))
        cls.config = load_yaml(cls.package / 'checks.yaml')[0]

    def document(self, name='valid-deployment.yaml'):
        return load_yaml(self.package / 'examples' / name)[0]

    def checks(self, document):
        return {c['check']: c for c in validate_document(document, self.schema, self.config)}

    def test_examples_cover_rules_quality_constraints_and_unknowns(self):
        from checks_preflight import preflight
        preflight(self.package)
        expected = {'valid.yaml': 'pass', 'valid-pricing.yaml': 'pass',
                    'valid-performance.yaml': 'pass', 'valid-deployment.yaml': 'pass',
                    'valid-draft.yaml': 'incomplete', 'invalid.yaml': 'error', 'valid-dmn.yaml': 'pass'}
        self.assertEqual({p.name for p in (self.package / 'examples').glob('*.yaml')}, set(expected))
        for name, result in expected.items():
            with self.subTest(name=name):
                report = validate_artifact(self.package, self.package / 'examples' / name)
                self.assertEqual(report['execution'], 'completed', report)
                self.assertEqual(report['local_result'], result, report)
                doc = self.document(name)
                self.assertEqual(doc['header']['schema_ref'], self.schema['$id'])
                self.assertEqual(doc['header']['template_version'], '0.3.0')

    def test_verification_requires_a_supported_method_and_result(self):
        for method in ('test', 'analysis', 'inspection', 'demonstration'):
            doc = self.document()
            doc['scoped_specification']['requirements'][0]['verification']['method'] = method
            self.assertEqual(self.checks(doc)['L1']['result'], 'pass')
        for verification in ('Inspect deployment targets.', None, {},
                             {'method': 'inspection'}, {'expected_result': 'All targets match.'},
                             {'method': 'model_confidence', 'expected_result': 'All targets match.'},
                             {'method': 'inspection', 'expected_result': ' '},
                             {'method': 'inspection', 'expected_result': '{{expected_result}}'}):
            with self.subTest(verification=verification):
                doc = self.document()
                doc['scoped_specification']['requirements'][0]['verification'] = verification
                self.assertEqual(self.checks(doc)['L1']['result'], 'error')

    def test_unknown_verification_fields_need_exact_questions(self):
        for field in ('method', 'expected_result'):
            with self.subTest(field=field):
                doc = self.document()
                requirement = doc['scoped_specification']['requirements'][0]
                requirement['verification'][field] = None
                self.assertEqual(self.checks(doc)['SS-OPEN-ISSUES']['result'], 'error')
                issue = {'id': 'Q-VERIFY', 'element_id': requirement['id'],
                         'field': 'verification.' + field, 'question': 'Which verification value applies?'}
                doc['scoped_specification']['open_issues'] = [issue]
                self.assertEqual(self.checks(doc)['SS-OPEN-ISSUES']['result'], 'incomplete')
                issue['field'] = 'verification'
                self.assertEqual(self.checks(doc)['SS-OPEN-ISSUES']['result'], 'error')

    def test_legacy_and_unsupported_structures_are_not_silently_accepted(self):
        for field, value in [('kind', 'implementation_constraint'),
                             ('parameters', [{'name': 'threshold', 'value': 100}]),
                             ('formula', 'subtotal * 0.1'), ('dmn', 'rules.dmn')]:
            with self.subTest(field=field):
                doc = self.document()
                doc['scoped_specification']['requirements'][0][field] = value
                self.assertEqual(self.checks(doc)['L1']['result'], 'error')
        doc = self.document()
        doc['header'].update(template_version='0.1.0',
                             schema_ref='urn:ai-pdlc:templates:scoped-specification:0.1.0')
        self.assertEqual(self.checks(doc)['L1']['result'], 'error')

    def test_every_requirement_remains_traceable_without_categories(self):
        doc = self.document()
        second = copy.deepcopy(doc['scoped_specification']['requirements'][0])
        second['id'] = 'E-0002'
        doc['scoped_specification']['requirements'].append(second)
        self.assertEqual(self.checks(doc)['SS-STATEMENT-EVIDENCE']['result'], 'error')
        link = copy.deepcopy(doc['header']['traceability'][0])
        link['from'] = second['id']
        doc['header']['traceability'].append(link)
        self.assertEqual(self.checks(doc)['SS-STATEMENT-EVIDENCE']['result'], 'pass')


if __name__ == '__main__':
    unittest.main()
