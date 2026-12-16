"""Synthetic control-flow tests. Stub replies/counters prove no model quality or independence."""

from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil
import unittest
from unittest.mock import patch

from checks_preflight import ConfigurationError
from orchestrate import advance, collect_configuration, required_gates, require_accepted_dependencies, run
from init_project import initialize
from agent_tools import transaction, run_checks, cached_check
from agents import AGENTS
from reasoning import FileReasoning, reason
from source_intake import MAP, excerpt, intake
from trace_catalog import MANIFEST, rebuild_projection, validate_links
from validate_records import FRAMEWORK, RecordError, atomic_text, digest, load, pin, project_lock, read, render, resolve_pin, save, validate, validate_response, validate_return


WI = 'WI-001-test'


def commit_fixture(fixture, work_item=WI):
    from orchestrate import register_content_commit
    def git(*args):
        return subprocess.check_output(['git', '-C', str(fixture.root), *args], stderr=subprocess.STDOUT, text=True).strip()
    if not (fixture.root / '.git').exists():
        git('init', '-q')
        git('config', 'user.name', 'Synthetic Fixture')
        git('config', 'user.email', 'fixture@example.invalid')
        git('config', 'core.autocrlf', 'false')
    outputs = read(fixture.folder / 'report.yaml')['approval_candidates']
    git('add', '--', *(o['location'] for o in outputs))
    git('commit', '-q', '--allow-empty', '-m', 'Synthetic reviewed content')
    register_content_commit(fixture.root, work_item, fixture.root, git('rev-parse', 'HEAD'))


class FileOrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='aipdlc-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.folder = self.root / 'workspace/work-items' / WI
        self.folder.mkdir(parents=True)
        counter = self.root / 'counter.py'
        counter.write_text('import sys,json\nprint(json.dumps({"input_tokens":len(sys.stdin.buffer.read())}))\n', encoding='utf-8')
        executor = {'id': 'test-producer', 'kind': 'test', 'input_token_limit': 1000000,
                    'overhead_tokens': 0, 'counter': pin(self.root, counter)}
        self.policy = {'draft_limitations': [], 'require_l4': False, 'stage3_gates': [], 'extra_gates': [],
                       'r0_audit': {'selected': False, 'boundary': 'return', 'basis': 'Synthetic assignment selection'},
                       'reviewers': {'PO': 'human-po', 'TR': 'human-tr', 'RO': 'human-ro', 'RA': 'human-ra', 'security': 'human-security'}}
        policy_path = self.root / 'policy.yaml'
        save(policy_path, self.policy, 'policy')
        authority_path = self.root / 'authority.yaml'
        save(authority_path, {'humans': [{'id': human, 'roles': [role]} for role, human in self.policy['reviewers'].items()]}, 'authority')
        self.config = {'product': 'Test Product', 'adoption_mode': 'greenfield', 'policies': pin(self.root, policy_path),
                       'authority_refs': [pin(self.root, authority_path)]}
        save(self.root / 'project.yaml', self.config, 'project')
        register = {'version': '0.2.0', 'product': 'Test Product', 'tolerances': {'drift': None, 'non_determinism': None},
                    'risks': [], 'decisions': [{'id': 'DEC-0001', 'work_item': WI, 'from_class': None, 'to_class': 'R1',
                    'likelihood': 'medium', 'consequence': 'medium', 'critical': False,
                    'raised_by': 'human', 'approved_by': 'human-ro', 'rationale': 'Synthetic route test'}], 'escalations': []}
        risk_path = self.root / 'workspace/risks/risk-register.yaml'
        save(risk_path, register, 'risk_register')
        source = self.root / 'input.txt'
        source.write_bytes(b'Reserve an item.\nReject unavailable items.\n')
        self.assignment = {'work_item': WI, 'operation': 'draft_conversion',
                           'scope': {'sources': [{'location': str(source), 'digest': digest(source.read_bytes())}],
                                     'exclusions': [], 'context_refs': []},
                           'permitted_actions': ['index', 'propose', 'correct'], 'acceptance_criteria': {'allow_limitations': []},
                           'packages': [{'artifact_type': 'use_case', 'template_version': '0.4.0'}], 'author': 'test-author',
                           'baseline': {'repository': 'synthetic-only', 'commit': 'not-project-evidence'},
                           'risk_ref': pin(self.root, risk_path), 'risk_decision': 'DEC-0001', 'triggers': [],
                           'executors': {'knowledge': deepcopy(executor), 'requirements': deepcopy(executor),
                                         'verification': {**executor, 'id': 'test-reviewer'}},
                           'limits': {'fragment_lines': 2, 'fragments_per_call': 1, 'new_artifacts_per_call': 2, 'correction_attempts': 1, 'context_requests': 3}}
        self.persist_assignment()

    def persist_assignment(self):
        save(self.folder / 'description.yaml', self.assignment, 'assignment')

    def set_assessment(self, **fields):
        path = self.root / self.assignment['risk_ref']['location']
        register = read(path)
        register['decisions'][-1].update(fields)
        save(path, register, 'risk_register')
        self.assignment['risk_ref'] = pin(self.root, path)

    def persist_policy(self):
        save(self.root / 'policy.yaml', self.policy, 'policy')
        self.config['policies'] = pin(self.root, self.root / 'policy.yaml')
        save(self.root / 'project.yaml', self.config, 'project')

    def pending(self):
        step = advance(self.root, WI)
        self.assertEqual(step['action'], 'await_response', step)
        return Path(step['request']), read(step['request'])

    def reply(self, request_path, request, payload, status='completed'):
        response = {'status': status, 'message': 'Synthetic test reply', 'payload': payload if status == 'completed' else {'kind': 'business_decision', 'refs': []}}
        save(request_path.parent / 'model-output.json', response, 'reasoning_result')
        return advance(self.root, WI)


    def knowledge(self, request):
        groups = request['model_input']['records']['groups']
        return {'processed': request['model_input']['scope'], 'groups': [{'group_id': groups[0]['id'] if groups else None,
                 'subject': 'Reservation', 'pod': 'requirements', 'members': request['model_input']['scope']}],
                'findings': [], 'handling': []}

    def candidate(self, request, identity=None):
        model_input = request['model_input']
        identity = identity or next(iter(model_input['headers']))
        previous = next((d for d in model_input['candidates'] if d['header']['artifact_id'] == identity), None)
        body = deepcopy(previous['use_case'] if previous else read(FRAMEWORK / 'templates/use-case/examples/valid-reservation.yaml')['use_case'])
        if not previous:
            fields = {'id', 'actor', 'branches_from', 'postconditions', 'resumes_at', 'element_id'}
            def rename(value, field=None):
                if isinstance(value, dict):
                    return {k: rename(v, k) for k, v in value.items()}
                if isinstance(value, list):
                    return [rename(v, field) for v in value]
                return 'new:' + value if field in fields and isinstance(value, str) and value != 'system' else value
            body = rename(body)
        links = deepcopy(previous['header']['traceability']) if previous else []
        for reference in model_input['scope']:
            link = {'from': body['main_flow']['steps'][0]['id'], 'relation': 'derived_from', **reference}
            if link not in links:
                links.append(link)
        return {'artifact_id': identity, 'title': 'Reserve an item', 'description': 'Synthetic candidate for control-flow tests.',
                'traceability': links, 'use_case': body}

    def requirements(self, request):
        return {'processed': request['model_input']['scope'], 'candidates': [self.candidate(request)],
                'findings': [], 'handling': [], 'ownership': 'Synthetic fixture has no competing canonical owner.', 'context_selection': [
                    {'ref': r, 'applicable': any(d.get('header', {}).get('artifact_id') == r['artifact_id'] for d in request['model_input']['dependencies']),
                     'reason': 'Explicit synthetic applicability fixture.'}
                    for r in request['model_input']['records'].get('context_candidates', [])]}

    def project_once(self):
        path, request = self.pending()
        self.reply(path, request, self.knowledge(request))
        path, request = self.pending()
        self.assertEqual(request['role'], 'requirements')
        self.assertNotIn('checks-schema.json', request['model_input']['records']['package'])
        self.assertTrue(any(r['location'].endswith('checks-schema.json') for r in request['input_refs']))
        self.reply(path, request, self.requirements(request))

    def reasoning_fixture(self, calls, *, fail_first_candidate=False):
        fixture = self

        class FixtureReasoning:
            def respond(self, model_input, executor, exchange):
                # This stub knows only the model input. It never writes workflow state,
                # chooses the next role, supplies service IDs, or invokes the controller.
                role = model_input['output_contract']['payload']['$ref'].split('payload_')[1]
                calls.append(role)
                request = {'model_input': model_input}
                if role == 'knowledge':
                    payload = fixture.knowledge(request)
                    fixture.assertFalse(model_input['records']['package'])
                    fixture.assertFalse(model_input['candidates'])
                elif role == 'requirements':
                    payload = fixture.requirements(request)
                    if fail_first_candidate and calls.count(role) == 1:
                        payload['candidates'][0]['use_case']['main_flow']['steps'][0]['actor'] = 'MISSING'
                    elif fail_first_candidate:
                        fixture.assertTrue(model_input['correction'])
                        payload['candidates'][0]['use_case']['main_flow']['steps'][0]['actor'] = 'system'
                else:
                    fixture.assertFalse(model_input['headers'])
                    payload = {'result': 'pass', 'observations': [], 'examined': model_input['scope'],
                               'candidate_refs': [{'artifact_id': d['header']['artifact_id'], 'revision': d['header']['revision']}
                                                  for d in model_input['candidates']],
                               'independence': 'independent', 'evidence': 'Synthetic review; not independent model evidence.'}
                return {'status': 'completed', 'message': 'Synthetic reasoning content only', 'payload': payload}

        return FixtureReasoning()

    def test_runtime_executes_agents_tools_and_l4_without_manual_routing(self):
        self.policy['require_l4'] = True
        self.persist_policy()
        calls = []
        reasoning = self.reasoning_fixture(calls)
        with patch.object(AGENTS['knowledge'], 'index', wraps=AGENTS['knowledge'].index) as index:
            with patch.object(AGENTS['requirements'], 'check', wraps=AGENTS['requirements'].check) as check:
                result = run(self.root, WI, reasoning=reasoning)
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(calls, ['knowledge', 'requirements', 'verification'])
        self.assertTrue(index.called)
        self.assertTrue(check.called)
        report = read(self.folder / 'report.yaml')
        self.assertEqual({c['check'] for c in report['checks']}, {'L0-L2', 'L3', 'L4'})
        for handoff in report['handoffs']:
            request = read(self.root / handoff['request']['location'])
            response = read(self.root / handoff['response']['location'])
            raw = read(self.root / response['reasoning_ref']['location'])
            self.assertEqual(set(raw), {'status', 'message', 'payload'})
            self.assertEqual(response['executor'], request['executor']['id'])
            self.assertEqual(response['payload'], raw['payload'])
            self.assertEqual(request['budget']['count'], len(render(request['model_input']).encode('utf-8')))
        self.assertEqual(run(self.root, WI, reasoning=reasoning)['action'], 'completed')
        self.assertEqual(len(calls), 3, 'Completed work must not invoke reasoning again.')

    def test_runtime_routes_correction_from_actual_tool_evidence(self):
        calls = []
        result = run(self.root, WI, reasoning=self.reasoning_fixture(calls, fail_first_candidate=True))
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(calls, ['knowledge', 'requirements', 'requirements'])
        self.assertEqual(len(read(self.folder / 'report.yaml')['outputs']), 2)

    def test_cli_resumes_agents_from_content_only_model_replies(self):
        command = [sys.executable, str(FRAMEWORK / 'tooling/orchestrate.py'), str(self.root), WI]
        for role, produce in [('knowledge', self.knowledge), ('requirements', self.requirements)]:
            step = json.loads(subprocess.check_output(command, text=True, encoding='utf-8'))
            self.assertEqual(step['agent'], role)
            model_input = read(step['model_input'])
            save(Path(step['reply_to']), {'status': 'completed', 'message': 'Only model content',
                                        'payload': produce({'model_input': model_input})}, 'reasoning_result')
            self.assertFalse((Path(step['request']).parent / 'response.yaml').exists())
        final = json.loads(subprocess.check_output(command, text=True, encoding='utf-8'))
        self.assertEqual(final['action'], 'completed')
        self.assertEqual(len(read(self.folder / 'report.yaml')['handoffs']), 2)

    def test_agent_rejects_model_authored_control_fields(self):
        step = run(self.root, WI)
        request = read(step['request'])
        save(Path(step['reply_to']), {'status': 'completed', 'message': 'Invalid service metadata',
                                    'payload': self.knowledge(request), 'executor': 'unauthorized'})
        with self.assertRaisesRegex(RecordError, 'Additional properties'):
            run(self.root, WI)
        self.assertFalse(read(self.folder / 'report.yaml')['handoffs'])
        self.assertFalse((Path(step['request']).parent / 'response.yaml').exists())

    def test_agent_budget_blocks_before_adapter_and_input_export(self):
        self.assignment['executors']['knowledge']['counter'] = None
        self.persist_assignment()
        calls = []
        result = run(self.root, WI, reasoning=self.reasoning_fixture(calls))
        self.assertEqual(result['action'], 'blocked')
        self.assertFalse(calls)
        self.assertFalse((Path(result['request']).parent / 'model-input.json').exists())

    def test_reasoning_is_not_repeated_after_interrupted_agent_application(self):
        calls = []
        reasoning = self.reasoning_fixture(calls)
        with patch('agents.transaction', side_effect=OSError('Interrupted after reasoning')):
            with self.assertRaisesRegex(OSError, 'Interrupted'):
                run(self.root, WI, reasoning=reasoning)
        result = run(self.root, WI, reasoning=reasoning)
        self.assertEqual(result['action'], 'completed')
        self.assertEqual(calls, ['knowledge', 'requirements'])

    def test_gate_revoked_during_reasoning_blocks_agent_writes(self):
        self.assignment['triggers'] = ['first_of_kind']
        self.set_assessment(likelihood='high', to_class='R2')
        self.persist_assignment()
        gate = run(self.root, WI)['gates'][0]
        decision = {'id': 'ADR-0001', 'gate': gate['id'], 'operation': 'draft_conversion', 'boundary': 'intake',
                    'basis_digest': gate['basis_digest'], 'reviewer': 'human-tr', 'role': 'TR',
                    'decided_at': '2026-01-01T10:00:00+00:00', 'outcome': 'approve', 'reason': 'Synthetic',
                    'conditions': [], 'evidence_refs': []}
        decisions = self.folder / 'decisions-gates.yaml'
        save(decisions, {'decisions': [decision]}, 'decisions')
        base = self.reasoning_fixture([])

        class RevokingReasoning:
            def respond(inner, model_input, executor, exchange):
                result = base.respond(model_input, executor, exchange)
                revoked = {**decision, 'id': 'ADR-0002', 'outcome': 'reject', 'decided_at': '2026-01-01T11:00:00+00:00'}
                save(decisions, {'decisions': [decision, revoked]}, 'decisions')
                return result

        result = run(self.root, WI, reasoning=RevokingReasoning())
        self.assertEqual(result['action'], 'human_gate')
        self.assertFalse(read(self.folder / 'report.yaml')['handoffs'])
        self.assertFalse(read(self.root / MAP)['groups'])

    def test_stale_source_during_reasoning_is_rejected_before_agent_apply(self):
        base = self.reasoning_fixture([])

        class TamperingReasoning:
            def respond(inner, model_input, executor, exchange):
                result = base.respond(model_input, executor, exchange)
                source = next((self.root / 'workspace/sources').glob('*/*.txt'))
                source.write_text('Changed while reasoning', encoding='utf-8')
                return result

        with self.assertRaisesRegex(RecordError, 'Stale or changed pin'):
            run(self.root, WI, reasoning=TamperingReasoning())
        self.assertFalse(read(self.folder / 'report.yaml')['handoffs'])
        self.assertFalse(read(self.root / MAP)['groups'])

    def test_accepted_reasoning_evidence_cannot_be_changed_on_resume(self):
        run(self.root, WI, reasoning=self.reasoning_fixture([]))
        handoff = read(self.folder / 'report.yaml')['handoffs'][0]
        response = read(self.root / handoff['response']['location'])
        (self.root / response['reasoning_ref']['location']).write_text('{}', encoding='utf-8')
        with self.assertRaisesRegex(RecordError, 'Stale or changed pin'):
            run(self.root, WI)

    def test_file_only_restart_and_finished_draft(self):
        self.project_once()
        command = [sys.executable, str(FRAMEWORK / 'tooling/orchestrate.py'), str(self.root), WI]
        first = json.loads(subprocess.check_output(command, text=True, encoding='utf-8'))
        second = json.loads(subprocess.check_output(command, text=True, encoding='utf-8'))
        self.assertEqual(first, second)
        self.assertEqual(first['action'], 'completed')
        report = load('report', self.folder / 'report.yaml')
        self.assertEqual({c['check'] for c in report['checks']}, {'L0-L2', 'L3'})
        self.assertEqual(first['projection'], pin(self.root, self.root / MANIFEST))
        self.assertEqual(rebuild_projection(self.root, check=True)['status'], 'current')

    def test_projection_preserves_bytes_traces_and_workspace_without_reasoning(self):
        self.project_once()
        workspace = {p: p.read_bytes() for p in (self.root / 'workspace').rglob('*') if p.is_file()}
        first = rebuild_projection(self.root)
        manifest = load('projection_manifest', self.root / MANIFEST)
        for reference in manifest['input_refs'] + manifest['rule_refs'] + manifest['outputs']:
            resolve_pin(self.root, reference)
        inventory = load('projection_inventory', self.root / 'projection/artifacts.yaml')
        traces = load('projection_traces', self.root / 'projection/trace-catalog.yaml')
        self.assertEqual(len(inventory['artifacts']), 1)
        for artifact, trace in zip(inventory['artifacts'], traces['artifacts']):
            canonical = self.root / artifact['canonical']['location']
            view = self.root / artifact['view']['location']
            self.assertEqual(canonical.read_bytes(), view.read_bytes())
            self.assertEqual(trace['links'], read(canonical)['header']['traceability'])
            self.assertEqual(artifact['status'], 'draft')
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns)
                  for p in (self.root / 'projection').rglob('*') if p.is_file()}
        second = rebuild_projection(self.root)
        self.assertEqual(first['manifest'], second['manifest'])
        self.assertEqual(second['status'], 'unchanged')
        self.assertEqual(before, {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in before})
        self.assertEqual(workspace, {p: p.read_bytes() for p in (self.root / 'workspace').rglob('*') if p.is_file()})

    def test_projection_detects_new_revision_and_preserves_invalid_draft_links(self):
        self.project_once()
        rebuild_projection(self.root)
        canonical = next((self.root / 'workspace/artifacts/use-case').glob('*.yaml'))
        document = read(canonical)
        document['header']['revision'] = '2'
        document['header']['traceability'].append({'relation': 'invalid-draft-link'})
        document['use_case']['main_flow']['steps'][0]['actor'] = 'MISSING'
        second = canonical.with_name('historical-invalid-r2.yaml')
        # Retained invalid history is displayed, never silently repaired by the renderer.
        second.write_bytes(render(document).replace('\n', '\r\n').encode('utf-8-sig'))
        before = {p: p.read_bytes() for p in (self.root / 'projection').rglob('*') if p.is_file()}
        self.assertEqual(rebuild_projection(self.root, check=True)['status'], 'stale')
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        rebuild_projection(self.root)
        inventory = read(self.root / 'projection/artifacts.yaml')
        self.assertEqual({a['ref']['revision'] for a in inventory['artifacts']}, {'1', '2'})
        self.assertEqual(second.read_bytes(), (self.root / 'projection/specifications/use-case' / second.name).read_bytes())
        traces = read(self.root / 'projection/trace-catalog.yaml')
        self.assertEqual(next(a['links'] for a in traces['artifacts'] if a['ref']['revision'] == '2'), document['header']['traceability'])
        self.assertEqual(rebuild_projection(self.root, check=True)['status'], 'current')

    def test_projection_rejects_missing_or_changed_sources_before_writing(self):
        self.project_once()
        rebuild_projection(self.root)
        snapshot = self.root / read(self.root / MAP)['sources'][0]['location']
        original = snapshot.read_bytes()
        before = {p: p.read_bytes() for p in (self.root / 'projection').rglob('*') if p.is_file()}
        snapshot.write_bytes(original + b'Changed source')
        with self.assertRaisesRegex(RecordError, 'digest mismatch'):
            rebuild_projection(self.root)
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        snapshot.unlink()
        with self.assertRaises(FileNotFoundError):
            rebuild_projection(self.root)
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        snapshot.write_bytes(original)
        self.assertEqual(rebuild_projection(self.root, check=True)['status'], 'current')

    def test_projection_refuses_manual_files_and_unsafe_manifest_outputs(self):
        self.project_once()
        manual = self.root / 'projection/specifications/index.md'
        manual.parent.mkdir(parents=True)
        manual.write_text('Manual index', encoding='utf-8')
        with self.assertRaisesRegex(RecordError, 'unrecognized edits'):
            rebuild_projection(self.root)
        self.assertFalse((self.root / MANIFEST).exists())
        self.assertEqual(manual.read_text(encoding='utf-8'), 'Manual index')
        manual.unlink()
        rebuild_projection(self.root)
        manual.write_text('Manual index', encoding='utf-8')
        with self.assertRaisesRegex(RecordError, 'unrecognized edits'):
            rebuild_projection(self.root)
        # A manifest cannot redirect cleanup to canonical state.
        manifest = read(self.root / MANIFEST)
        manifest['outputs'].append(pin(self.root, self.folder / 'description.yaml'))
        save(self.root / MANIFEST, manifest, 'projection_manifest')
        with self.assertRaisesRegex(RecordError, 'Not a managed projection path'):
            rebuild_projection(self.root)
        self.assertTrue((self.folder / 'description.yaml').is_file())

    def test_projection_removes_only_obsolete_managed_copies(self):
        self.project_once()
        rebuild_projection(self.root)
        artifact = read(self.root / 'projection/artifacts.yaml')['artifacts'][0]
        old_view = self.root / artifact['view']['location']
        canonical = self.root / artifact['canonical']['location']
        # Simulate a canonical locator change; the artifact identity is unchanged.
        canonical.rename(canonical.with_name('relocated.yaml'))
        unrelated = self.root / 'projection/specifications/use-case/manual.yaml'
        unrelated.write_bytes(b'Unmanaged note')
        old_bytes = old_view.read_bytes()
        old_view.write_bytes(b'Manual edits to obsolete view')
        with self.assertRaisesRegex(RecordError, 'unrecognized edits'):
            rebuild_projection(self.root)
        old_view.write_bytes(old_bytes)
        result = rebuild_projection(self.root)
        self.assertEqual(result['removed'], [artifact['view']['location']])
        self.assertFalse(old_view.exists())
        self.assertEqual(unrelated.read_bytes(), b'Unmanaged note')
        self.assertEqual((self.root / 'projection/specifications/use-case/relocated.yaml').read_bytes(), old_bytes)

    def test_projection_retries_interrupted_publication_and_marks_it_stale(self):
        self.project_once()
        rebuild_projection(self.root)
        old_manifest = (self.root / MANIFEST).read_bytes()
        canonical = next((self.root / 'workspace/artifacts/use-case').glob('*.yaml'))
        document = read(canonical)
        document['header']['revision'] = '2'
        save(canonical.with_name('second-r2.yaml'), document)

        def fail_manifest(path, content):
            if path == self.root / MANIFEST:
                raise OSError('Synthetic interrupted publication')
            return atomic_text(path, content)

        with patch('trace_catalog.atomic_text', side_effect=fail_manifest):
            with self.assertRaisesRegex(OSError, 'interrupted publication'):
                rebuild_projection(self.root)
        self.assertEqual((self.root / MANIFEST).read_bytes(), old_manifest)
        self.assertEqual(rebuild_projection(self.root, check=True)['status'], 'stale')
        rebuild_projection(self.root)
        self.assertEqual(rebuild_projection(self.root, check=True)['status'], 'current')

    def test_projection_obeys_writer_lock_and_pending_agent_transactions(self):
        self.project_once()
        with project_lock(self.root):
            with self.assertRaises(FileExistsError):
                rebuild_projection(self.root)
        pending = self.folder / 'deltas/CRP-9999.apply.yaml'
        pending.parent.mkdir(exist_ok=True)
        pending.write_text('Interrupted application', encoding='utf-8')
        with self.assertRaisesRegex(RecordError, 'pending agent writes'):
            rebuild_projection(self.root)
        self.assertFalse((self.root / 'projection').exists())

    def test_projection_cli_exit_codes_and_existing_l3_mode(self):
        self.project_once()
        command = [sys.executable, str(FRAMEWORK / 'tooling/trace_catalog.py'), str(self.root)]
        for option, expected in [('--check-projection', 1), ('--rebuild', 0), ('--check-projection', 0)]:
            result = subprocess.run(command + [option], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        canonical = next((self.root / 'workspace/artifacts/use-case').glob('*.yaml'))
        result = subprocess.run(command + [str(canonical)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)['level'], 'L3')
        (self.root / read(self.root / MAP)['sources'][0]['location']).unlink()
        result = subprocess.run(command + ['--check-projection'], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)

    def test_bounded_grouping_many_sources_one_candidate(self):
        self.assignment['limits']['fragment_lines'] = 1
        second = self.root / 'second.txt'
        second.write_text('Customer confirmation.\n', encoding='utf-8')
        self.assignment['scope']['sources'].append({'location': str(second), 'digest': digest(second.read_bytes())})
        self.persist_assignment()
        for _ in range(3):
            path, request = self.pending()
            self.assertEqual(request['role'], 'knowledge')
            self.assertEqual(len(request['model_input']['scope']), 1)
            self.reply(path, request, self.knowledge(request))
        mapping = read(self.root / MAP)
        self.assertEqual(len(mapping['groups']), 1)
        self.assertEqual(len(mapping['groups'][0]['members']), 3)
        for _ in range(3):
            path, request = self.pending()
            self.assertEqual(request['role'], 'requirements')
            self.reply(path, request, self.requirements(request))
        final = advance(self.root, WI)
        self.assertEqual(final['action'], 'completed', final)
        self.assertEqual(len(final['outputs']), 1)
        artifact = read(self.root / final['outputs'][0]['location'])
        self.assertEqual(len(artifact['header']['traceability']), 3)

    def test_one_source_splits_into_two_candidates(self):
        path, request = self.pending()
        self.reply(path, request, self.knowledge(request))
        path, request = self.pending()
        payload = self.requirements(request)
        other = list(request['model_input']['headers'])[1]
        payload['candidates'].append(self.candidate(request, other))
        self.reply(path, request, payload)
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'completed')
        self.assertEqual(len(result['outputs']), 2)

    def test_wrong_response_and_stale_inputs_do_not_advance(self):
        path, request = self.pending()
        raw_path = path.parent / 'model-output.json'
        save(raw_path, {'status': 'completed', 'message': 'test', 'payload': self.knowledge(request)}, 'reasoning_result')
        response = {'request_id': 'another-call', 'request_digest': digest(path.read_bytes()),
                    'executor': request['executor']['id'], 'status': 'completed', 'message': 'test',
                    'payload': self.knowledge(request), 'reasoning_ref': pin(self.root, raw_path)}
        target = self.root / 'bad-reply.yaml'
        save(target, response)
        before = (self.folder / 'report.yaml').read_bytes()
        with self.assertRaisesRegex(RecordError, 'does not belong'):
            validate_response(self.root, path, target)
        self.assertEqual(before, (self.folder / 'report.yaml').read_bytes())
        source = next((self.root / 'workspace/sources').glob('*/*.txt'))
        source.write_text('Tampered', encoding='utf-8')
        with self.assertRaisesRegex(RecordError, 'Stale or changed pin'):
            self.reply(path, request, self.knowledge(request))

    def test_invalid_inputs_and_payloads_are_rejected_at_both_boundaries(self):
        _, original = self.pending()
        before = (self.folder / 'report.yaml').read_bytes()
        for failure, message in (('budget', 'budget is not verified'),
                                 ('input_digest', 'Model input digest mismatch'),
                                 ('input_pin', 'Stale or changed pin'),
                                 ('payload', 'required property'),
                                 ('needs_input', 'required property|Additional properties')):
            request = deepcopy(original)
            content = {'status': 'completed', 'message': 'Synthetic reply', 'payload': self.knowledge(request)}
            if failure == 'budget':
                request['budget']['status'] = 'incomplete'
            elif failure == 'input_digest':
                request['input_digest'] = digest(b'Changed input')
            elif failure == 'input_pin':
                request['input_refs'][0]['digest'] = digest(b'Changed file')
            elif failure == 'payload':
                content['payload'] = {}
            else:
                content['status'] = 'needs_input'
            path = self.root / failure / 'request.yaml'
            save(path, request, 'request')
            output = path.parent / 'model-output.json'
            save(output, content)
            response = {'request_id': request['id'], 'request_digest': digest(path.read_bytes()),
                        'executor': request['executor']['id'], **content, 'reasoning_ref': pin(self.root, output)}
            with self.subTest(failure=failure, boundary='reasoning'), self.assertRaisesRegex(RecordError, message):
                reason(self.root, path, request, FileReasoning())
            with self.subTest(failure=failure, boundary='return'), self.assertRaisesRegex(RecordError, message):
                validate_return(self.root, path, response)
            self.assertFalse((path.parent / 'response.yaml').exists())
        self.assertEqual((self.folder / 'report.yaml').read_bytes(), before)

    def test_unanswered_business_question_stays_pending_without_invented_continuation(self):
        path, request = self.pending()
        self.reply(path, request, None, status='needs_input')
        first = advance(self.root, WI)
        second = advance(self.root, WI)
        self.assertEqual(first, second)
        self.assertEqual(first['action'], 'human_gate')
        self.assertEqual(len(list((self.root / 'workspace/pods').glob('*/*/*/request.yaml'))), 1)

    def test_budget_missing_or_exceeded_never_dispatches(self):
        self.assignment['executors']['knowledge']['counter'] = None
        self.persist_assignment()
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'blocked')
        self.assertEqual(result['budget']['status'], 'incomplete')
        path, request = Path(result['request']), read(result['request'])
        with self.assertRaisesRegex(RecordError, 'budget is not verified'):
            self.reply(path, request, self.knowledge(request))
        advance(self.root, WI, cancel_reason='Supply a verified budget.')
        self.assignment['executors']['knowledge']['counter'] = pin(self.root, self.root / 'counter.py')
        self.assignment['executors']['knowledge']['input_token_limit'] = 1
        self.persist_assignment()
        result = advance(self.root, WI)
        self.assertEqual(result['budget']['status'], 'exceeded')

    def test_mixed_source_other_pod_is_not_forced_into_use_case(self):
        path, request = self.pending()
        payload = self.knowledge(request)
        payload['groups'][0]['pod'] = 'architecture'
        self.reply(path, request, payload)
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'blocked')
        self.assertIn('architecture', str(result))
        self.assertFalse((self.root / 'workspace/artifacts').exists())

    def test_pod_index_is_supplied_and_mixed_strategy_scope_remains_unfinished(self):
        path, request = self.pending()
        index = 'pod-definitions/README.md'
        reference = pin(FRAMEWORK, FRAMEWORK / index, 'framework')
        self.assertIn(reference, request['input_refs'])
        attached = [i['text'] for i in request['model_input']['instructions'] if i['ref'] == reference]
        self.assertEqual(attached, [(FRAMEWORK / index).read_text(encoding='utf-8')])
        payload = self.knowledge(request)
        payload['groups'].append({'group_id': None, 'subject': 'Business purpose',
                                  'pod': 'product-strategy', 'members': request['model_input']['scope']})
        self.reply(path, request, payload)
        path, request = self.pending()
        self.assertEqual(request['role'], 'requirements')
        self.reply(path, request, self.requirements(request))
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'blocked')
        self.assertIn('incomplete', result['limitations'])
        self.assertTrue(any('product-strategy' in item for item in result['limitations']))
        self.assertEqual(len(result['outputs']), 1)
        self.assertFalse((self.root / 'workspace/artifacts/project-context').exists())

    def test_l2_error_routes_correction_and_preserves_old_version(self):
        path, request = self.pending()
        self.reply(path, request, self.knowledge(request))
        path, request = self.pending()
        payload = self.requirements(request)
        payload['candidates'][0]['use_case']['main_flow']['steps'][0]['actor'] = 'MISSING'
        self.reply(path, request, payload)
        path, request = self.pending()
        self.assertIsNotNone(request['model_input']['correction'])
        payload = self.requirements(request)
        payload['candidates'][0]['use_case']['main_flow']['steps'][0]['actor'] = 'system'
        self.reply(path, request, payload)
        self.assertEqual(advance(self.root, WI)['action'], 'completed')
        self.assertEqual(len(list((self.root / 'workspace/artifacts/use-case').glob('*.yaml'))), 2)

    def test_l3_tamper_missing_version_and_wrong_type(self):
        self.project_once()
        report = read(self.folder / 'report.yaml')
        path = self.root / report['outputs'][0]['location']
        document = read(path)
        document['header']['traceability'][0]['revision'] = 'not-retained'
        save(path, document)
        self.assertEqual(validate_links(self.root, path)['result'], 'incomplete')
        document['header']['traceability'][0]['revision'] = read(self.root / MAP)['sources'][0]['revision']
        document['header']['traceability'][0]['relation'] = 'invokes'
        save(path, document)
        self.assertEqual(validate_links(self.root, path)['result'], 'error')
        document['header']['traceability'][0]['relation'] = 'derived_from'
        save(path, document)
        source = next((self.root / 'workspace/sources').glob('*/*.txt'))
        source.write_text('Wrong bytes', encoding='utf-8')
        self.assertEqual(validate_links(self.root, path)['result'], 'error')

    def test_l4_self_review_cannot_complete_verified_conversion(self):
        self.assignment['operation'] = 'verified_conversion'
        self.persist_assignment()
        self.project_once()
        path, request = self.pending()
        self.assertEqual(request['role'], 'verification')
        payload = {'result': 'pass', 'observations': [], 'examined': request['model_input']['scope'],
                   'candidate_refs': [{'artifact_id': d['header']['artifact_id'], 'revision': d['header']['revision']}
                                      for d in request['model_input']['candidates']],
                   'independence': 'self_review', 'evidence': 'Synthetic self-review, no real model evaluation.'}
        self.reply(path, request, payload)
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'blocked')
        self.assertIn('self_review', result['limitations'])

    def test_l4_error_without_a_defect_is_rejected(self):
        self.policy['require_l4'] = True
        self.persist_policy()
        self.project_once()
        path, request = self.pending()
        payload = {'result': 'error', 'observations': [], 'examined': request['model_input']['scope'],
                   'candidate_refs': [{'artifact_id': d['header']['artifact_id'], 'revision': d['header']['revision']}
                                      for d in request['model_input']['candidates']],
                   'independence': 'independent', 'evidence': 'An error without an actionable observation.'}
        with self.assertRaisesRegex(RecordError, 'requires a defect observation'):
            self.reply(path, request, payload)
        self.assertFalse((path.parent / 'response.yaml').exists())

    def test_gates_by_mode_and_risk_do_not_select_validation_levels(self):
        assignment = deepcopy(self.assignment)
        assignment['operation'] = 'specification_acceptance'
        for risk, roles in [('R0', {'PO'}), ('R1', {'PO'}), ('R2', {'PO', 'TR', 'RO'}), ('R3', {'PO', 'TR', 'RO', 'RA', 'security'})]:
            gates = required_gates(self.config, assignment, self.policy, risk, 'spec')
            self.assertEqual({r for g in gates for r in g['roles']}, roles)
            self.assertTrue(all(g['enforced'] for g in gates))
        for mode in ('brownfield-0', 'brownfield-1', 'brownfield-2', 'brownfield-3'):
            gates = required_gates({**self.config, 'adoption_mode': mode}, assignment, self.policy, 'R2', 'spec')
            self.assertFalse(gates[0]['enforced'])
        policy = {**self.policy, 'stage3_gates': ['risk:R2:spec']}
        self.assertTrue(required_gates({**self.config, 'adoption_mode': 'brownfield-3'}, assignment, policy, 'R2', 'spec')[0]['enforced'])

    def test_human_gate_blocks_intake_until_exact_decision(self):
        self.assignment['triggers'] = ['first_of_kind']
        self.set_assessment(likelihood='high', to_class='R2')
        self.persist_assignment()
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'human_gate')
        self.assertFalse((self.root / MAP).exists())
        gate = result['gates'][0]
        decision = {'id': 'ADR-0001', 'gate': gate['id'], 'operation': self.assignment['operation'], 'boundary': 'intake',
                    'basis_digest': gate['basis_digest'], 'reviewer': 'human-tr', 'role': 'TR',
                    'decided_at': datetime.now(timezone.utc).isoformat(), 'outcome': 'approve', 'reason': 'Synthetic fixture only',
                    'conditions': [], 'evidence_refs': []}
        save(self.folder / 'decisions-gates.yaml', {'decisions': [decision]}, 'decisions')
        self.assertEqual(advance(self.root, WI)['action'], 'await_response')

    def test_strict_records_unknown_settings_and_path_escape(self):
        bad = deepcopy(self.assignment)
        bad['skip_checks'] = True
        with self.assertRaises(RecordError):
            validate('assignment', bad)
        self.policy['stage3_gates'] = ['unimplemented-condition']
        self.persist_policy()
        with self.assertRaisesRegex(RecordError, 'Unknown Stage 3'):
            advance(self.root, WI)
        from validate_records import inside
        with self.assertRaises(RecordError):
            inside(self.root, '../escape')

    def test_source_bytes_and_locators_are_preserved(self):
        data = 'Привет\r\nWorld\n'.encode('utf-8')
        (self.root / 'input.txt').write_bytes(data)
        self.assignment['scope']['sources'][0]['digest'] = digest(data)
        self.persist_assignment()
        mapping = intake(self.root, self.assignment)
        source = mapping['sources'][0]
        self.assertEqual((self.root / source['location']).read_bytes(), data)
        fragment = mapping['work_items'][0]['analysis_scope'][0]
        self.assertEqual(excerpt(self.root, mapping, fragment)['text'].encode('utf-8'), data)

    def test_interrupted_apply_recovers_from_transaction_files(self):
        target = self.root / MAP
        save(target, {'sources': [], 'groups': [], 'work_items': []}, 'map')
        before = digest(target.read_bytes())
        plan = self.folder / 'deltas/CRP-0001.apply.yaml'
        data = {'basis': [pin(self.root, target)], 'writes': [
            {'location': MAP, 'before': before, 'content': render({'sources': [], 'groups': [], 'work_items': []})},
            {'location': (self.folder / 'report.yaml').relative_to(self.root).as_posix(), 'before': None, 'content': '{}\n'}]}
        with patch('agent_tools.atomic_text', side_effect=OSError('Simulated interruption')):
            with self.assertRaises(OSError):
                transaction(self.root, plan, data)
        self.assertTrue(plan.exists())
        transaction(self.root, plan)
        self.assertFalse(plan.exists())
        self.assertEqual(read(self.folder / 'report.yaml'), {})

    def test_completed_retry_reuses_actual_checks(self):
        self.project_once()
        self.assertEqual(advance(self.root, WI)['action'], 'completed')
        with patch('agent_tools.validate_artifact', side_effect=AssertionError('Unchanged local checks repeated')):
            with patch('agent_tools.validate_links', side_effect=AssertionError('Unchanged L3 repeated')):
                self.assertEqual(advance(self.root, WI)['action'], 'completed')

    def test_distinct_origins_with_identical_bytes_remain_distinct_sources(self):
        other = self.root / 'same-content.txt'
        other.write_bytes((self.root / 'input.txt').read_bytes())
        self.assignment['scope']['sources'].append({'location': str(other), 'digest': digest(other.read_bytes())})
        self.persist_assignment()
        mapping = intake(self.root, self.assignment)
        self.assertEqual(len(mapping['sources']), 2)
        self.assertEqual(len({s['artifact_id'] for s in mapping['sources']}), 2)

    def test_missing_source_can_be_retrieved_without_losing_its_identity(self):
        path = self.root / 'input.txt'
        original = path.read_bytes()
        path.unlink()
        self.assertEqual(advance(self.root, WI)['action'], 'blocked')
        before = read(self.root / MAP)
        self.assertIsNone(before['sources'][0]['revision'])
        path.write_bytes(original)
        self.assertEqual(advance(self.root, WI)['action'], 'await_response')
        after = read(self.root / MAP)
        self.assertEqual(before['sources'][0]['artifact_id'], after['sources'][0]['artifact_id'])

    def test_new_source_version_keeps_old_pin_and_uses_fresh_fragment_ids(self):
        old = intake(self.root, self.assignment)
        original = old['sources'][0]
        path = self.root / 'input.txt'
        path.write_text('Changed conditions.\n', encoding='utf-8')
        assignment = deepcopy(self.assignment)
        assignment['work_item'] = 'WI-002-changed'
        assignment['scope']['sources'][0]['digest'] = digest(path.read_bytes())
        updated = intake(self.root, assignment)
        current = updated['sources'][-1]
        self.assertEqual(original['artifact_id'], current['artifact_id'])
        self.assertNotEqual(original['revision'], current['revision'])
        self.assertTrue({f['element_id'] for f in original['fragments']}.isdisjoint({f['element_id'] for f in current['fragments']}))
        self.assertIn('Reserve', excerpt(self.root, updated, old['work_items'][0]['analysis_scope'][0])['text'])

    def test_l4_defect_is_corrected_and_rechecked_without_erasing_evidence(self):
        self.policy['require_l4'] = True
        self.persist_policy()
        self.project_once()
        path, request = self.pending()
        candidates = [{'artifact_id': d['header']['artifact_id'], 'revision': d['header']['revision']}
                      for d in request['model_input']['candidates']]
        defect = {'result': 'error', 'observations': [{'kind': 'defect', 'issue': 'Synthetic unsupported statement',
                  'source_refs': request['model_input']['scope'], 'affected_operations': ['draft_conversion']}],
                  'examined': request['model_input']['scope'], 'candidate_refs': candidates,
                  'independence': 'independent', 'evidence': 'Synthetic review fixture, not a model-quality result.'}
        self.reply(path, request, defect)
        path, request = self.pending()
        self.assertEqual(request['role'], 'requirements')
        self.assertIn('L4', request['model_input']['correction'])
        payload = self.requirements(request)
        payload['candidates'][0]['description'] = 'Corrected synthetic statement.'
        self.reply(path, request, payload)
        path, request = self.pending()
        self.assertEqual(request['role'], 'verification')
        fixed = {**defect, 'result': 'pass', 'observations': [], 'resolved_findings': ['F-0001'],
                 'examined': request['model_input']['scope'],
                 'candidate_refs': [{'artifact_id': d['header']['artifact_id'], 'revision': d['header']['revision']}
                                    for d in request['model_input']['candidates']]}
        self.reply(path, request, fixed)
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'completed', result)
        report = read(self.folder / 'report.yaml')
        self.assertEqual(report['findings'][0]['resolution']['status'], 'resolved')
        self.assertEqual({c['result'] for c in report['checks'] if c['check'] == 'L4'}, {'pass', 'error'})

    def test_source_conflict_stays_open_in_allowed_partial_draft(self):
        self.policy['draft_limitations'] = ['incomplete']
        self.persist_policy()
        self.assignment['acceptance_criteria']['allow_limitations'] = ['incomplete']
        self.persist_assignment()
        path, request = self.pending()
        payload = self.knowledge(request)
        payload['findings'] = [{'issue': 'Source confirmation condition is unresolved.',
                                'source_refs': request['model_input']['scope'], 'affected_operations': ['specification_acceptance']}]
        self.reply(path, request, payload)
        path, request = self.pending()
        self.assertEqual(request['model_input']['records']['findings'][0]['resolution']['status'], 'open')
        self.reply(path, request, self.requirements(request))
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'completed')
        self.assertNotIn('incomplete', result['limitations'], 'A question scoped only to acceptance does not block this draft operation.')
        self.assertEqual(read(self.folder / 'report.yaml')['findings'][0]['resolution']['status'], 'open')

    def test_exhausted_correction_budget_does_not_repeat_model_calls(self):
        self.assignment['limits']['correction_attempts'] = 0
        self.persist_assignment()
        path, request = self.pending()
        self.reply(path, request, self.knowledge(request))
        path, request = self.pending()
        payload = self.requirements(request)
        payload['candidates'][0]['use_case']['main_flow']['steps'][0]['actor'] = 'MISSING'
        self.reply(path, request, payload)
        before = list((self.root / 'workspace/pods').glob('*/*/*/request.yaml'))
        self.assertEqual(advance(self.root, WI)['action'], 'blocked')
        self.assertEqual(advance(self.root, WI)['action'], 'blocked')
        self.assertEqual(before, list((self.root / 'workspace/pods').glob('*/*/*/request.yaml')))

    def test_unprocessed_material_cannot_be_marked_handled_without_evidence(self):
        path, request = self.pending()
        payload = self.knowledge(request)
        payload['groups'] = []
        with self.assertRaisesRegex(RecordError, 'no group, candidate trace'):
            self.reply(path, request, payload)
        self.assertTrue(read(self.root / MAP)['work_items'][0]['unexamined'])

    def test_empty_finding_references_do_not_account_for_a_fragment(self):
        path, request = self.pending()
        payload = self.knowledge(request)
        payload['groups'] = []
        payload['handling'] = [{'source_ref': request['model_input']['scope'][0], 'finding_refs': []}]
        with self.assertRaisesRegex(RecordError, 'Handling needs'):
            self.reply(path, request, payload)
        self.assertTrue(read(self.root / MAP)['work_items'][0]['unexamined'])
        self.assertFalse(read(self.folder / 'report.yaml')['handoffs'])
        self.assertFalse((path.parent / 'response.yaml').exists())

    def test_risk_lowering_requires_ro_authority(self):
        path = self.root / self.assignment['risk_ref']['location']
        risk = read(path)
        risk['decisions'][0]['to_class'] = 'R2'
        risk['decisions'].append({'id': 'DEC-0002', 'work_item': WI, 'from_class': 'R2',
                                 'to_class': 'R1', 'raised_by': 'human', 'approved_by': 'human-po',
                                 'likelihood': 'medium', 'consequence': 'medium', 'critical': False,
                                 'rationale': 'Synthetic lowering authority check.'})
        def persist():
            save(path, risk, 'risk_register')
            self.assignment['risk_ref'] = pin(self.root, path)
            self.assignment['risk_decision'] = 'DEC-0002'
            self.persist_assignment()
        persist()
        with self.assertRaisesRegex(RecordError, 'RO authority'):
            collect_configuration(self.root, WI)
        risk['decisions'][-1]['approved_by'] = 'human-ro'
        persist()
        self.assertEqual(collect_configuration(self.root, WI)[5], 'R1')

    def test_risk_trigger_mismatch_stops_before_intake(self):
        cases = [
            ({'critical': True, 'to_class': 'R3'}, [], 'Critical trigger'),
            ({'critical': False, 'to_class': 'R1'}, ['critical'], 'Critical trigger'),
            ({'critical': False, 'to_class': 'R1'}, ['first_of_kind'], 'high likelihood'),
        ]
        for assessment, triggers, message in cases:
            with self.subTest(triggers=triggers, assessment=assessment):
                self.set_assessment(**assessment)
                self.assignment['triggers'] = triggers
                self.persist_assignment()
                with self.assertRaisesRegex(RecordError, message):
                    advance(self.root, WI)
                self.assertFalse((self.root / MAP).exists())
                self.assertFalse((self.root / 'workspace/pods').exists())
        self.set_assessment(likelihood='high', to_class='R2')
        self.persist_assignment()
        self.assertEqual(collect_configuration(self.root, WI)[5], 'R2')

    def test_risk_scoring_rules_are_pinned(self):
        references = collect_configuration(self.root, WI)[6]
        locations = {ref['location'] for ref in references if ref.get('root') == 'framework'}
        self.assertTrue({'risk-model/scoring/matrix.md', 'tooling/validate_records.py'} <= locations)

    def test_changed_gate_basis_does_not_reuse_approval(self):
        self.assignment['triggers'] = ['first_of_kind']
        self.set_assessment(likelihood='high', to_class='R2')
        self.persist_assignment()
        initial = advance(self.root, WI)
        gate = initial['gates'][0]
        decision = {'id': 'ADR-0001', 'gate': gate['id'], 'operation': 'draft_conversion', 'boundary': 'intake',
                    'basis_digest': gate['basis_digest'], 'reviewer': 'human-tr', 'role': 'TR',
                    'decided_at': datetime.now(timezone.utc).isoformat(), 'outcome': 'approve', 'reason': 'Synthetic',
                    'conditions': [], 'evidence_refs': []}
        save(self.folder / 'decisions-gates.yaml', {'decisions': [decision]}, 'decisions')
        self.policy['require_l4'] = True
        self.persist_policy()
        self.assertEqual(advance(self.root, WI)['action'], 'human_gate')

    def test_r0_after_return_audit_is_retained_without_blocking_draft(self):
        risk = read(self.root / self.assignment['risk_ref']['location'])
        risk['decisions'][0]['to_class'] = 'R0'
        risk['decisions'][0]['consequence'] = 'low'
        save(self.root / self.assignment['risk_ref']['location'], risk)
        self.assignment['risk_ref'] = pin(self.root, self.root / self.assignment['risk_ref']['location'])
        self.persist_assignment()
        self.policy['r0_audit'] = {'selected': True, 'boundary': 'after_return', 'basis': 'Synthetic recorded selection'}
        self.persist_policy()
        self.project_once()
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'completed')
        self.assertTrue(any(g['id'] == 'r0_audit' for g in read(self.folder / 'report.yaml')['gate_requirements']))
        self.assertTrue(any('Post-return audit' in text for text in result['limitations']))

    def test_revoked_gate_blocks_pending_response_application(self):
        self.assignment['triggers'] = ['first_of_kind']
        self.set_assessment(likelihood='high', to_class='R2')
        self.persist_assignment()
        gate = advance(self.root, WI)['gates'][0]
        decision = {'id': 'ADR-0001', 'gate': gate['id'], 'operation': 'draft_conversion', 'boundary': 'intake',
                    'basis_digest': gate['basis_digest'], 'reviewer': 'human-tr', 'role': 'TR',
                    'decided_at': '2026-01-01T10:00:00+00:00', 'outcome': 'approve', 'reason': 'Synthetic',
                    'conditions': [], 'evidence_refs': []}
        decisions_path = self.folder / 'decisions-gates.yaml'
        save(decisions_path, {'decisions': [decision]}, 'decisions')
        path, request = self.pending()
        revoked = {**decision, 'id': 'ADR-0002', 'decided_at': '2026-01-01T11:00:00+00:00', 'outcome': 'reject'}
        save(decisions_path, {'decisions': [decision, revoked]}, 'decisions')
        result = self.reply(path, request, self.knowledge(request))
        self.assertEqual(result['action'], 'human_gate')
        self.assertFalse(read(self.folder / 'report.yaml')['handoffs'])
        self.assertTrue(read(self.root / MAP)['work_items'][0]['unexamined'])

    def test_overlapping_gates_share_one_named_reviewer_decision(self):
        self.assignment['triggers'] = ['first_of_kind', 'new_external']
        self.set_assessment(likelihood='high', to_class='R2')
        self.persist_assignment()
        gates = advance(self.root, WI)['gates']
        self.assertEqual(len({g['basis_digest'] for g in gates}), 1)
        decision = {'id': 'ADR-0001', 'gate': [g['id'] for g in gates], 'operation': 'draft_conversion', 'boundary': 'intake',
                    'basis_digest': gates[0]['basis_digest'], 'reviewer': 'human-tr', 'role': 'TR',
                    'decided_at': '2026-01-01T10:00:00+00:00', 'outcome': 'approve', 'reason': 'Synthetic combined review',
                    'conditions': [], 'evidence_refs': []}
        save(self.folder / 'decisions-gates.yaml', {'decisions': [decision]}, 'decisions')
        self.assertEqual(advance(self.root, WI)['action'], 'await_response')

    def test_ambiguous_source_and_risk_identities_are_rejected(self):
        mapping = intake(self.root, self.assignment)
        mapping['sources'].append(deepcopy(mapping['sources'][0]))
        with self.assertRaisesRegex(RecordError, 'Duplicate record identity'):
            validate('map', mapping)
        register = read(self.root / self.assignment['risk_ref']['location'])
        register['decisions'].append(deepcopy(register['decisions'][0]))
        with self.assertRaisesRegex(RecordError, 'Duplicate record identity'):
            validate('risk_register', register)

    def test_unavailable_package_blocks_before_intake_or_model_dispatch(self):
        replacement = self.root / 'replacement-package'
        replacement.mkdir()
        for name in ('schema.json', 'checks-schema.json', 'checks.yaml'):
            shutil.copyfile(FRAMEWORK / 'templates/use-case' / name, replacement / name)
        schema = read(replacement / 'schema.json')
        schema['$defs']['header']['properties']['template_version']['const'] = '9.9.9'
        save(replacement / 'schema.json', schema)
        with patch('orchestrate.package_for', return_value=replacement), patch('validate_records.package_for', return_value=replacement):
            with self.assertRaisesRegex(RecordError, 'package version is not available'):
                advance(self.root, WI)
        self.assertFalse((self.root / MAP).exists())
        self.assertFalse((self.root / 'workspace/pods').exists())

    def test_changed_seed_invalidates_preflight_before_intake_or_dispatch(self):
        replacement = self.root / 'replacement-package'
        shutil.copytree(FRAMEWORK / 'templates/use-case', replacement)
        with patch('orchestrate.package_for', return_value=replacement), patch('validate_records.package_for', return_value=replacement):
            collect_configuration(self.root, WI)
            seed = read(replacement / 'template.yaml')
            seed['header']['family'] = '{{catalog}}'
            save(replacement / 'template.yaml', seed)
            with self.assertRaisesRegex(ConfigurationError, 'family marker'):
                advance(self.root, WI)
        self.assertFalse((self.root / MAP).exists())
        self.assertFalse((self.root / 'workspace/pods').exists())

    def test_cli_returns_utf8_for_unicode_workspace_paths(self):
        target = self.root / 'проект-東京'
        for location in ('project.yaml', 'policy.yaml', 'authority.yaml', 'counter.py',
                         'workspace/risks/risk-register.yaml', 'workspace/work-items/' + WI + '/description.yaml'):
            path = target / location
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.root / location, path)
        command = [sys.executable, str(FRAMEWORK / 'tooling/orchestrate.py'), str(target), WI]
        result = json.loads(subprocess.check_output(command, text=True, encoding='utf-8'))
        self.assertEqual(result['action'], 'await_response')
        self.assertIn('проект-東京', result['request'])

    def test_l3_rejects_another_product_and_source_artifact_id_collision(self):
        self.project_once()
        output = read(self.folder / 'report.yaml')['outputs'][0]
        path = self.root / output['location']
        original = read(path)
        target = deepcopy(original)
        target['header'].update(artifact_id='TARGET-1', product='Another Product', traceability=[])
        target_path = path.with_name('target.yaml')
        save(target_path, target)
        candidate = deepcopy(original)
        candidate['header']['traceability'] = [{'from': original['use_case']['main_flow']['steps'][0]['id'],
                                               'relation': 'invokes', 'artifact_id': 'TARGET-1', 'revision': '1'}]
        save(path, candidate)
        self.assertEqual(validate_links(self.root, path)['result'], 'error')
        target['header'].update(artifact_id=read(self.root / MAP)['sources'][0]['artifact_id'], product='Test Product')
        save(target_path, target)
        save(path, original)
        self.assertEqual(validate_links(self.root, path)['result'], 'error')


