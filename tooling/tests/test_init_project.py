"""Initialization regressions; all project data and human decisions are synthetic."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from init_project import initialize
from orchestrate import collect_configuration, run
from source_intake import MAP
from validate_records import FRAMEWORK, RecordError, digest, immutable, pin, resolve_pin, save


WI = 'WI-001-documents'


class InitializationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='aipdlc-init-test-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.target = self.root / 'sample-aipdlc'
        (self.root / 'source.txt').write_bytes(b'Reserve an item.\nReject unavailable items.\n')
        executor = {'id': 'manual-producer', 'kind': 'manual', 'input_token_limit': 1000,
                    'overhead_tokens': 0, 'counter': None}
        self.inputs = {
            'product': 'Synthetic Product', 'adoption_mode': 'brownfield-0', 'base_dir': self.root,
            'policy': {'draft_limitations': [], 'require_l4': False, 'stage3_gates': [], 'extra_gates': [],
                       'r0_audit': {'selected': False, 'boundary': 'return', 'basis': 'Synthetic test setting'},
                       'reviewers': {'TR': 'human-tr', 'RO': 'human-ro'}},
            'authority': {'humans': [{'id': 'human-tr', 'roles': ['TR']}, {'id': 'human-ro', 'roles': ['RO']}]},
            'risk_register': {'version': '0.2.0', 'product': 'Synthetic Product',
                              'tolerances': {'drift': None, 'non_determinism': None}, 'risks': [],
                              'decisions': [{'id': 'DEC-0001', 'work_item': WI, 'from_class': None, 'to_class': 'R1',
                                             'likelihood': 'medium', 'consequence': 'medium', 'critical': False,
                                             'raised_by': 'human', 'approved_by': 'human-ro',
                                             'rationale': 'Synthetic initialization test'}], 'escalations': []},
            'assignment': {'work_item': WI, 'operation': 'draft_conversion',
                           'scope': {'sources': [{'location': 'source.txt'}], 'exclusions': [], 'context_refs': []},
                           'permitted_actions': ['index', 'propose', 'correct'],
                           'acceptance_criteria': {'allow_limitations': []},
                           'packages': [{'artifact_type': 'use_case', 'template_version': '0.4.0'}],
                           'author': 'human-author', 'baseline': {'repository': str(FRAMEWORK)},
                           'risk_decision': 'DEC-0001', 'triggers': [],
                           'executors': {'knowledge': deepcopy(executor), 'requirements': deepcopy(executor),
                                         'verification': None},
                           'limits': {'fragment_lines': 2, 'fragments_per_call': 1,
                                      'new_artifacts_per_call': 1, 'correction_attempts': 1, 'context_requests': 3}}}

    def snapshot(self):
        return {p.relative_to(self.target).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.target.rglob('*') if p.is_file()}

    def test_creates_six_records_and_resolves_runtime_configuration(self):
        original = deepcopy(self.inputs)
        result = initialize(self.target, **self.inputs)
        self.assertEqual(self.inputs, original)
        self.assertEqual(result['status'], 'initialized')
        expected = {'README.md', 'project.yaml', 'policy.yaml', 'authority.yaml',
                    'workspace/risks/risk-register.yaml', f'workspace/work-items/{WI}/description.yaml'}
        self.assertEqual(set(self.snapshot()), expected)
        self.assertEqual(set(result['created']), expected)
        _, config, assignment, policy, authority, risk, references, _ = collect_configuration(self.target, WI)
        self.assertEqual((config['product'], risk), ('Synthetic Product', 'R1'))
        self.assertEqual(policy, self.inputs['policy'])
        self.assertEqual(authority['human-ro'], {'RO'})
        for reference in references:
            resolve_pin(self.target, reference)
        self.assertEqual(assignment['scope']['sources'], [{'location': str(self.root / 'source.txt'),
                         'digest': digest((self.root / 'source.txt').read_bytes())}])
        self.assertRegex(assignment['baseline']['commit'], r'^[0-9a-f]{40,64}$')
        self.assertFalse((self.target / MAP).exists())
        self.assertFalse((self.target / 'projection').exists())
        self.assertEqual((self.root / 'source.txt').read_bytes(), b'Reserve an item.\nReject unavailable items.\n')

    def test_missing_and_unknown_settings_create_no_project(self):
        cases = []
        missing = deepcopy(self.inputs)
        missing['assignment'] = {'work_item': WI}
        cases.append((missing, 'required property'))
        unknown = deepcopy(self.inputs)
        unknown['policy']['auto_approve'] = True
        cases.append((unknown, 'Additional properties'))
        for inputs, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(RecordError, message):
                initialize(self.target, **inputs)
            self.assertFalse(self.target.exists())

    def test_cross_record_and_source_errors_create_no_project(self):
        for failure in ('product', 'risk decision', 'source digest', 'baseline', 'missing source'):
            inputs = deepcopy(self.inputs)
            if failure == 'product':
                inputs['risk_register']['product'] = 'Another Product'
            elif failure == 'risk decision':
                inputs['assignment']['risk_decision'] = 'MISSING'
            elif failure == 'source digest':
                inputs['assignment']['scope']['sources'][0]['digest'] = digest(b'old source')
            elif failure == 'baseline':
                inputs['assignment']['baseline']['commit'] = 'no-such-revision-for-init-test'
            else:
                inputs['assignment']['scope']['sources'][0]['location'] = 'missing.txt'
            with self.subTest(failure=failure), self.assertRaises((RecordError, OSError)):
                initialize(self.target, **inputs)
            self.assertFalse(self.target.exists())

    def test_repeat_preserves_bytes_mtimes_and_runtime_records(self):
        initialize(self.target, **self.inputs)
        runtime = self.target / f'workspace/pods/knowledge/{WI}/retained.txt'
        runtime.parent.mkdir(parents=True)
        runtime.write_text('Retained synthetic history', encoding='utf-8')
        before = self.snapshot()
        # Equivalent YAML key ordering is not a configuration change.
        self.inputs['policy'] = dict(reversed(list(self.inputs['policy'].items())))
        result = initialize(self.target, **self.inputs)
        self.assertEqual(result['status'], 'unchanged')
        self.assertEqual(result['created'], [])
        self.assertEqual(self.snapshot(), before)

    def test_conflict_is_found_before_any_destination_write(self):
        self.target.mkdir()
        (self.target / 'README.md').write_text('Existing project notes', encoding='utf-8')
        before = self.snapshot()
        with self.assertRaisesRegex(RecordError, 'README.md'):
            initialize(self.target, **self.inputs)
        self.assertEqual(self.snapshot(), before)

    def test_changed_policy_or_source_does_not_reset_project(self):
        initialize(self.target, **self.inputs)
        before = self.snapshot()
        changed = deepcopy(self.inputs)
        changed['policy']['require_l4'] = True
        with self.assertRaisesRegex(RecordError, 'existing files'):
            initialize(self.target, **changed)
        (self.root / 'source.txt').write_bytes(b'Changed source\n')
        with self.assertRaisesRegex(RecordError, 'description.yaml'):
            initialize(self.target, **self.inputs)
        self.assertEqual(self.snapshot(), before)

    def test_existing_context_pin_is_checked_and_preserved(self):
        self.target.mkdir()
        context = self.target / 'context.txt'
        context.write_text('Supplied context', encoding='utf-8')
        reference = pin(self.target, context)
        self.inputs['assignment']['scope']['context_refs'] = [reference]
        context.write_text('Changed context', encoding='utf-8')
        with self.assertRaisesRegex(RecordError, 'Stale or changed pin'):
            initialize(self.target, **self.inputs)
        self.assertEqual(set(self.snapshot()), {'context.txt'})
        context.write_text('Supplied context', encoding='utf-8')
        initialize(self.target, **self.inputs)
        self.assertEqual(context.read_text(encoding='utf-8'), 'Supplied context')

    def test_project_writer_lock_blocks_creation(self):
        lock = self.target / 'workspace/.orchestration.lock'
        lock.parent.mkdir(parents=True)
        lock.write_text('12345', encoding='utf-8')
        before = self.snapshot()
        with self.assertRaises(FileExistsError):
            initialize(self.target, **self.inputs)
        self.assertEqual(self.snapshot(), before)

    def test_initialized_project_stops_at_required_human_gate(self):
        self.inputs['adoption_mode'] = 'brownfield-4'
        self.inputs['assignment']['triggers'] = ['first_of_kind']
        self.inputs['risk_register']['decisions'][0].update(likelihood='high', to_class='R2')
        initialize(self.target, **self.inputs)
        result = run(self.target, WI)
        self.assertEqual(result['action'], 'human_gate')
        self.assertFalse((self.target / MAP).exists())
        self.assertFalse((self.target / 'workspace/pods').exists())
        self.assertFalse((self.target / f'workspace/work-items/{WI}/decisions-gates.yaml').exists())

    def test_invalid_risk_settings_create_no_project(self):
        for case in ('class_below_floor', 'unknown_critical', 'tolerance'):
            inputs = deepcopy(self.inputs)
            register = inputs['risk_register']
            if case == 'class_below_floor':
                register['decisions'][0]['to_class'] = 'R0'
            elif case == 'unknown_critical':
                register['decisions'][0]['critical'] = None
            else:
                register['tolerances']['drift'] = 0
            with self.subTest(case=case), self.assertRaises(RecordError):
                initialize(self.target, **inputs)
            self.assertFalse(self.target.exists())

    def test_explicit_missing_counter_does_not_become_a_working_model(self):
        initialize(self.target, **self.inputs)
        result = run(self.target, WI)
        self.assertEqual(result['action'], 'blocked')
        self.assertEqual(list(self.target.rglob('model-input.json')), [])
        self.assertEqual(list(self.target.rglob('model-output.json')), [])

    def test_retry_after_io_failure_preserves_completed_initialization_files(self):
        def fail_on_project(path, content):
            if path == self.target / 'project.yaml':
                raise OSError('Synthetic write failure')
            return immutable(path, content)
        with patch('init_project.immutable', side_effect=fail_on_project):
            with self.assertRaisesRegex(OSError, 'Synthetic write failure'):
                initialize(self.target, **self.inputs)
        before = self.snapshot()
        self.assertTrue(before)
        self.assertFalse((self.target / 'workspace/.orchestration.lock').exists())
        initialize(self.target, **self.inputs)
        after = self.snapshot()
        for location, original in before.items():
            self.assertEqual(after[location], original)
        self.assertEqual(len(after), 6)

    def test_cli_uses_assignment_directory_and_reports_errors(self):
        arguments = []
        for option, name in (('policy', 'policy'), ('authority', 'authority'),
                             ('risk-register', 'risk_register'), ('assignment', 'assignment')):
            path = self.root / (option + '.yaml')
            save(path, self.inputs[name])
            arguments.extend(['--' + option, str(path)])
        command = [sys.executable, str(FRAMEWORK / 'tooling/init_project.py'), str(self.target),
                   '--product', self.inputs['product'], '--adoption-mode', self.inputs['adoption_mode'], *arguments]
        for expected in ('initialized', 'unchanged'):
            result = subprocess.run(command, cwd=FRAMEWORK, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], expected)
        before = self.snapshot()
        (self.root / 'policy.yaml').write_text('duplicate: 1\nduplicate: 2\n', encoding='utf-8')
        result = subprocess.run(command, cwd=FRAMEWORK, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)['status'], 'error')
        self.assertEqual(self.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