class RiskAssessmentTests(unittest.TestCase):
    """Risk contract checks in memory; no project or model execution."""

    def setUp(self):
        self.register = {'version': '0.2.0', 'product': 'Synthetic',
                         'tolerances': {'drift': None, 'non_determinism': None}, 'risks': [],
                         'decisions': [{'id': 'DEC-1', 'work_item': WI, 'from_class': None, 'to_class': 'R1',
                                        'likelihood': 'medium', 'consequence': 'medium', 'critical': False,
                                        'raised_by': 'human', 'approved_by': 'human-ro',
                                        'rationale': 'Synthetic known operation with contained consequences.'}],
                         'escalations': []}

    def test_matrix_cells_and_critical_override(self):
        matrix = {'low': ['R0', 'R1', 'R2'], 'medium': ['R0', 'R1', 'R2'], 'high': ['R1', 'R2', 'R3']}
        documented = {}
        for line in (FRAMEWORK / 'risk-model/scoring/matrix.md').read_text(encoding='utf-8').splitlines():
            cells = [cell.strip() for cell in line.strip('|').split('|')]
            if len(cells) == 4 and cells[0] in matrix:
                documented[cells[0]] = cells[1:]
        self.assertEqual(documented, matrix)
        decision = self.register['decisions'][0]
        for likelihood, row in matrix.items():
            for consequence, expected in zip(('low', 'medium', 'high'), row):
                for critical in (False, True):
                    minimum = 'R3' if critical else expected
                    for proposed in ('R0', 'R1', 'R2', 'R3'):
                        with self.subTest(likelihood=likelihood, consequence=consequence,
                                          critical=critical, proposed=proposed):
                            decision.update(likelihood=likelihood, consequence=consequence,
                                            critical=critical, to_class=proposed)
                            if proposed < minimum:
                                with self.assertRaisesRegex(RecordError, 'assessed minimum ' + minimum):
                                    validate('risk_register', self.register)
                            else:
                                validate('risk_register', self.register)

    def test_missing_assessment_and_legacy_records_are_rejected(self):
        for field in ('likelihood', 'consequence', 'critical'):
            register = deepcopy(self.register)
            del register['decisions'][0][field]
            with self.subTest(missing=field), self.assertRaisesRegex(RecordError, field):
                validate('risk_register', register)
        for field, value in (('critical', None), ('likelihood', 'unknown'), ('rationale', '   ')):
            register = deepcopy(self.register)
            register['decisions'][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(RecordError, field):
                validate('risk_register', register)
        self.register['version'] = '0.1.0'
        with self.assertRaisesRegex(RecordError, 'version'):
            validate('risk_register', self.register)

    def test_unimplemented_tolerances_are_rejected(self):
        validate('risk_register', self.register)
        for field in ('drift', 'non_determinism'):
            for value in (0, 0.1, '5%', False):
                register = deepcopy(self.register)
                register['tolerances'][field] = value
                with self.subTest(field=field, value=value), self.assertRaisesRegex(RecordError, 'tolerances'):
                    validate('risk_register', register)

    def test_individual_risk_entries_cannot_bypass_the_floor(self):
        entry = {'id': 'RISK-1', 'summary': 'Synthetic core change', 'likelihood': 'high',
                 'consequence': 'high', 'critical': False, 'class': 'R2', 'status': 'open',
                 'owner': 'human-ro', 'mitigations': [], 'burn_down': None, 'reassessed_from': None}
        self.register['risks'] = [entry]
        with self.assertRaisesRegex(RecordError, 'RISK-1.*minimum R3'):
            validate('risk_register', self.register)
        entry.update(likelihood='low', consequence='low', critical=True)
        with self.assertRaisesRegex(RecordError, 'RISK-1.*minimum R3'):
            validate('risk_register', self.register)
        entry['class'] = 'R3'
        validate('risk_register', self.register)


class ProductStrategyTests(unittest.TestCase):
    """Neutral fixtures exercise routing and authority, not semantic model quality."""

    persist_assignment = FileOrchestrationTests.persist_assignment
    persist_policy = FileOrchestrationTests.persist_policy
    candidate = FileOrchestrationTests.candidate
    requirements = FileOrchestrationTests.requirements

    def setUp(self):
        FileOrchestrationTests.setUp(self)
        self.assignment['packages'].append({'artifact_type': 'project_context', 'template_version': '0.1.0'})
        self.assignment['executors']['product-strategy'] = {**self.assignment['executors']['requirements'], 'id': 'test-strategy'}
        self.assignment['limits']['correction_attempts'] = 3
        self.persist_assignment()

    def context(self, request):
        data = request['model_input']
        previous = next(iter(data['candidates']), None)
        identity = previous['header']['artifact_id'] if previous else next(iter(data['headers']))
        body = deepcopy(previous['project_context'] if previous else read(FRAMEWORK / 'templates/project-context/examples/valid.yaml')['project_context'])
        if not previous:
            for block, items in body.items():
                for item in items or []:
                    item['id'] = 'new:' + item['id']
        if data['records']['decisions'] and body['open_issues']:
            body['goals_and_success_criteria'][0]['success_criteria'] = data['records']['decisions'][0]['decision']['reason']
            body['open_issues'] = []
        refs = list(data['scope'])
        if previous:
            refs += [{k: link[k] for k in ('artifact_id', 'revision', 'element_id') if k in link}
                     for link in previous['header']['traceability']]
        refs += [a['ref'] for a in data['records']['decisions']]
        links = []
        for block, items in body.items():
            if block == 'open_issues':
                continue
            for item in items or []:
                for ref in refs:
                    link = {'from': item['id'], 'relation': 'derived_from', **ref}
                    if link not in links:
                        links.append(link)
        return {'processed': data['scope'], 'candidates': [{'artifact_id': identity, 'title': 'Service context',
                'description': 'Synthetic context fixture.', 'traceability': links, 'project_context': body}],
                'findings': [], 'handling': [], 'ownership': 'One context owner in this synthetic assignment.',
                'resolved_findings': [a['finding_id'] for a in data['records']['decisions']]}

    def adapter(self, calls, *, pause=False, defect=False, separate=False, open_issue=False, review_gap=False, review_pause=False):
        fixture = self

        class Fixture:
            def respond(self, data, executor, exchange):
                role = data['output_contract']['payload']['$ref'].split('payload_')[1]
                calls.append(role)
                if role == 'knowledge':
                    groups = []
                    roles = ['product-strategy', 'requirements']
                    if separate:
                        roles = ['product-strategy' if data['scope'][0]['artifact_id'] == 'SRC-0001' else 'requirements']
                    for pod in roles:
                        old = next((g for g in data['records']['groups'] if g['pod'] == pod), None)
                        groups.append({'group_id': old['id'] if old else None, 'subject': pod,
                                       'pod': pod, 'members': data['scope']})
                    payload = {'processed': data['scope'], 'groups': groups, 'findings': [], 'handling': []}
                elif role == 'product-strategy':
                    if pause and not data['records']['decisions'] and not data['candidates']:
                        return {'status': 'needs_input', 'message': 'Which service boundary is intended?', 'payload': {'kind': 'business_decision', 'refs': []}}
                    payload = fixture.context({'model_input': data})
                    if open_issue and calls.count(role) == 1:
                        body = payload['candidates'][0]['project_context']
                        body['goals_and_success_criteria'][0]['success_criteria'] = None
                        body['open_issues'] = [{'id': 'new:question', 'element_id': body['goals_and_success_criteria'][0]['id'],
                                               'field': 'success_criteria', 'question': 'Which pilot success criterion applies?'}]
                    if defect and calls.count(role) == 1:
                        payload['candidates'][0]['traceability'][0]['from'] = 'UNKNOWN'
                elif role == 'requirements':
                    fixture.assertTrue(all('use_case' in d for d in data['candidates']))
                    fixture.assertFalse(set(data['headers']) & {d['header']['artifact_id'] for d in data['dependencies'] if 'header' in d})
                    payload = fixture.requirements({'model_input': data})
                    contexts = [d for d in data['dependencies'] if d.get('header', {}).get('artifact_type') == 'project_context']
                    context = max(contexts, key=lambda d: int(d['header']['revision'])) if contexts else None
                    if context:
                        payload['candidates'][0]['traceability'] = [link for link in payload['candidates'][0]['traceability']
                            if link['artifact_id'] != context['header']['artifact_id']]
                        payload['candidates'][0]['traceability'].append({'from': payload['candidates'][0]['use_case']['main_flow']['steps'][0]['id'],
                            'relation': 'derived_from', 'artifact_id': context['header']['artifact_id'],
                            'revision': context['header']['revision'], 'element_id': context['project_context']['goals_and_success_criteria'][0]['id']})
                else:
                    linked_answers = {(r['artifact_id'], r['revision'])
                        for doc in data['candidates'] + data['dependencies'] if 'header' in doc
                        for r in doc['header']['traceability'] if r['artifact_id'].startswith(WI + '.DEC-')}
                    attached_answers = {(d['ref']['artifact_id'], d['ref']['revision'])
                                        for d in data['dependencies'] if 'decision' in d}
                    fixture.assertTrue(linked_answers <= attached_answers, 'L4 needs actual linked answers, not only their IDs.')
                    for answer in (d for d in data['dependencies'] if 'decision' in d):
                        for evidence in answer['decision']['evidence_refs']:
                            fixture.assertTrue(any(d.get('ref') == evidence and 'text' in d for d in data['dependencies']))
                    if review_pause and calls.count(role) == 1:
                        return {'status': 'needs_input', 'message': 'Confirm the source interpretation before review.', 'payload': {'kind': 'business_decision', 'refs': []}}
                    payload = {'result': 'pass', 'observations': [], 'examined': data['scope'],
                               'candidate_refs': [{'artifact_id': d['header']['artifact_id'], 'revision': d['header']['revision']} for d in data['candidates']],
                               'independence': 'independent', 'evidence': 'Synthetic controller test; no assertion of model quality.',
                               'resolved_findings': [a['finding_id'] for a in data['records']['decisions']]}
                    if separate:
                        expected = 'project_context' if data['scope'][0]['artifact_id'] == 'SRC-0001' else 'use_case'
                        fixture.assertTrue(data['candidates'])
                        fixture.assertTrue(all(d['header']['artifact_type'] == expected for d in data['candidates']))
                    if review_gap and calls.count(role) == 1:
                        target = next(d['header'] for d in data['candidates'] if d['header']['artifact_type'] == 'project_context')
                        payload.update(result='incomplete', observations=[{'kind': 'source_gap', 'source_refs': data['scope'],
                            'target_refs': [{k: target[k] for k in ('artifact_id', 'revision')}],
                            'issue': 'Confirm which service boundary applies.', 'affected_operations': ['verified_conversion', 'specification_acceptance']}])
                return {'status': 'completed', 'message': 'Synthetic fixture response', 'payload': payload}
        return Fixture()

    def approve(self, gate, *, reason='Use the documented service area.', outcome='approve'):
        if gate['boundary'] == 'spec' and self.assignment['operation'] == 'specification_acceptance':
            commit_fixture(self, self.assignment['work_item'])
        path = self.folder / 'decisions-gates.yaml'
        data = read(path) if path.exists() else {'decisions': []}
        for role in gate['roles']:
            data['decisions'].append({'id': 'DEC-' + str(len(data['decisions']) + 1), 'gate': gate['id'],
                'operation': self.assignment['operation'], 'boundary': gate['boundary'], 'basis_digest': gate['basis_digest'],
                'reviewer': self.policy['reviewers'][role], 'role': role, 'decided_at': datetime.now(timezone.utc).isoformat(),
                'outcome': outcome, 'reason': reason, 'conditions': [], 'evidence_refs': []})
        save(path, data, 'decisions')

    def file_executors(self):
        # A local repository and file adapter in a disposable fixture, never real approval evidence.
        self.assignment['baseline'] = {'repository': str(FRAMEWORK), 'commit': subprocess.check_output(
            ['git', '-C', str(FRAMEWORK), 'rev-parse', 'HEAD'], text=True).strip()}
        for executor in self.assignment['executors'].values():
            if executor:
                executor['kind'] = 'manual'
        self.persist_assignment()

    def test_explicit_context_reference_checks_product_and_element(self):
        document = read(FRAMEWORK / 'templates/project-context/examples/valid.yaml')
        document['header']['product'] = self.config['product']
        path = self.root / 'workspace/artifacts/project-context/context.yaml'
        save(path, document)
        self.assignment['scope']['artifact_refs'] = [{'artifact_id': 'ART-0001', 'revision': '1', 'element_id': 'MISSING'}]
        self.persist_assignment()
        with self.assertRaisesRegex(RecordError, 'no such element'):
            collect_configuration(self.root, WI)
        self.assignment['scope']['artifact_refs'][0]['element_id'] = document['project_context']['goals_and_success_criteria'][0]['id']
        self.persist_assignment()
        collect_configuration(self.root, WI)
        document['header']['product'] = 'Another product'
        save(path, document)
        with self.assertRaisesRegex(RecordError, 'another product'):
            collect_configuration(self.root, WI)

    def test_mixed_source_routes_context_then_requirements_with_typed_traces(self):
        self.policy['require_l4'] = True
        self.persist_policy()
        calls = []
        result = run(self.root, WI, reasoning=self.adapter(calls))
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(calls, ['knowledge', 'product-strategy', 'requirements', 'verification'])
        docs = [read(self.root / o['location']) for o in result['outputs']]
        self.assertEqual({d['header']['artifact_type'] for d in docs}, {'project_context', 'use_case'})
        self.assertEqual(len(result['outputs']), 2)
        self.assertTrue(list((self.root / 'projection/specifications/project-context').glob('*.yaml')))
        for output in result['outputs']:
            self.assertEqual(validate_links(self.root, self.root / output['location'])['result'], 'pass')
        run(self.root, WI, reasoning=self.adapter(calls))
        self.assertEqual(len(calls), 4, 'Resume must reuse current results without new model calls.')

    def test_two_sources_merge_into_one_context_with_stable_identity(self):
        extra = self.root / 'second.txt'
        extra.write_text('The service operates within one agreed district.\n', encoding='utf-8')
        self.assignment['scope']['sources'].append({'location': str(extra), 'digest': digest(extra.read_bytes())})
        self.persist_assignment()
        calls = []
        result = run(self.root, WI, reasoning=self.adapter(calls))
        self.assertEqual(result['action'], 'completed', result)
        context = next(read(self.root / o['location']) for o in result['outputs'] if 'project-context' in o['location'])
        self.assertEqual(context['header']['revision'], '2')
        self.assertEqual({r['artifact_id'] for r in context['header']['traceability']}, {'SRC-0001', 'SRC-0002'})
        old = read(next((self.root / 'workspace/artifacts/project-context').glob('*-r1.yaml')))
        self.assertEqual(context['project_context'], old['project_context'])

    def test_question_gate_answer_is_traced_and_rechecked_without_changing_assignment(self):
        calls = []
        adapter = self.adapter(calls, pause=True)
        before = (self.folder / 'description.yaml').read_bytes()
        stopped = run(self.root, WI, reasoning=adapter)
        self.assertEqual(stopped['action'], 'human_gate', stopped)
        gate = next(g for g in stopped['gates'] if g['id'].startswith('resolution:'))
        self.assertEqual(gate['roles'], ['PO'])
        self.approve(gate)
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual((self.folder / 'description.yaml').read_bytes(), before)
        report = read(self.folder / 'report.yaml')
        self.assertEqual(report['findings'][0]['resolution']['status'], 'resolved')
        context = next(read(self.root / o['location']) for o in result['outputs'] if 'project-context' in o['location'])
        self.assertTrue(any(link['artifact_id'].startswith(WI + '.DEC-') for link in context['header']['traceability']))
        self.assertEqual(validate_links(self.root, self.root / next(o['location'] for o in result['outputs'] if 'project-context' in o['location']))['result'], 'pass')

    def test_unrelated_group_progresses_while_strategy_question_waits(self):
        extra = self.root / 'independent.txt'
        extra.write_text('Reserve an item; reject unavailable items.\n', encoding='utf-8')
        self.assignment['scope']['sources'].append({'location': str(extra), 'digest': digest(extra.read_bytes())})
        self.persist_assignment()
        calls = []
        result = run(self.root, WI, reasoning=self.adapter(calls, pause=True, separate=True))
        self.assertEqual(result['action'], 'human_gate', result)
        self.assertIn('requirements', calls)
        self.assertEqual(len(read(self.folder / 'report.yaml')['outputs']), 1)

    def test_context_error_is_corrected_before_its_dependent_reference(self):
        calls = []
        result = run(self.root, WI, reasoning=self.adapter(calls, defect=True))
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(calls.count('product-strategy'), 2)
        report = read(self.folder / 'report.yaml')
        corrections = [read(self.root / h['request']['location']) for h in report['handoffs']]
        self.assertEqual([r['role'] for r in corrections if r['model_input']['correction']], ['product-strategy', 'requirements'])

    def test_strategy_producer_cannot_be_its_independent_verifier(self):
        self.policy['require_l4'] = True
        self.persist_policy()
        self.assignment['executors']['verification']['id'] = self.assignment['executors']['product-strategy']['id']
        self.persist_assignment()
        with self.assertRaisesRegex(RecordError, 'self-review'):
            run(self.root, WI, reasoning=self.adapter([]))

    def test_artifact_open_issue_requires_answer_before_verified_return(self):
        self.assignment['operation'] = 'verified_conversion'
        self.file_executors()
        calls = []
        adapter = self.adapter(calls, open_issue=True)
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'human_gate', result)
        self.assertNotIn('requirements', calls, 'The same source depends on the unanswered context.')
        self.approve(result['gates'][0], reason='At least 95 percent of appointments are completed.')
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'completed', result)
        self.assertFalse(read(self.root / result['outputs'][0]['location'])['project_context']['open_issues'])

    def test_l4_source_gap_returns_to_context_owner_then_rechecks(self):
        self.assignment['operation'] = 'verified_conversion'
        self.file_executors()
        calls = []
        adapter = self.adapter(calls, review_gap=True)
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'human_gate', result)
        self.approve(result['gates'][0])
        evidence = self.root / 'answer-evidence.txt'
        evidence.write_text('The authorized service boundary is one district.\n', encoding='utf-8')
        decisions = read(self.folder / 'decisions-gates.yaml')
        decisions['decisions'][-1]['evidence_refs'] = [pin(self.root, evidence)]
        save(self.folder / 'decisions-gates.yaml', decisions, 'decisions')
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'completed', result)
        self.assertGreaterEqual(calls.count('verification'), 2)
        self.assertEqual(read(self.folder / 'report.yaml')['findings'][0]['owner'], 'product-strategy')

    def test_l4_receives_only_candidates_for_its_source_portion(self):
        extra = self.root / 'independent.txt'
        extra.write_text('Reserve an item.\n', encoding='utf-8')
        self.assignment['scope']['sources'].append({'location': str(extra), 'digest': digest(extra.read_bytes())})
        self.persist_assignment()
        self.policy['require_l4'] = True
        self.persist_policy()
        calls = []
        result = run(self.root, WI, reasoning=self.adapter(calls, separate=True))
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(calls.count('verification'), 2)

    def test_acceptance_reconciles_dependency_after_l4_context_question(self):
        self.assignment['operation'] = 'specification_acceptance'
        self.file_executors()
        calls = []
        adapter = self.adapter(calls, review_gap=True)
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'human_gate', result)
        self.approve(result['gates'][0])
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'human_gate', result)
        self.assertFalse(any('Canonical dependency' in s for s in result['limitations']), result)
        for gate in result['gates']:
            if gate['enforced']:
                self.approve(gate)
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(calls.count('requirements'), 2)
        revisions = {}
        for path in list((self.root / 'workspace/artifacts').glob('*/*.yaml')) + list(self.folder.glob('deltas/approval-*.yaml')):
            header = read(path)['header']
            identity = (header['artifact_id'], header['revision'])
            self.assertEqual(revisions.setdefault(identity, path.read_bytes()), path.read_bytes(), 'A reviewed revision must never be rebound.')

    def test_l4_needs_input_resumes_with_the_same_candidates(self):
        self.assignment['operation'] = 'verified_conversion'
        self.file_executors()
        calls = []
        adapter = self.adapter(calls, review_pause=True)
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'human_gate', result)
        self.approve(result['gates'][0])
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(calls.count('verification'), 2)

    def test_rejected_question_does_not_resume_production(self):
        calls = []
        adapter = self.adapter(calls, pause=True)
        result = run(self.root, WI, reasoning=adapter)
        self.approve(result['gates'][0], outcome='reject')
        count = len(calls)
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'human_gate', result)
        self.assertEqual(len(calls), count)

    def test_acceptance_reviews_exact_bytes_before_publication_and_reuses_result(self):
        self.assignment['operation'] = 'specification_acceptance'
        FileOrchestrationTests.set_assessment(self, likelihood='low', consequence='low', to_class='R0')
        self.policy['r0_audit'] = {'selected': True, 'boundary': 'after_return', 'basis': 'Synthetic post-return audit.'}
        self.persist_policy()
        self.file_executors()
        # Exercise the actual initializer before the full mixed-source route.
        target = self.root / 'initialized-project'
        target.mkdir()
        shutil.copyfile(self.root / 'counter.py', target / 'counter.py')
        assignment = deepcopy(self.assignment)
        del assignment['risk_ref']
        initialized = initialize(target, product=self.config['product'], adoption_mode='greenfield',
            policy=self.policy, authority=read(self.root / 'authority.yaml'),
            risk_register=read(self.root / 'workspace/risks/risk-register.yaml'), assignment=assignment)
        self.assertEqual(initialized['status'], 'initialized')
        self.root = target
        self.folder = target / 'workspace/work-items' / WI
        self.assignment = read(self.folder / 'description.yaml')
        self.config = read(target / 'project.yaml')
        calls = []
        adapter = self.adapter(calls)
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'human_gate', result)
        report = read(self.folder / 'report.yaml')
        self.assertEqual(len(report['approval_candidates']), 2)
        self.assertTrue(all(read(p)['header']['status'] == 'draft' for p in (self.root / 'workspace/artifacts').glob('*/*.yaml')))
        for gate in result['gates']:
            if gate['enforced'] and gate['boundary'] != 'after_return':
                self.approve(gate, reason='Accept exactly the staged candidates and documented scope.')
        accepted = run(self.root, WI, reasoning=adapter)
        self.assertEqual(accepted['action'], 'completed', accepted)
        self.assertTrue(any('Post-return audit' in item for item in accepted['limitations']))
        for output, proposal in zip(accepted['outputs'], report['approval_candidates']):
            self.assertEqual((self.root / output['location']).read_bytes(), (self.root / proposal['location']).read_bytes())
            self.assertEqual(read(self.root / output['location'])['header']['status'], 'approved')
        context = next(o for o in accepted['outputs'] if 'project-context' in o['location'])
        consumer = deepcopy(self.assignment)
        consumer['scope']['artifact_refs'] = [{k: context[k] for k in ('artifact_id', 'revision')}]
        self.assertEqual(require_accepted_dependencies(self.root, consumer, []), set())
        consumer['scope']['artifact_refs'][0]['revision'] = '1'
        self.assertTrue(require_accepted_dependencies(self.root, consumer, []), 'A draft dependency must not satisfy acceptance.')
        count = len(calls)
        self.assertEqual(run(self.root, WI, reasoning=adapter)['action'], 'completed')
        self.assertEqual(len(calls), count)
        decision_path = self.folder / 'decisions-gates.yaml'
        decisions = read(decision_path)
        decisions['decisions'][0]['outcome'] = 'reject'
        save(decision_path, decisions, 'decisions')
        with self.assertRaisesRegex(RecordError, 'Accepted decision changed'):
            run(self.root, WI, reasoning=adapter)


class AuditRegressionTests(unittest.TestCase):
    setUp = FileOrchestrationTests.setUp
    persist_assignment = FileOrchestrationTests.persist_assignment
    persist_policy = FileOrchestrationTests.persist_policy
    pending = FileOrchestrationTests.pending
    reply = FileOrchestrationTests.reply
    knowledge = FileOrchestrationTests.knowledge
    candidate = FileOrchestrationTests.candidate
    requirements = FileOrchestrationTests.requirements
    reasoning_fixture = FileOrchestrationTests.reasoning_fixture
    approve = ProductStrategyTests.approve
    file_executors = ProductStrategyTests.file_executors
    context = ProductStrategyTests.context
    adapter = ProductStrategyTests.adapter

    def mixed_review(self, separate_groups=False):
        self.assignment['packages'].append({'artifact_type': 'scoped_specification', 'template_version': '0.3.0'})
        self.persist_assignment()
        self.policy['require_l4'] = True
        self.persist_policy()
        path, request = self.pending()
        payload = self.knowledge(request)
        if separate_groups:
            payload['groups'].append({**payload['groups'][0], 'subject': 'Separate rule scope'})
        self.reply(path, request, payload)
        for portion in range(2 if separate_groups else 1):
            path, request = self.pending()
            self.assertEqual(request['role'], 'requirements')
            data = request['model_input']
            identities = {kind: next(i for i, h in data['headers'].items() if h['artifact_type'] == kind)
                          for kind in ('use_case', 'scoped_specification')}
            body = deepcopy(read(FRAMEWORK / 'templates/scoped-specification/examples/valid.yaml')['scoped_specification'])
            body['requirements'][0]['id'] = 'new:retention'
            spec = {'artifact_id': identities['scoped_specification'], 'title': 'Retention',
                    'description': 'Synthetic rule.', 'scoped_specification': body,
                    'traceability': [{'from': 'new:retention', 'relation': 'derived_from', **r} for r in data['scope']]}
            candidates = [self.candidate(request, identities['use_case']), spec]
            payload = self.requirements(request)
            payload['candidates'] = [candidates[portion]] if separate_groups else candidates
            self.reply(path, request, payload)
        path, request = self.pending()
        self.assertEqual(request['role'], 'verification')
        refs = [{k: d['header'][k] for k in ('artifact_id', 'revision')} for d in request['model_input']['candidates']]
        self.assertEqual(len(refs), 2)
        observation = {'kind': 'source_gap', 'issue': 'Confirm the retention boundary.',
                       'source_refs': request['model_input']['scope'], 'target_refs': refs,
                       'affected_operations': ['draft_conversion']}
        payload = {'result': 'incomplete', 'observations': [], 'examined': request['model_input']['scope'],
                   'candidate_refs': refs, 'independence': 'independent', 'evidence': 'Synthetic routing regression.'}
        return path, request, payload, observation

    def test_l4_preserves_distinct_targets_and_deduplicates_exact_repeats(self):
        path, request, payload, observation = self.mixed_review()
        first, second = [{**observation, 'target_refs': [ref]} for ref in observation['target_refs']]
        payload['observations'] = [first, second, deepcopy(first)]
        self.reply(path, request, payload)
        findings = read(self.folder / 'report.yaml')['findings']
        self.assertEqual(len(findings), 2)
        self.assertEqual([f['target_refs'] for f in findings], [first['target_refs'], second['target_refs']])

    def test_l4_common_gap_uses_pod_owner_across_artifact_types(self):
        path, request, payload, observation = self.mixed_review()
        payload['observations'] = [observation]
        self.reply(path, request, payload)
        finding, = read(self.folder / 'report.yaml')['findings']
        self.assertEqual(finding['owner'], 'requirements')
        self.assertEqual(finding['target_refs'], observation['target_refs'])
        self.assertIsNotNone(finding['group_id'])
        self.assertEqual(advance(self.root, WI)['action'], 'human_gate')

    def test_l4_common_gap_cannot_silently_choose_one_of_two_groups(self):
        path, request, payload, observation = self.mixed_review(separate_groups=True)
        payload['observations'] = [observation]
        with self.assertRaisesRegex(RecordError, 'producing pod and source group'):
            self.reply(path, request, payload)

    def test_l4_resolved_finding_does_not_hide_reobserved_gap(self):
        path, request, payload, observation = self.mixed_review()
        observation['target_refs'] = observation['target_refs'][:1]
        report = read(self.folder / 'report.yaml')
        previous = read(resolve_pin(self.root, report['handoffs'][-1]['request']))
        report['findings'].append({'id': 'F-0001', **observation, 'owner': 'requirements',
                                  'group_id': previous['model_input']['group_id'],
                                  'resolution': {'status': 'resolved', 'evidence_refs': [pin(self.root, self.root / 'input.txt')]}})
        save(self.folder / 'report.yaml', report, 'report')
        payload['observations'] = [observation]
        self.reply(path, request, payload)
        findings = read(self.folder / 'report.yaml')['findings']
        self.assertEqual([f['resolution']['status'] for f in findings], ['resolved', 'open'])

    def test_l4_duplicate_text_cannot_bypass_target_validation(self):
        path, request, payload, observation = self.mixed_review()
        first = {**observation, 'target_refs': observation['target_refs'][:1]}
        payload['observations'] = [first, {**first, 'target_refs': [{'artifact_id': 'ART-9999', 'revision': '1'}]}]
        with self.assertRaisesRegex(RecordError, 'outside inspected candidates'):
            self.reply(path, request, payload)

    def test_l3_cache_tracks_target_package_rules(self):
        # All mutations are confined to a disposable framework copy.
        from contextlib import ExitStack
        import agent_tools, business_logic, trace_catalog, validate_artifact, validate_records
        copy = self.root / 'framework'
        for name in ('templates', 'schemas', 'methodology'):
            shutil.copytree(FRAMEWORK / name, copy / name)
        (copy / 'tooling').mkdir()
        for source in (FRAMEWORK / 'tooling').glob('*.py'):
            shutil.copyfile(source, copy / 'tooling' / source.name)
        self.project_once = FileOrchestrationTests.project_once.__get__(self)
        self.project_once()
        report = read(self.folder / 'report.yaml')
        output = report['outputs'][0]
        path = self.root / output['location']
        value = read(path)
        target = read(FRAMEWORK / 'templates/glossary/examples/valid.yaml')
        target['header'].update(artifact_id='ART-9000', product=self.config['product'])
        target_path = self.root / 'workspace/artifacts/glossary/art-9000-r1.yaml'
        save(target_path, target)
        value['header']['traceability'].append({'from': value['use_case']['main_flow']['steps'][0]['id'],
            'relation': 'uses', 'artifact_id': 'ART-9000', 'revision': '1', 'element_id': target['glossary']['terms'][0]['id']})
        save(path, value)
        output['digest'] = digest(path.read_bytes())
        report['checks'] = []
        with ExitStack() as stack:
            for module in (agent_tools, trace_catalog, validate_records):
                stack.enter_context(patch.object(module, 'FRAMEWORK', copy))
            for module in (trace_catalog, validate_artifact):
                stack.enter_context(patch.object(module, '__file__', str(copy / 'tooling' / Path(module.__file__).name)))
            stack.enter_context(patch.object(business_logic, 'SCHEMA', copy / 'schemas/business-logic.schema.json'))
            self.assertEqual(run_checks(self.root, self.folder, report)[0], ['pass', 'pass'])
            self.assertIsNotNone(cached_check(self.root, report, 'L3', output))
            meta_path = copy / 'templates/glossary/checks-schema.json'
            meta_path.write_text(meta_path.read_text(encoding='utf-8') + '\n', encoding='utf-8')
            self.assertIsNone(cached_check(self.root, report, 'L3', output))
            run_checks(self.root, self.folder, report)
            checks_path = copy / 'templates/glossary/checks.yaml'
            checks = read(checks_path)
            checks['collections']['statement_ids'].append('$.header.artifact_id')
            save(checks_path, checks)
            self.assertEqual(validate_artifact.validate_artifact(checks_path.parent, target_path)['local_result'], 'error')
            self.assertIsNone(cached_check(self.root, report, 'L3', output))
            self.assertEqual(run_checks(self.root, self.folder, report)[0], ['pass', 'error'])

    def enable_context(self):
        self.assignment['packages'].append({'artifact_type': 'project_context', 'template_version': '0.1.0'})
        self.assignment['executors']['product-strategy'] = {**self.assignment['executors']['requirements'], 'id': 'test-strategy'}
        self.persist_assignment()

    def test_typed_configuration_and_scope_needs_do_not_become_po_questions(self):
        for kind in ('configuration', 'scope_change'):
            with self.subTest(kind=kind):
                fixture = FileOrchestrationTests()
                fixture.setUp()
                try:
                    path, request = fixture.pending()
                    save(path.parent / 'model-output.json', {'status': 'needs_input', 'message': 'Missing explicit rule.',
                                                            'payload': {'kind': kind, 'refs': []}})
                    advance(fixture.root, WI)
                    result = advance(fixture.root, WI)
                    self.assertEqual((result['action'], result['category']), ('blocked', kind))
                    self.assertFalse(read(fixture.folder / 'report.yaml')['gate_requirements'])
                finally:
                    fixture.doCleanups()

    def test_context_retrieval_uses_exact_neighbor_without_gate_or_correction_budget(self):
        self.assignment['limits'].update(fragment_lines=1, correction_attempts=0)
        self.persist_assignment()
        path, request = self.pending()
        neighbor = next(r for r in request['model_input']['records']['available_context'] if r['artifact_id'].startswith('SRC-'))
        save(path.parent / 'model-output.json', {'status': 'needs_input', 'message': 'Need the following condition.',
                                               'payload': {'kind': 'context', 'refs': [neighbor]}})
        advance(self.root, WI)
        path, request = self.pending()
        self.assertEqual(request['role'], 'knowledge')
        self.assertEqual(len(request['model_input']['sources']), 2)
        self.assertEqual(len(request['model_input']['scope']), 1)
        self.reply(path, request, self.knowledge(request))
        report = read(self.folder / 'report.yaml')
        self.assertEqual(report['findings'][0]['resolution']['status'], 'resolved')
        self.assertFalse(report['gate_requirements'])

    def test_context_request_cannot_read_arbitrary_refs(self):
        path, _ = self.pending()
        save(path.parent / 'model-output.json', {'status': 'needs_input', 'message': 'Read unassigned input.',
             'payload': {'kind': 'context', 'refs': [{'artifact_id': 'SRC-9999', 'revision': '1'}]}})
        with self.assertRaisesRegex(RecordError, 'available_context'):
            advance(self.root, WI)

    def test_separate_business_file_context_is_explicitly_selected_and_retrieved(self):
        self.enable_context()
        source = self.root / 'requirements.txt'
        source.write_bytes(b'Reserve an item. Reject unavailable items.')
        self.assignment['scope']['sources'].append({'location': str(source), 'digest': digest(source.read_bytes())})
        self.persist_assignment()
        inner = self.adapter([], separate=True)
        observed = []
        class Fixture:
            def respond(inner_self, data, executor, exchange):
                role = data['output_contract']['payload']['$ref'].split('payload_')[1]
                if role == 'requirements':
                    contexts = data['records']['context_candidates']
                    observed.append(deepcopy(data))
                    if not any(d.get('header', {}).get('artifact_type') == 'project_context' for d in data['dependencies']):
                        return {'status': 'needs_input', 'message': 'Read the offered context before selecting applicability.',
                                'payload': {'kind': 'context', 'refs': contexts}}
                return inner.respond(data, executor, exchange)
        result = run(self.root, WI, reasoning=Fixture())
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(len(observed), 2)
        self.assertTrue(observed[0]['records']['context_candidates'])
        self.assertTrue(observed[1]['dependencies'])
        self.assertFalse(read(self.folder / 'report.yaml')['gate_requirements'])

    def test_existing_owner_is_updated_only_with_explicit_edit_authority(self):
        document = read(FRAMEWORK / 'templates/use-case/examples/valid-reservation.yaml')
        document['header'].update(product=self.config['product'], traceability=[])
        path = self.root / 'workspace/artifacts/use-case/existing.yaml'
        save(path, document)
        original = path.read_bytes()
        ref = {k: document['header'][k] for k in ('artifact_id', 'revision')}
        self.assignment['scope']['editable_artifact_refs'] = [ref]
        self.persist_assignment()
        result = run(self.root, WI, reasoning=self.reasoning_fixture([]))
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(result['outputs'][0]['artifact_id'], ref['artifact_id'])
        self.assertEqual(result['outputs'][0]['revision'], str(int(ref['revision']) + 1))
        self.assertEqual(path.read_bytes(), original)
        self.assignment['scope']['artifact_refs'] = [ref]
        self.persist_assignment()
        with self.assertRaisesRegex(RecordError, 'both an editable'):
            collect_configuration(self.root, WI)

    def test_review_gate_satisfies_exact_check_without_rewriting_tool_evidence(self):
        self.assignment['operation'] = 'specification_acceptance'
        self.file_executors()
        original = self.reasoning_fixture([])
        class Fixture:
            def respond(inner, data, executor, exchange):
                result = original.respond(data, executor, exchange)
                if data['output_contract']['payload']['$ref'].endswith('payload_requirements'):
                    result['payload']['candidates'][0]['use_case']['alternative_flows'] = []
                return result
        result = run(self.root, WI, reasoning=Fixture())
        self.assertEqual(result['action'], 'human_gate', result)
        reviews = [g for g in result['gates'] if g['id'].startswith('review:')]
        self.assertEqual(len(reviews), 1)
        self.assertIn('UC-ALTERNATIVES-REVIEW', reviews[0]['id'])
        for gate in result['gates']:
            if gate['enforced']:
                self.approve(gate, reason='No alternative is applicable in the reviewed scope.')
        result = run(self.root, WI, reasoning=Fixture())
        self.assertEqual(result['action'], 'completed', result)
        report = read(self.folder / 'report.yaml')
        self.assertTrue(report['review_resolutions'])
        self.assertTrue(any(c['result'] == 'review' for c in report['checks']))
        # Unrelated risk-register append must preserve this acceptance and dependency evidence.
        risk_path = self.root / 'workspace/risks/risk-register.yaml'
        register = read(risk_path)
        other = deepcopy(register['decisions'][0]); other.update(id='DEC-OTHER', work_item='WI-002-other')
        register['decisions'].append(other); save(risk_path, register, 'risk_register')
        self.assertEqual(run(self.root, WI)['action'], 'completed')
        register['decisions'][0]['rationale'] = 'Changed applicable assessment'
        save(risk_path, register, 'risk_register')
        with self.assertRaisesRegex(RecordError, 'Applicable risk assessment changed'):
            run(self.root, WI)

    def test_over_budget_portion_is_reduced_and_remeasured(self):
        source = self.root / 'input.txt'
        source.write_text(('A' * 25000 + '\n') * 2, encoding='utf-8')
        self.assignment['scope']['sources'][0]['digest'] = digest(source.read_bytes())
        self.assignment['limits'].update(fragment_lines=1, fragments_per_call=2)
        self.assignment['executors']['knowledge']['input_token_limit'] = 55000
        self.persist_assignment()
        path, request = self.pending()
        self.assertEqual(len(request['model_input']['scope']), 1)
        self.assertLessEqual(request['budget']['count'], 55000)
        self.assertEqual(request['budget']['count'], len(render(request['model_input']).encode('utf-8')))
        self.assertNotIn('executors', request['model_input']['records']['assignment'])
        self.assertFalse(any(i['ref']['location'] == 'methodology/verification.md' for i in request['model_input']['instructions']))

    def test_scoped_specification_uses_existing_requirements_checks_and_projection(self):
        from validate_artifact import validate_artifact
        from checks_preflight import preflight
        package = FRAMEWORK / 'templates/scoped-specification'
        preflight(package)
        for name, result in [('valid', 'pass'), ('invalid', 'error'), ('valid-draft', 'incomplete')]:
            self.assertEqual(validate_artifact(package, package / 'examples' / (name + '.yaml'))['local_result'], result)
        self.assignment['packages'] = [{'artifact_type': 'scoped_specification', 'template_version': '0.3.0'}]
        self.persist_assignment()
        fixture = self
        class Fixture:
            def respond(inner, data, executor, exchange):
                if data['output_contract']['payload']['$ref'].endswith('payload_knowledge'):
                    payload = fixture.knowledge({'model_input': data})
                else:
                    body = deepcopy(read(package / 'examples/valid.yaml')['scoped_specification'])
                    body['requirements'][0]['id'] = 'new:retention'
                    payload = {'processed': data['scope'], 'candidates': [{
                        'artifact_id': next(iter(data['headers'])), 'title': 'Retention', 'description': 'Synthetic rule.',
                        'traceability': [{'from': 'new:retention', 'relation': 'derived_from', **r} for r in data['scope']],
                        'scoped_specification': body}], 'findings': [], 'handling': [], 'ownership': 'Fixture rule owner.', 'context_selection': []}
                return {'status': 'completed', 'message': 'Synthetic package route.', 'payload': payload}
        result = run(self.root, WI, reasoning=Fixture())
        self.assertEqual(result['action'], 'completed', result)
        self.assertIn('scoped-specification', result['outputs'][0]['location'])
        specification = read(self.root / result['outputs'][0]['location'])
        use_case = read(FRAMEWORK / 'templates/use-case/examples/valid-reservation.yaml')
        use_case['header']['product'] = self.config['product']
        use_case['header']['traceability'] = [{'from': use_case['use_case']['main_flow']['steps'][0]['id'],
            'relation': 'constrained_by', 'artifact_id': specification['header']['artifact_id'],
            'revision': specification['header']['revision'], 'element_id': specification['scoped_specification']['requirements'][0]['id']}]
        linked = self.root / 'workspace/artifacts/use-case/linked.yaml'; save(linked, use_case)
        self.assertEqual(validate_links(self.root, linked)['result'], 'pass')
        use_case['header']['traceability'][0]['relation'] = 'uses'; save(linked, use_case)
        self.assertEqual(validate_links(self.root, linked)['result'], 'error')
        self.assertTrue((self.root / result['outputs'][0]['location'].replace('workspace/artifacts/', 'projection/specifications/')).exists())

    def test_folder_inventory_and_cli_assignment_do_not_invoke_models(self):
        from orchestrate import add_assignment
        from source_intake import discover
        folder = self.root / 'incoming'; folder.mkdir()
        (folder / 'source.md').write_text('Business evidence.', encoding='utf-8')
        (folder / 'unreadable.pdf').write_bytes(b'%PDF-fixture')
        inventory = discover(folder)
        self.assertEqual([x['status'] for x in inventory['files']], ['supported_utf8', 'unsupported'])
        register_path = self.root / 'workspace/risks/risk-register.yaml'
        register = read(register_path); record = deepcopy(register['decisions'][0]); record.update(id='DEC-2',work_item='WI-002-next')
        register['decisions'].append(record); save(register_path, register, 'risk_register')
        assignment = deepcopy(self.assignment); assignment.update(work_item='WI-002-next',risk_decision='DEC-2')
        assignment.pop('risk_ref'); assignment['scope']['sources'] = []
        assignment['baseline'] = {'repository': str(FRAMEWORK)}
        supplied = self.root / 'next.yaml'; save(supplied, assignment)
        result = add_assignment(self.root, 'WI-002-next', supplied, folder, ['unreadable.pdf'])
        self.assertEqual(result['action'], 'assignment_created')
        self.assertFalse((self.root / 'workspace/pods').exists())
        self.assertEqual(len(read(self.root / 'workspace/work-items/WI-002-next/description.yaml')['scope']['sources']), 1)

    def test_content_commit_requires_reviewed_blob_not_just_any_commit(self):
        from orchestrate import register_content_commit
        self.assignment['operation'] = 'specification_acceptance'; self.file_executors()
        result = run(self.root, WI, reasoning=self.reasoning_fixture([]))
        self.assertEqual(result['action'], 'human_gate')
        with self.assertRaises((RecordError, ValueError)):
            register_content_commit(self.root, WI, FRAMEWORK, self.assignment['baseline']['commit'])
        commit_fixture(self)
        self.assertTrue(read(self.folder / 'report.yaml')['content_commit']['files'])
        output = read(self.folder / 'report.yaml')['approval_candidates'][0]
        changed = read(self.root / output['location']); changed['header']['title'] += ' modified'
        save(self.root / output['location'], changed)
        with self.assertRaises(RecordError):
            run(self.root, WI)

    def test_unknown_claim_basis_requires_an_exact_question(self):
        from validate_artifact import validate_artifact
        document = read(FRAMEWORK / 'templates/use-case/examples/valid-reservation.yaml')
        document['use_case']['basis'] = None
        path = self.root / 'candidate.yaml'; save(path, document)
        self.assertEqual(validate_artifact(FRAMEWORK / 'templates/use-case', path)['local_result'], 'error')
        document['use_case']['open_issues'] = [{'id': 'Q-BASIS', 'element_id': document['header']['artifact_id'],
                                              'field': 'basis', 'question': 'Is this observation or an agreed requirement?'}]
        save(path, document)
        self.assertEqual(validate_artifact(FRAMEWORK / 'templates/use-case', path)['local_result'], 'incomplete')


    def test_exact_context_dependency_does_not_float_to_a_newer_revision(self):
        self.enable_context()
        original = read(FRAMEWORK / 'templates/project-context/examples/valid.yaml')
        original['header'].update(product=self.config['product'], traceability=[])
        folder = self.root / 'workspace/artifacts/project-context'
        save(folder / 'r1.yaml', original)
        newer = deepcopy(original); newer['header']['revision'] = '2'; save(folder / 'r2.yaml', newer)
        reference = {k: original['header'][k] for k in ('artifact_id', 'revision')}
        self.assignment['scope']['artifact_refs'] = [reference]; self.persist_assignment()
        path, request = self.pending(); self.reply(path, request, self.knowledge(request))
        _, request = self.pending()
        self.assertEqual(request['model_input']['records']['context_candidates'], [reference])
        self.assertEqual([d['header']['revision'] for d in request['model_input']['dependencies'] if 'header' in d], ['1'])

    def test_later_context_is_not_ignored_by_an_already_processed_group(self):
        self.enable_context()
        self.assignment['limits']['correction_attempts'] = 3
        source = self.root / 'separate.txt'; source.write_bytes(b'Reservation behavior.')
        self.assignment['scope']['sources'].append({'location': str(source), 'digest': digest(source.read_bytes())})
        self.persist_assignment()
        calls = []
        adapter = self.adapter(calls, separate=True, pause=True)
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'human_gate')
        self.assertIn('requirements', calls)
        self.approve(result['gates'][0], reason='The context is independent in this synthetic fixture.')
        result = run(self.root, WI, reasoning=adapter)
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(calls.count('requirements'), 2)
        requests = [read(self.root / h['request']['location']) for h in read(self.folder / 'report.yaml')['handoffs']]
        revised = [r for r in requests if r['role'] == 'requirements'][-1]
        self.assertIn('context_applicability', revised['model_input']['correction'])
        self.assertTrue(revised['model_input']['records']['context_candidates'])

    def test_architecture_readiness_requires_named_criteria_and_evidence(self):
        from orchestrate import architecture_readiness
        self.enable_context()
        self.assignment['operation'] = 'specification_acceptance'
        self.assignment['acceptance_criteria']['architecture'] = {'slice': 'Reservation slice', 'requirements': [
            {'id': 'C-CONTEXT', 'subject': 'context', 'description': 'Defined users and product boundary.', 'artifact_type': 'project_context'},
            {'id': 'C-BEHAVIOR', 'subject': 'behavior', 'description': 'Observable reservation behavior and alternatives.', 'artifact_type': 'use_case'},
            {'id': 'C-CONSTRAINTS', 'subject': 'constraints', 'description': 'Recorded applicable business constraints.', 'artifact_type': 'project_context'}]}
        self.file_executors()
        inner = self.adapter([])
        class Fixture:
            def respond(inner_self, data, executor, exchange):
                result = inner.respond(data, executor, exchange)
                if data['output_contract']['payload']['$ref'].endswith('payload_verification'):
                    entries = []
                    for criterion in data['records']['assignment']['acceptance_criteria']['architecture']['requirements']:
                        document = next(d for d in data['candidates'] if d['header']['artifact_type'] == criterion['artifact_type'])
                        reference = {k: document['header'][k] for k in ('artifact_id', 'revision')}
                        if criterion['subject'] == 'constraints':
                            reference['element_id'] = document['project_context']['key_constraints'][0]['id']
                        entries.append({'criterion': criterion['id'], 'result': 'pass', 'refs': [reference], 'evidence': 'Synthetic criterion evidence; no claim of model quality.'})
                    result['payload']['readiness'] = entries
                return result
        result = run(self.root, WI, reasoning=Fixture())
        self.assertEqual(result['action'], 'human_gate', result)
        self.assertNotEqual(read(self.folder / 'report.yaml').get('readiness', {}).get('status'), 'ready')
        for gate in result['gates']:
            if gate['enforced']: self.approve(gate, reason='Accept the reviewed synthetic slice.')
        result = run(self.root, WI, reasoning=Fixture())
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(result['readiness']['status'], 'ready')
        from orchestrate import history
        report = read(self.folder / 'report.yaml'); previous = history(self.root, report)
        reviewed_outputs = report['approval_candidates']
        no_evidence = deepcopy(previous)
        for _, response in no_evidence:
            response['payload'].pop('readiness', None)
        self.assertEqual(architecture_readiness(self.root, self.assignment, report, no_evidence, reviewed_outputs)['status'], 'blocked')
        # Approval of a document cannot silently promote a proposed behavior to agreed intent.
        from orchestrate import authorized_claim
        document = next(read(self.root / o['location']) for o in reviewed_outputs
                        if read(self.root / o['location'])['header']['artifact_type'] == 'use_case')
        document['use_case']['basis'] = 'hypothesis'
        self.assertFalse(authorized_claim(document, None))

    def test_operator_decision_registration_enforces_authority_and_revocation(self):
        from orchestrate import register_decision
        self.assignment['operation'] = 'specification_acceptance'; self.file_executors()
        result = run(self.root, WI, reasoning=self.reasoning_fixture([]))
        gate = next(g for g in result['gates'] if g['enforced'])
        decision = {'id': 'DEC-CLI', 'gate': gate['id'], 'operation': self.assignment['operation'],
            'boundary': gate['boundary'], 'basis_digest': gate['basis_digest'], 'reviewer': 'wrong-human', 'role': 'PO',
            'decided_at': datetime.now(timezone.utc).isoformat(), 'outcome': 'approve', 'reason': 'Review exact fixture.',
            'conditions': [], 'evidence_refs': []}
        with self.assertRaisesRegex(RecordError, 'human authority'):
            register_decision(self.root, WI, decision)
        decision['reviewer'] = self.policy['reviewers']['PO']
        self.assertEqual(register_decision(self.root, WI, decision)['action'], 'decision_recorded')
        self.assertEqual(register_decision(self.root, WI, decision)['action'], 'decision_unchanged')
        self.assertEqual(run(self.root, WI, reasoning=self.reasoning_fixture([]))['action'], 'await_content_commit')
        commit_fixture(self)
        self.assertEqual(run(self.root, WI)['action'], 'completed')
        revoked = {**decision, 'id': 'DEC-REVOKE', 'outcome': 'reject', 'reason': 'Withdraw synthetic approval.',
                   'decided_at': datetime.now(timezone.utc).isoformat()}
        register_decision(self.root, WI, revoked)
        with self.assertRaisesRegex(RecordError, 'revoked or conditioned'):
            run(self.root, WI)

    def test_model_executor_requires_an_explicit_reproducibility_profile(self):
        executor = deepcopy(self.assignment['executors']['knowledge']); executor['kind'] = 'model'
        with self.assertRaisesRegex(RecordError, 'model_profile'):
            validate('executor', executor)
        executor['model_profile'] = {'model_id': 'synthetic-only', 'model_revision': 'fixture-r1',
                                     'decoding': {'temperature': 0}, 'counter_compatibility': 'Synthetic byte counter; not valid for a real model.'}
        validate('executor', executor)


    def test_upstream_revocation_blocks_an_already_accepted_consumer(self):
        from orchestrate import register_decision
        self.assignment['operation'] = 'specification_acceptance'; self.file_executors()
        def finish(work_item):
            adapter = self.reasoning_fixture([])
            result = run(self.root, work_item, reasoning=adapter)
            self.assertEqual(result['action'], 'human_gate', result)
            for gate in result['gates']:
                if gate['enforced']: self.approve(gate, reason='Accept exactly this synthetic dependency fixture.')
            result = run(self.root, work_item, reasoning=adapter)
            self.assertEqual(result['action'], 'completed', result)
            return result
        first = finish(WI); first_folder = self.folder
        dependency = {k: first['outputs'][0][k] for k in ('artifact_id', 'revision')}
        consumer = 'WI-002-consumer'
        risk_path = self.root / 'workspace/risks/risk-register.yaml'; register = read(risk_path)
        decision = {**register['decisions'][0], 'id': 'DEC-CONSUMER', 'work_item': consumer}
        register['decisions'].append(decision); save(risk_path, register, 'risk_register')
        self.assignment.update(work_item=consumer, risk_decision=decision['id'], risk_ref=pin(self.root, risk_path))
        self.assignment['scope']['artifact_refs'] = [dependency]
        self.folder = self.root / 'workspace/work-items' / consumer
        self.persist_assignment(); finish(consumer)
        original = read(first_folder / 'decisions-gates.yaml')['decisions'][0]
        register_decision(self.root, WI, {**original, 'id': 'DEC-WITHDRAW', 'outcome': 'reject',
            'reason': 'Withdraw upstream approval.', 'decided_at': datetime.now(timezone.utc).isoformat()})
        with self.assertRaisesRegex(RecordError, 'revoked or conditioned'):
            run(self.root, consumer)



class ExistingCoverageTests(unittest.TestCase):
    setUp = FileOrchestrationTests.setUp
    persist_assignment = FileOrchestrationTests.persist_assignment
    persist_policy = FileOrchestrationTests.persist_policy
    pending = FileOrchestrationTests.pending
    reply = FileOrchestrationTests.reply
    knowledge = FileOrchestrationTests.knowledge
    candidate = FileOrchestrationTests.candidate
    requirements = FileOrchestrationTests.requirements

    def existing(self, identity='UC-EXISTING-001', attach=True):
        doc = read(FRAMEWORK / 'templates/use-case/examples/valid-reservation.yaml')
        doc['header'].update(artifact_id=identity, product=self.config['product'], traceability=[])
        path = self.root / 'workspace/artifacts/use-case' / (identity.lower() + '.yaml')
        save(path, doc)
        ref = {k: doc['header'][k] for k in ('artifact_id', 'revision')}
        target = {**ref, 'element_id': doc['use_case']['main_flow']['steps'][0]['id']}
        if attach:
            self.assignment['scope'].setdefault('artifact_refs', []).append(ref)
        self.persist_assignment()
        return path, target

    def coverage_payload(self, data, targets):
        return {'processed': data['scope'], 'candidates': [], 'findings': [],
                'handling': [{'source_ref': r, 'covered_by': targets} for r in data['scope']],
                'ownership': 'Synthetic existing-owner comparison.', 'context_selection': []}

    def verifier_payload(self, data, result='pass', observations=None):
        return {'examined': data['scope'], 'candidate_refs': [
                    {k: d['header'][k] for k in ('artifact_id', 'revision')} for d in data['candidates']],
                'result': result, 'independence': 'independent', 'observations': observations or [],
                'evidence': 'Synthetic control-flow response; not a model-quality claim.'}

    def fixture(self, targets, calls):
        owner = self
        class Fixture:
            def respond(inner, data, executor, exchange):
                role = data['output_contract']['payload']['$ref'].split('_')[-1]
                calls.append(role)
                if role == 'knowledge':
                    payload = owner.knowledge({'model_input': data})
                elif role == 'requirements':
                    payload = owner.coverage_payload(data, targets)
                else:
                    owner.assertTrue(data['records']['coverage_claims'])
                    payload = owner.verifier_payload(data)
                return {'status': 'completed', 'message': 'Synthetic coverage fixture.', 'payload': payload}
        return Fixture()

    def producer_request(self):
        path, req = self.pending(); self.reply(path, req, self.knowledge(req))
        path, req = self.pending()
        self.assertEqual(req['role'], 'requirements')
        return path, req

    def test_many_to_many_reuse_creates_no_revision_and_resume_reuses_checks(self):
        first, a = self.existing(); second, b = self.existing('UC-EXISTING-002')
        original = {p: p.read_bytes() for p in (first, second)}
        another = self.root / 'second.txt'; another.write_text('The same existing behavior.', encoding='utf-8')
        self.assignment['scope']['sources'].append({'location': str(another), 'digest': digest(another.read_bytes())})
        self.persist_assignment()
        calls = []; fixture = self.fixture([a, b], calls)
        result = run(self.root, WI, reasoning=fixture)
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(result['outputs'], [])
        self.assertEqual(len(list((self.root / 'workspace/artifacts/use-case').glob('*.yaml'))), 2)
        for path, data in original.items(): self.assertEqual(path.read_bytes(), data)
        traces = read(self.root / 'projection/trace-catalog.yaml')
        self.assertEqual(len(traces['coverage']), 2)
        self.assertTrue(all(c['covered_by'] == [a, b] for c in traces['coverage']))
        self.assertTrue(all(not a['links'] for a in traces['artifacts']))
        self.assertTrue(any(c['check'] == 'L4' for c in read(self.folder / 'report.yaml')['checks']))
        before = list(calls)
        self.assertEqual(run(self.root, WI, reasoning=fixture)['action'], 'completed')
        self.assertEqual(calls, before)

    def test_coverage_rejects_unread_or_wrong_version_or_missing_element(self):
        _, target = self.existing(); _, unread = self.existing('UC-EXISTING-002', attach=False)
        path, req = self.producer_request()
        for invalid in (unread, {**target, 'revision': '999'}, {**target, 'element_id': 'MISSING'}):
            with self.subTest(target=invalid), self.assertRaisesRegex(RecordError, 'inspected exact target'):
                self.reply(path, req, self.coverage_payload(req['model_input'], [invalid]))
        self.assertFalse(any(h.get('covered_by') for h in read(self.root / MAP)['work_items'][0]['handling']))

    def test_coverage_needs_l4_and_does_not_accept_incomplete_as_draft(self):
        self.existing(); target = self.existing('UC-EXISTING-002')[1]
        self.policy['draft_limitations'] = ['incomplete']; self.persist_policy()
        self.assignment['acceptance_criteria']['allow_limitations'] = ['incomplete']; self.persist_assignment()
        path, req = self.producer_request()
        self.reply(path, req, self.coverage_payload(req['model_input'], [target]))
        path, req = self.pending(); self.assertEqual(req['role'], 'verification')
        self.reply(path, req, self.verifier_payload(req['model_input'], 'incomplete'))
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'blocked', result)
        self.assertIn('incomplete', result['limitations'])

    def test_coverage_target_tampering_is_not_silently_reinterpreted(self):
        target_path, target = self.existing()
        path, req = self.producer_request()
        self.reply(path, req, self.coverage_payload(req['model_input'], [target]))
        doc = read(target_path); doc['header']['description'] += ' tampered'; save(target_path, doc)
        with self.assertRaises(RecordError): advance(self.root, WI)

    def test_changed_coverage_is_rechecked_and_old_claim_is_not_counted(self):
        first, a = self.existing(); second, b = self.existing('UC-EXISTING-002')
        original = {p: p.read_bytes() for p in (first, second)}
        path, req = self.producer_request()
        self.reply(path, req, self.coverage_payload(req['model_input'], [a]))
        path, req = self.pending()
        observation = {'kind': 'defect', 'issue': 'Synthetic wrong coverage target.', 'source_refs': req['model_input']['scope'],
                       'target_refs': [a], 'affected_operations': ['draft_conversion']}
        self.reply(path, req, self.verifier_payload(req['model_input'], 'error', [observation]))
        path, req = self.pending(); self.assertEqual(req['role'], 'requirements')
        self.reply(path, req, self.coverage_payload(req['model_input'], [b]))
        path, req = self.pending(); self.assertEqual(req['role'], 'verification')
        self.assertEqual(req['model_input']['records']['coverage_claims'][0]['covered_by'], [b])
        payload = self.verifier_payload(req['model_input'])
        payload['resolved_findings'] = [f['id'] for f in read(self.folder / 'report.yaml')['findings'] if f['kind'] == 'defect']
        self.reply(path, req, payload)
        result = advance(self.root, WI); self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(read(self.root / MAP)['work_items'][0]['handling'][0]['covered_by'], [b])
        for path, data in original.items(): self.assertEqual(path.read_bytes(), data)



    def test_existing_owner_can_be_retrieved_before_coverage(self):
        _, target = self.existing(attach=False)
        path, req = self.producer_request()
        ref = {k: target[k] for k in ('artifact_id', 'revision')}
        save(path.parent / 'model-output.json', {'status': 'needs_input', 'message': 'Inspect the existing owner.',
             'payload': {'kind': 'context', 'refs': [ref]}}, 'reasoning_result')
        self.assertEqual(advance(self.root, WI)['action'], 'response_applied')
        path, req = self.pending()
        self.assertTrue(any(d.get('header', {}).get('artifact_id') == target['artifact_id'] for d in req['model_input']['dependencies']))
        self.reply(path, req, self.coverage_payload(req['model_input'], [target]))
        path, req = self.pending(); self.reply(path, req, self.verifier_payload(req['model_input']))
        self.assertEqual(advance(self.root, WI)['action'], 'completed')

    def test_missing_verifier_blocks_even_with_zero_new_candidates(self):
        _, target = self.existing()
        self.assignment['executors']['verification'] = None; self.persist_assignment()
        result = run(self.root, WI, reasoning=self.fixture([target], []))
        self.assertEqual(result['action'], 'blocked')
        self.assertIn('L4 executor', result['reason'])
        report = read(self.folder / 'report.yaml')
        self.assertFalse(any(c['check'] == 'L4' for c in report['checks']))
        rebuild_projection(self.root)
        edge = read(self.root / 'projection/trace-catalog.yaml')['coverage'][0]
        self.assertEqual(edge['report'], pin(self.root, self.folder / 'report.yaml'))

    def test_l4_rejects_proposer_self_review_of_an_older_document(self):
        _, target = self.existing()
        self.assignment['executors']['verification']['id'] = self.assignment['executors']['requirements']['id']
        self.persist_assignment()
        with self.assertRaisesRegex(RecordError, 'self-review'):
            run(self.root, WI, reasoning=self.fixture([target], []))

    def test_readonly_source_gap_returns_to_its_proposer_and_human_gate(self):
        _, target = self.existing()
        path, req = self.producer_request(); self.reply(path, req, self.coverage_payload(req['model_input'], [target]))
        path, req = self.pending()
        observation = {'kind': 'source_gap', 'issue': 'Confirm the source condition.', 'source_refs': req['model_input']['scope'],
                       'target_refs': [target], 'affected_operations': ['draft_conversion']}
        self.reply(path, req, self.verifier_payload(req['model_input'], 'incomplete', [observation]))
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'human_gate', result)
        finding = read(self.folder / 'report.yaml')['findings'][0]
        self.assertEqual(finding['owner'], 'requirements')
        self.assertIsNotNone(finding['group_id'])

    def test_mixed_new_candidate_and_existing_coverage_share_the_verifier(self):
        target_path, target = self.existing(); original = target_path.read_bytes()
        path, req = self.producer_request()
        payload = self.requirements(req)
        payload['handling'] = self.coverage_payload(req['model_input'], [target])['handling']
        self.reply(path, req, payload)
        path, req = self.pending()
        self.assertEqual(len(req['model_input']['candidates']), 2)
        self.reply(path, req, self.verifier_payload(req['model_input']))
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(len(result['outputs']), 1)
        self.assertEqual(target_path.read_bytes(), original)

    def test_coverage_cannot_approve_an_unaccepted_target(self):
        _, target = self.existing()
        self.assignment['operation'] = 'specification_acceptance'
        ProductStrategyTests.file_executors(self)
        result = run(self.root, WI, reasoning=self.fixture([target], []))
        self.assertNotEqual(result['action'], 'completed')
        report = read(self.folder / 'report.yaml')
        self.assertTrue(any('no current acceptance evidence' in reason for reason in report['unfinished']))
        self.assertNotIn('accepted', report)

    def test_accepted_target_reuse_keeps_its_revision_and_requires_the_new_gate(self):
        from orchestrate import register_decision
        self.assignment['operation'] = 'specification_acceptance'
        ProductStrategyTests.file_executors(self)
        fixture = FileOrchestrationTests.reasoning_fixture(self, [])
        result = run(self.root, WI, reasoning=fixture)
        self.assertEqual(result['action'], 'human_gate', result)
        for gate in result['gates']:
            if gate['enforced']: ProductStrategyTests.approve(self, gate)
        result = run(self.root, WI, reasoning=fixture)
        self.assertEqual(result['action'], 'completed', result)
        document = read(self.root / result['outputs'][0]['location'])
        target = {k: document['header'][k] for k in ('artifact_id', 'revision')}
        target['element_id'] = document['use_case']['main_flow']['steps'][0]['id']
        original = {p: p.read_bytes() for p in (self.root / 'workspace/artifacts').rglob('*.yaml')}
        other = 'WI-002-reuse'; self.folder = self.root / 'workspace/work-items' / other
        self.assignment['work_item'] = other; self.assignment['scope']['artifact_refs'] = [target]
        risk_path = self.root / 'workspace/risks/risk-register.yaml'; risk = read(risk_path)
        risk['decisions'].append({**risk['decisions'][0], 'id': 'DEC-SECOND', 'work_item': other})
        save(risk_path, risk)
        self.assignment.update(risk_ref=pin(self.root, risk_path), risk_decision='DEC-SECOND')
        self.persist_assignment()
        fixture = self.fixture([target], [])
        result = run(self.root, other, reasoning=fixture)
        self.assertEqual(result['action'], 'human_gate', result)
        self.assertEqual(result['reused_refs'], [])
        for gate in result['gates']:
            if not gate['enforced']: continue
            for role in gate['roles']:
                register_decision(self.root, other, {'id': 'DEC-' + role, 'gate': gate['id'],
                    'operation': self.assignment['operation'], 'boundary': gate['boundary'],
                    'basis_digest': gate['basis_digest'], 'reviewer': self.policy['reviewers'][role], 'role': role,
                    'decided_at': datetime.now(timezone.utc).isoformat(), 'outcome': 'approve',
                    'reason': 'Synthetic reuse decision.', 'conditions': [], 'evidence_refs': []})
        result = run(self.root, other, reasoning=fixture)
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(result['outputs'], [])
        self.assertEqual(result['reused_refs'], [target])
        self.assertEqual(original, {p: p.read_bytes() for p in (self.root / 'workspace/artifacts').rglob('*.yaml')})

    def test_partial_coverage_cannot_claim_a_passing_review(self):
        _, target = self.existing()
        path, req = self.producer_request()
        payload = self.coverage_payload(req['model_input'], [target])
        payload['handling'][0]['deferral'] = {'reason': 'Only part is represented.', 'revisit': 'Supply the missing condition.'}
        self.reply(path, req, payload)
        path, req = self.pending()
        with self.assertRaisesRegex(RecordError, 'partial existing coverage'):
            self.reply(path, req, self.verifier_payload(req['model_input']))

    def test_new_source_revision_requires_its_own_comparison(self):
        _, target = self.existing()
        calls = []; fixture = self.fixture([target], calls)
        self.assertEqual(run(self.root, WI, reasoning=fixture)['action'], 'completed')
        first = deepcopy(read(self.root / MAP)['work_items'][0]['handling'][0]['source_ref'])
        other = 'WI-002-new-source'
        self.folder = self.root / 'workspace/work-items' / other
        self.assignment['work_item'] = other
        source = self.root / 'input.txt'; source.write_text('Reserve an item with a changed condition.', encoding='utf-8')
        self.assignment['scope']['sources'][0]['digest'] = digest(source.read_bytes())
        risk_path = self.root / 'workspace/risks/risk-register.yaml'; risk = read(risk_path)
        risk['decisions'].append({**risk['decisions'][0], 'id': 'DEC-SECOND', 'work_item': other})
        self.assignment['risk_decision'] = 'DEC-SECOND'
        save(risk_path, risk); self.assignment['risk_ref'] = pin(self.root, risk_path); self.persist_assignment()
        calls.clear()
        self.assertEqual(run(self.root, other, reasoning=fixture)['action'], 'completed')
        self.assertIn('verification', calls)
        work = next(w for w in read(self.root / MAP)['work_items'] if w['work_item'] == other)
        second = work['handling'][0]['source_ref']
        self.assertEqual(first['artifact_id'], second['artifact_id'])
        self.assertNotEqual(first['revision'], second['revision'])
        self.assertNotEqual(first['element_id'], second['element_id'])

    def test_unrelated_coverage_change_cannot_close_a_defect(self):
        _, a = self.existing(); _, b = self.existing('UC-EXISTING-002')
        self.assignment['limits'].update(fragment_lines=1, fragments_per_call=2)
        self.persist_assignment()
        path, req = self.producer_request()
        self.reply(path, req, self.coverage_payload(req['model_input'], [a]))
        path, req = self.pending()
        observation = {'kind': 'defect', 'issue': 'First fragment is not covered.',
                       'source_refs': [req['model_input']['scope'][0]], 'target_refs': [a],
                       'affected_operations': ['draft_conversion']}
        self.reply(path, req, self.verifier_payload(req['model_input'], 'error', [observation]))
        path, req = self.pending()
        payload = self.coverage_payload(req['model_input'], [a])
        payload['handling'][1]['covered_by'] = [b]
        self.reply(path, req, payload)
        path, req = self.pending()
        payload = self.verifier_payload(req['model_input'])
        payload['resolved_findings'] = [f['id'] for f in read(self.folder / 'report.yaml')['findings'] if f['kind'] == 'defect']
        with self.assertRaisesRegex(RecordError, 'changed candidates or coverage'):
            self.reply(path, req, payload)

    def test_false_coverage_replaced_by_a_new_candidate_still_requires_l4(self):
        target_path, target = self.existing(); original = target_path.read_bytes()
        path, req = self.producer_request()
        self.reply(path, req, self.coverage_payload(req['model_input'], [target]))
        path, req = self.pending()
        observation = {'kind': 'defect', 'issue': 'Existing content does not cover this source.',
                       'source_refs': req['model_input']['scope'], 'target_refs': [target],
                       'affected_operations': ['draft_conversion']}
        self.reply(path, req, self.verifier_payload(req['model_input'], 'error', [observation]))
        path, req = self.pending(); self.reply(path, req, self.requirements(req))
        path, req = self.pending()
        self.assertEqual(req['role'], 'verification')
        self.assertEqual(req['model_input']['records']['coverage_claims'], [])
        payload = self.verifier_payload(req['model_input'])
        payload['resolved_findings'] = [f['id'] for f in read(self.folder / 'report.yaml')['findings'] if f['kind'] == 'defect']
        self.reply(path, req, payload)
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(result['l4'], 'required')
        self.assertEqual(len(result['outputs']), 1)
        self.assertEqual(result['reused_refs'], [])
        self.assertEqual(target_path.read_bytes(), original)

    def test_coverage_cannot_hide_partial_handling_in_another_entry(self):
        _, target = self.existing()
        path, req = self.producer_request()
        payload = self.coverage_payload(req['model_input'], [target])
        payload['handling'].append({'source_ref': req['model_input']['scope'][0],
            'deferral': {'reason': 'Only part is represented.', 'revisit': 'Supply the missing condition.'}})
        with self.assertRaisesRegex(RecordError, 'one handling entry'):
            self.reply(path, req, payload)

    def test_candidate_source_gap_without_source_ref_keeps_existing_route(self):
        self.policy['require_l4'] = True; self.persist_policy()
        path, req = self.producer_request(); self.reply(path, req, self.requirements(req))
        path, req = self.pending()
        observation = {'kind': 'source_gap', 'issue': 'The governing source is missing.',
                       'source_refs': [], 'affected_operations': ['draft_conversion']}
        self.reply(path, req, self.verifier_payload(req['model_input'], 'incomplete', [observation]))
        result = advance(self.root, WI)
        self.assertEqual(result['action'], 'human_gate', result)
        self.assertEqual(read(self.folder / 'report.yaml')['findings'][0]['owner'], 'requirements')


class DeferredWorkTests(unittest.TestCase):
    setUp = FileOrchestrationTests.setUp
    persist_assignment = FileOrchestrationTests.persist_assignment
    persist_policy = FileOrchestrationTests.persist_policy
    pending = FileOrchestrationTests.pending
    reply = FileOrchestrationTests.reply
    knowledge = FileOrchestrationTests.knowledge
    candidate = FileOrchestrationTests.candidate
    requirements = FileOrchestrationTests.requirements
    reasoning_fixture = FileOrchestrationTests.reasoning_fixture

    def defer(self):
        path, req = self.pending()
        payload = {'processed': req['model_input']['scope'], 'groups': [], 'findings': [],
                   'handling': [{'source_ref': r, 'deferral': {
                       'reason': 'This material needs a separately assigned conversion.',
                       'revisit': 'An authorized continuation includes these exact source fragments.'}}
                       for r in req['model_input']['scope']]}
        self.reply(path, req, payload)
        result = run(self.root, WI)
        self.assertEqual(result['action'], 'blocked', result)
        self.assertFalse(read(self.folder / 'report.yaml')['gate_requirements'])
        return result['deferred_work'][0]

    def continuation(self, entry, *, link=True, other_sources=None):
        from orchestrate import add_assignment
        other = 'WI-002-continue'
        risk_path = self.root / 'workspace/risks/risk-register.yaml'
        register = read(risk_path)
        register['decisions'].append({**register['decisions'][0], 'id': 'DEC-CONTINUE', 'work_item': other})
        save(risk_path, register, 'risk_register')
        assignment = deepcopy(self.assignment)
        assignment.update(work_item=other, risk_decision='DEC-CONTINUE', baseline={'repository': str(FRAMEWORK)})
        assignment.pop('risk_ref')
        if link:
            assignment['resumes_deferrals'] = [{k: entry[k] for k in ('work_item', 'finding_id')}]
        if other_sources is not None:
            assignment['scope']['sources'] = other_sources
        path = self.root / 'continue.yaml'; save(path, assignment)
        add_assignment(self.root, other, path)
        return other

    def test_deferral_survives_cli_restart_without_human_gate(self):
        entry = self.defer()
        self.assertEqual(entry['owner'], 'knowledge')
        source_map = read(self.root / MAP)
        self.assertIn(WI + '/' + entry['finding_id'], source_map['work_items'][0]['handling'][0]['finding_refs'])
        result = subprocess.run([sys.executable, str(FRAMEWORK / 'tooling/orchestrate.py'), str(self.root), WI, '--status'],
                                text=True, capture_output=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)['deferred_work'], [entry])
        repeated = run(self.root, WI)
        self.assertEqual(repeated['deferred_work'], [entry])
        self.assertEqual(len(read(self.folder / 'report.yaml')['findings']), 1)

    def test_continuation_closes_only_after_l4_and_retries_without_reasoning(self):
        from orchestrate import deferred_work
        entry = self.defer(); other = self.continuation(entry)
        self.assertEqual(deferred_work(self.root)[0]['continuations'], [other])
        self.assertEqual(read(self.folder / 'report.yaml')['findings'][0]['resolution']['status'], 'open')
        calls = []
        result = run(self.root, other, reasoning=self.reasoning_fixture(calls))
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(calls, ['knowledge', 'requirements', 'verification'])
        self.assertEqual(result['resolved_deferrals'], [WI + '/' + entry['finding_id']])
        self.assertEqual(result['deferred_work'], [])
        finding = read(self.folder / 'report.yaml')['findings'][0]
        self.assertEqual(finding['resolution']['status'], 'resolved')
        for ref in finding['resolution']['evidence_refs']: resolve_pin(self.root, ref)
        retry = run(self.root, other, reasoning=self.reasoning_fixture(calls))
        self.assertEqual(retry['action'], 'completed', retry)
        self.assertEqual(calls, ['knowledge', 'requirements', 'verification'])
        self.assertEqual(retry['resolved_deferrals'], [])

    def test_same_source_without_explicit_continuation_does_not_close(self):
        entry = self.defer(); other = self.continuation(entry, link=False)
        result = run(self.root, other, reasoning=self.reasoning_fixture([]))
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(len(result['deferred_work']), 1)

    def test_existing_coverage_can_close_without_creating_a_document(self):
        entry = self.defer()
        _, target = ExistingCoverageTests.existing(self, attach=False)
        self.assignment['scope']['artifact_refs'] = [target]
        other = self.continuation(entry)
        base = self.reasoning_fixture([])
        fixture = self
        class Coverage:
            def respond(inner, data, executor, exchange):
                if 'payload_requirements' in data['output_contract']['payload']['$ref']:
                    return {'status': 'completed', 'message': 'Synthetic coverage.',
                            'payload': ExistingCoverageTests.coverage_payload(fixture, data, [target])}
                return base.respond(data, executor, exchange)
        result = run(self.root, other, reasoning=Coverage())
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(result['outputs'], [])
        self.assertEqual(result['reused_refs'], [target])
        self.assertEqual(result['resolved_deferrals'], [WI + '/' + entry['finding_id']])

    def test_continuation_rejects_another_source_identity_before_reasoning(self):
        entry = self.defer()
        other = self.root / 'different-origin.txt'
        other.write_bytes((self.root / 'input.txt').read_bytes())
        with self.assertRaisesRegex(RecordError, 'outside its authorized source scope'):
            self.continuation(entry, other_sources=[{'location': str(other), 'digest': digest(other.read_bytes())}])
        self.assertFalse((self.root / 'workspace/work-items/WI-002-continue/description.yaml').exists())

    def test_continuation_rejects_changed_source_version(self):
        entry = self.defer()
        source = self.root / 'input.txt'; source.write_text('Changed requirement.\n', encoding='utf-8')
        with self.assertRaisesRegex(RecordError, 'outside its authorized source scope'):
            self.continuation(entry, other_sources=[{'location': str(source), 'digest': digest(source.read_bytes())}])

    def test_continuation_reads_retained_version_after_original_changes(self):
        entry = self.defer()
        (self.root / 'input.txt').write_text('Unassigned new content.\n', encoding='utf-8')
        other = self.continuation(entry)
        step = run(self.root, other)
        self.assertIn('Reserve an item.', read(step['request'])['model_input']['sources'][0]['text'])
        result = run(self.root, other, reasoning=self.reasoning_fixture([]))
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(result['resolved_deferrals'], [WI + '/' + entry['finding_id']])

    def test_continuation_does_not_require_the_original_file(self):
        entry = self.defer()
        (self.root / 'input.txt').rename(self.root / 'moved-original.txt')
        other = self.continuation(entry)
        result = run(self.root, other, reasoning=self.reasoning_fixture([]))
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(result['resolved_deferrals'], [WI + '/' + entry['finding_id']])

    def test_incomplete_review_cannot_close_even_when_draft_allows_it(self):
        entry = self.defer()
        self.policy['draft_limitations'] = ['incomplete']; self.persist_policy()
        self.assignment['acceptance_criteria']['allow_limitations'] = ['incomplete']
        other = self.continuation(entry)
        base = self.reasoning_fixture([])
        class Incomplete:
            def respond(inner, data, executor, exchange):
                result = base.respond(data, executor, exchange)
                if 'payload_verification' in data['output_contract']['payload']['$ref']:
                    result['payload']['result'] = 'incomplete'
                return result
        result = run(self.root, other, reasoning=Incomplete())
        self.assertEqual(result['action'], 'blocked', result)
        self.assertEqual(len(result['deferred_work']), 1)

    def test_deferred_conditions_are_bounded_and_do_not_leak_other_work(self):
        entry = self.defer(); other = self.continuation(entry)
        step = run(self.root, other)
        data = read(step['request'])['model_input']
        relevant = [d for d in data['dependencies'] if d.get('source_refs')]
        self.assertEqual(len(relevant), 1)
        self.assertEqual(relevant[0]['source_refs'], entry['source_refs'])
        self.assertIn('separately assigned', relevant[0]['text'])
        self.assertEqual(data['records']['findings'], [])

    def test_continuation_processes_only_linked_fragments_with_neighbor_retrieval(self):
        self.assignment['limits'].update(fragment_lines=1, fragments_per_call=2)
        self.persist_assignment()
        entry = self.defer(); other = self.continuation(entry)
        step = run(self.root, other)
        request = read(step['request']); data = request['model_input']
        self.assertEqual(data['scope'], entry['source_refs'])
        self.assertEqual(len(data['sources']), 1)
        neighbor = next(r for r in data['records']['available_context'] if r['artifact_id'] == entry['source_refs'][0]['artifact_id'])
        save(Path(step['reply_to']), {'status': 'needs_input', 'message': 'Need the adjacent condition.',
                                     'payload': {'kind': 'context', 'refs': [neighbor]}})
        step = run(self.root, other)
        data = read(step['request'])['model_input']
        self.assertEqual(data['scope'], entry['source_refs'])
        self.assertEqual(len(data['sources']), 2)
        self.assertEqual(len([d for d in data['dependencies'] if d.get('source_refs')]), 1)
        result = run(self.root, other, reasoning=self.reasoning_fixture([]))
        self.assertEqual(result['action'], 'completed', result)
        self.assertEqual(result['resolved_deferrals'], [WI + '/' + entry['finding_id']])
        self.assertEqual(len(result['deferred_work']), 1)
        self.assertNotEqual(result['deferred_work'][0]['source_refs'], entry['source_refs'])

    def test_interruption_before_closing_is_recoverable(self):
        entry = self.defer(); other = self.continuation(entry)
        real_save = save
        def interrupted(path, content, kind=None):
            if Path(path) == self.folder / 'report.yaml' and any(
                    f['resolution']['status'] == 'resolved' for f in content.get('findings', [])):
                raise OSError('Interrupted closing origin')
            return real_save(path, content, kind)
        calls = []
        with patch('orchestrate.save', side_effect=interrupted):
            with self.assertRaisesRegex(OSError, 'Interrupted closing origin'):
                run(self.root, other, reasoning=self.reasoning_fixture(calls))
        self.assertEqual(read(self.folder / 'report.yaml')['findings'][0]['resolution']['status'], 'open')
        result = run(self.root, other, reasoning=self.reasoning_fixture(calls))
        self.assertEqual(result['resolved_deferrals'], [WI + '/' + entry['finding_id']])
        self.assertEqual(calls, ['knowledge', 'requirements', 'verification'])

    def test_checked_bytes_are_revalidated_before_closing(self):
        from orchestrate import settle_deferrals
        entry = self.defer(); other = self.continuation(entry)
        def tampered(project, work_item, result):
            path = project / result['outputs'][0]['location']
            document = read(path); document['header']['description'] += ' Unreviewed edit.'
            save(path, document)
            return settle_deferrals(project, work_item, result)
        with patch('orchestrate.settle_deferrals', side_effect=tampered):
            with self.assertRaisesRegex(RecordError, 'verified representation|changed pin'):
                run(self.root, other, reasoning=self.reasoning_fixture([]))
        self.assertEqual(read(self.folder / 'report.yaml')['findings'][0]['resolution']['status'], 'open')

    def test_status_reports_changed_closure_evidence(self):
        from orchestrate import deferred_work
        entry = self.defer(); other = self.continuation(entry)
        result = run(self.root, other, reasoning=self.reasoning_fixture([]))
        path = self.root / result['outputs'][0]['location']
        document = read(path); document['header']['description'] += ' Unreviewed edit.'
        save(path, document)
        with self.assertRaisesRegex(RecordError, 'closure evidence'):
            deferred_work(self.root)

    def test_legacy_deferral_remains_visible_without_lifecycle_link(self):
        from orchestrate import deferred_work
        self.defer()
        report = read(self.folder / 'report.yaml'); report['findings'] = []
        save(self.folder / 'report.yaml', report, 'report')
        entries = deferred_work(self.root)
        self.assertEqual(len(entries), 1)
        self.assertIsNone(entries[0]['finding_id'])
        self.assertIn('Reconcile', entries[0]['required_action'])

    def test_deferral_does_not_stop_unrelated_group_and_model_cannot_close_it(self):
        self.assignment['limits']['fragment_lines'] = 1
        self.assignment['acceptance_criteria']['allow_limitations'] = ['incomplete']
        self.policy['draft_limitations'] = ['incomplete']
        self.persist_assignment(); self.persist_policy()
        path, req = self.pending()
        self.reply(path, req, {'processed': req['model_input']['scope'], 'groups': [], 'findings': [],
            'handling': [{'source_ref': req['model_input']['scope'][0],
                          'deferral': {'reason': 'Deferred first part.', 'revisit': 'Explicit follow-up.'}}]})
        path, req = self.pending()
        payload = self.knowledge(req); payload['resolved_findings'] = ['F-0001']
        with self.assertRaisesRegex(RecordError, 'owned question with its authorized answer'):
            self.reply(path, req, payload)
        # Rejecting an invented closure does not prevent valid work on the other part.
        self.reply(path, req, self.knowledge(req))
        result = run(self.root, WI, reasoning=self.reasoning_fixture([]))
        self.assertEqual(result['action'], 'completed', result)
        self.assertIn('incomplete', result['limitations'])
        self.assertEqual(len(result['deferred_work']), 1)
        self.assertFalse(read(self.folder / 'report.yaml')['gate_requirements'])

    def test_continuation_cannot_target_an_unknown_finding(self):
        entry = self.defer(); entry['finding_id'] = 'F-9999'
        with self.assertRaisesRegex(RecordError, 'existing deferred_work finding'):
            self.continuation(entry)

    def test_exclusion_requires_declared_purpose_and_project_scope(self):
        path, req = self.pending()
        payload = {'processed': req['model_input']['scope'], 'groups': [], 'findings': [],
                   'handling': [{'source_ref': req['model_input']['scope'][0], 'exclusion': {'reason': 'Off topic.'}}]}
        with self.assertRaisesRegex(RecordError, 'purpose and project_scope'):
            self.reply(path, req, payload)
        self.assertTrue(read(self.root / MAP)['work_items'][0]['unexamined'])

    def test_excluded_fragment_cannot_be_returned_in_a_group(self):
        self.assignment['scope'].update(purpose='Prepare reservation requirements.', project_scope='Item reservations.')
        self.persist_assignment()
        path, req = self.pending()
        self.assertEqual(req['model_input']['records']['assignment']['scope']['project_scope'], 'Item reservations.')
        payload = self.knowledge(req)
        payload['handling'] = [{'source_ref': req['model_input']['scope'][0], 'exclusion': {'reason': 'Outside the project.'}}]
        with self.assertRaisesRegex(RecordError, 'excluded fragment cannot also be routed'):
            self.reply(path, req, payload)


if __name__ == '__main__':
    unittest.main()
