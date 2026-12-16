"""Executable, stateless documentation agents; reasoning is one bounded dependency."""

from copy import deepcopy
from dataclasses import dataclass, replace
import json
from pathlib import Path
import re
import subprocess
import sys

from source_intake import MAP, excerpt, intake, next_id, ref_key
from trace_catalog import catalog, decision_sources, element_ids, coverage_claims, coverage_outputs
from agent_tools import latest_outputs, local_ids, next_revision, now, run_checks, transaction
from reasoning import reason
from business_logic import (prepare_companions, representations, companion_bytes,
                            SCHEMA as LOGIC_SCHEMA)
from validate_records import (FRAMEWORK, RecordError, check_request, contract, digest, immutable,
                              inside, load, pin, read, render, resolve_pin, save, validate, validate_return,
                              package_for, package_header, PACKAGES, PRODUCERS)


@dataclass(frozen=True)
class AgentTask:
    project: Path
    folder: Path
    config: dict
    assignment: dict
    references: list
    report: dict
    mapping: dict
    scope: list
    group_id: str | None = None
    correction: dict | None = None
    candidate_ids: list | None = None
    decisions: list | None = None
    candidate_outputs: list | None = None
    retrieval_refs: list | None = None


def narrow_contract(kind):
    schema = contract(kind)
    wanted, pending = {}, [kind]
    while pending:
        name = pending.pop()
        if name in wanted:
            continue
        wanted[name] = schema['$defs'][name]
        pending.extend(re.findall(r'"\$ref": "#/\$defs/([^"/]+)"', json.dumps(wanted[name])))
    return {'$schema': schema['$schema'], '$ref': '#/$defs/' + kind, '$defs': wanted}


def markdown_section(text, heading):
    marker = '## ' + heading + '\n'
    if marker not in text:
        raise RecordError('Missing governing instruction section: ' + heading)
    return marker + text.split(marker, 1)[1].split('\n## ', 1)[0].strip()


def finding_key(finding):
    return (finding['issue'], finding.get('kind', 'source_gap'), finding['owner'], finding.get('group_id'),
            frozenset(ref_key(r) for r in finding['source_refs']),
            frozenset(ref_key(r) for r in finding['target_refs']),
            frozenset(finding['affected_operations']))


def produces_target(request, response, target, sources):
    if request['role'] not in PRODUCERS.values() or response['status'] != 'completed':
        return False
    payload = response['payload']
    return (any(c['artifact_id'] == target['artifact_id'] for c in payload['candidates']) or
            any(ref_key(h['source_ref']) in {ref_key(r) for r in sources} and
                any(ref_key(t)[:2] == ref_key(target)[:2] for t in h.get('covered_by', []))
                for h in payload['handling']))


def target_routes(project, report, target, sources):
    routes, seen = set(), {}
    for handoff in reversed(report['handoffs']):
        req, res = read(resolve_pin(project, handoff['request'])), read(resolve_pin(project, handoff['response']))
        if req['role'] not in PRODUCERS.values() or res['status'] != 'completed':
            continue
        route = (req['role'], req['model_input']['group_id'])
        if not sources and produces_target(req, res, target, []):
            return {route}
        shared = [r for r in sources if r in res['payload']['processed'] and ref_key(r) not in seen.get(route, set())]
        seen.setdefault(route, set()).update(ref_key(r) for r in shared)
        if shared and produces_target(req, res, target, shared):
            routes.add(route)
    return routes


def replace_coverage(project, report, state, request, response):
    """Keep the latest proposal per producer/group/fragment; history stays in CRPs."""
    active = {}
    pairs = [(read(resolve_pin(project, h['request'])), read(resolve_pin(project, h['response'])))
             for h in report['handoffs']] + [(request, response)]
    for req, res in pairs:
        if req['role'] not in PRODUCERS.values() or res['status'] != 'completed':
            continue
        for ref in res['payload']['processed']:
            active[(req['role'], req['model_input']['group_id'], ref_key(ref))] = [
                h for h in res['payload']['handling'] if h.get('covered_by') and ref_key(h['source_ref']) == ref_key(ref)]
    # Deferred work outlives replacement of a coverage proposal; keep its lifecycle link.
    deferred = [{k: v for k, v in h.items() if k != 'covered_by'} for h in state['handling']
                if h.get('covered_by') and h.get('deferral')]
    state['handling'] = [h for h in state['handling'] if not h.get('covered_by')]
    state['handling'].extend(h for h in deferred if h not in state['handling'])
    for entries in active.values():
        for entry in entries:
            if entry not in state['handling']:
                state['handling'].append(entry)


class DocumentationAgent:
    """Prepare -> tool/budget checks -> reasoning -> validate/apply -> durable return.

    Instances have no conversational memory. Only the assigned files and the pinned
    request survive an invocation. The orchestrator owns policy and retry decisions.
    """

    def start(self, task, reasoning, before_apply):
        self.prepare_request(task)
        return self.resume(task.project, task.folder, task.assignment, task.report, reasoning, before_apply)

    def resume(self, project, folder, assignment, report, reasoning, before_apply):
        request_path = resolve_pin(project, report['pending_request'])
        request = load('request', request_path)
        if request['role'] != self.role:
            raise RecordError('Agent was assigned a different role.')
        if request['budget']['status'] != 'pass':
            if (request_path.parent / 'model-output.json').exists():
                raise RecordError('Model input budget is not verified; response cannot be applied.')
            return {'action': 'blocked', 'request': str(request_path), 'budget': request['budget']}
        check_request(project, request)
        self.check_context(project, report, request)
        response = reason(project, request_path, request, reasoning)
        if response is None:
            return {'action': 'await_response', 'agent': self.role, 'request': str(request_path),
                    'model_input': str(request_path.parent / 'model-input.json'),
                    'reply_to': str(request_path.parent / 'model-output.json'), 'budget': request['budget']}
        stopped = before_apply()
        if stopped:
            return stopped
        return self.apply_response(project, folder, assignment, report, response)

    @staticmethod
    def check_context(project, report, request):
        findings = {f['id']: f for f in report['findings']}
        if any(findings.get(f['id']) != f for f in request['model_input']['records']['findings']):
            raise RecordError('Findings changed during the request; refresh the input context.')
        current = digest(render([pin(project, p) for _, p, _ in catalog(project)]).encode('utf-8'))
        if request.get('inventory_digest') != current:
            raise RecordError('Canonical inventory changed during the request; ownership must be rechecked.')

    def prepare_request(self, task):
        project, folder, config, assignment, references, report, mapping = (
            task.project, task.folder, task.config, task.assignment, task.references, task.report, task.mapping)
        role, scope, group_id, correction = self.role, task.scope, task.group_id, task.correction
        executor = assignment['executors'].get(role)
        if executor is None:
            raise RecordError('No assigned ' + role + ' executor.')
        work_item = assignment['work_item']
        calls = list((project / 'workspace/pods').glob('*/' + work_item + '/CRP-*/request.yaml'))
        number = max((int(p.parent.name[4:]) for p in calls), default=0) + 1
        call_id = f'CRP-{number:04d}'
        call_folder = project / 'workspace/pods' / role / work_item / call_id
        input_refs = list(references) + [pin(project, inside(project, MAP))]
        # Pin code and governing rules as well as data: resume never silently changes instructions.
        rules = ['artifacts/crp/README.md', 'methodology/traceability.md', 'methodology/verification.md',
                 'schemas/records.schema.json', 'methodology/gates.md', 'risk-model/risk-model.md',
                 'templates/TEMPLATE-RULES.md']
        rules += [p.relative_to(FRAMEWORK).as_posix() for p in (FRAMEWORK / 'tooling').glob('*.py')
                  if not p.name.startswith('test_')]
        instruction_names = ['artifacts/crp/README.md', *self.instructions]
        if role == 'verification':
            instruction_names.extend(['methodology/verification.md', 'methodology/traceability.md'])
        instructions = []
        for name in dict.fromkeys(rules + instruction_names):
            reference = pin(FRAMEWORK, FRAMEWORK / name, 'framework')
            input_refs.append(reference)
            if name in instruction_names:
                text = (FRAMEWORK / name).read_text(encoding='utf-8')
                sections = {'artifacts/crp/README.md': ['Reasoning contract'],
                            'methodology/verification.md': ['L4 semantic review', 'Architecture handoff'],
                            'methodology/traceability.md': ['Source-to-target comparison']}
                if name in sections:
                    text = '\n\n'.join(markdown_section(text, heading) for heading in sections[name])
                instructions.append({'ref': reference, 'text': text})
        selected = list(scope)
        claims = coverage_claims(mapping, work_item, scope) if role == 'verification' else []
        retrieved = task.retrieval_refs or []
        # Whole source versions are authorized for retrieval; processing still uses
        # the request's bounded scope (only linked fragments in a continuation).
        source_versions = {(s['location'], s['digest']) for s in assignment['scope']['sources']}
        source_keys = {(s['artifact_id'], s['revision'], f['element_id']) for s in mapping['sources']
                       if (s.get('origin'), s['digest']) in source_versions for f in s['fragments']}
        selected.extend(r for r in retrieved if ref_key(r) in source_keys and r not in selected)
        candidates = []
        headers = {}
        records = catalog(project)
        inventory_digest = digest(render([pin(project, path) for _, path, _ in records]).encode('utf-8'))
        if role == 'verification':
            for output in report.get('approval_candidates', []):
                path = inside(project, output['location'])
                document = read(path)
                records.append((document['header'], path, document))
        own_ids = set(task.candidate_ids or [])
        editable = [r for r in assignment['scope'].get('editable_artifact_refs', [])
                    if any(ref_key(r)[:2] == (h['artifact_id'], h['revision']) and PRODUCERS.get(h['artifact_type']) == role
                           for h, _, _ in records)]
        if task.candidate_ids is None and self.artifact_type:
            for handoff in report['handoffs']:
                previous = read(resolve_pin(project, handoff['request']))
                response = read(resolve_pin(project, handoff['response']))
                if (previous['role'] == role and previous['model_input']['group_id'] == group_id
                        and response['status'] == 'completed'):
                    own_ids.update(c['artifact_id'] for c in response['payload']['candidates'])
        owned = task.candidate_outputs if task.candidate_outputs is not None else [
            o for o in latest_outputs(report) if o['artifact_id'] in own_ids]
        owned = list(owned)
        if self.artifact_type and task.candidate_ids is None:
            for reference in editable:
                if any(o['artifact_id'] == reference['artifact_id'] for o in owned):
                    continue
                current = next((o for o in latest_outputs(report) if o['artifact_id'] == reference['artifact_id']), None)
                if current is None:
                    h, path, _ = next((h, p, d) for h, p, d in records if ref_key(reference)[:2] == (h['artifact_id'], h['revision']))
                    current = {**{k: h[k] for k in ('artifact_id', 'revision', 'producer', 'updated_at')},
                               **{k: v for k, v in pin(project, path).items() if k != 'root'}}
                owned.append(current)
        own_ids.update(o['artifact_id'] for o in owned)
        canonical_pins = []
        for output in owned:
            path = inside(project, output['location'])
            if digest(path.read_bytes()) != output['digest']:
                raise RecordError('Previously returned artifact was changed outside this work item.')
            document = read(path)
            if self.artifact_type and PRODUCERS.get(document['header']['artifact_type']) != role:
                raise RecordError('Candidate belongs to another producing pod.')
            candidates.append(document)
            input_refs.append(pin(project, path))
            canonical_pins.append(pin(project, path))
            if self.artifact_type:
                header = deepcopy(document['header'])
                if not header['revision'].isdigit():
                    raise RecordError('Nonnumeric revision requires the owner\'s versioning rule.')
                header.update(revision=next_revision(project, header['artifact_id']), updated_at=now()[:10],
                              producer=executor['id'], status='draft', approver=None)
                headers[header['artifact_id']] = header
        used = {h['artifact_id'] for h, _, _ in records} | {s['artifact_id'] for s in mapping['sources']}
        for path in (project / 'workspace/pods').glob('*/*/CRP-*/request.yaml'):
            used.update(read(path)['model_input']['headers'])
        if self.artifact_type:
            for kind in (p['artifact_type'] for p in assignment['packages'] if PRODUCERS[p['artifact_type']] == role):
                for _ in range(assignment['limits']['new_artifacts_per_call']):
                    identity = next_id('ART-', used)
                    used.add(identity)
                    headers[identity] = {**package_header(kind), 'artifact_id': identity,
                                         'product': config['product'], 'status': 'draft', 'revision': '1',
                                         'updated_at': now()[:10], 'producer': executor['id'],
                                         'author': assignment['author'], 'approver': None}
        sources = []
        for reference in selected:
            sources.append(excerpt(project, mapping, reference))
            source = next(s for s in mapping['sources']
                          if (s['artifact_id'], s['revision']) == ref_key(reference)[:2])
            input_refs.append(pin(project, inside(project, source['location'])))
        dependencies = []
        wanted = list(assignment['scope'].get('artifact_refs', []))
        wanted.extend(r for r in retrieved if ref_key(r) not in source_keys)
        for document in candidates:
            wanted.extend(link for link in document['header']['traceability']
                          if any((h['artifact_id'], h['revision']) == ref_key(link)[:2] for h, _, _ in records))
        # A mixed source's context is available to Requirements as read-only candidate evidence.
        if role == 'requirements':
            scope_keys = {ref_key(r) for r in scope}
            for output in latest_outputs(report):
                document = read(inside(project, output['location']))
                if document['header']['artifact_type'] == 'project_context' and any(
                        ref_key(link) in scope_keys for link in document['header']['traceability']):
                    wanted.append(document['header'])
        for h, path, document in records:
            if h['artifact_id'] not in own_ids and any(ref_key(r)[:2] == (h['artifact_id'], h['revision']) for r in wanted):
                dependencies.append(document)
                reference = pin(project, path)
                canonical_pins.append(reference)
                input_refs.append(reference)
        # Native companions are exact, budgeted input files, not knowledge from a prior chat.
        for document in candidates + dependencies[:]:
            if not isinstance(document, dict) or 'header' not in document:
                continue
            native_blocks = [(e, b) for e, b in representations(document) if b.get('format') == 'dmn/1.1-table']
            if not native_blocks:
                continue
            owner_path = project / 'workspace/artifacts' / PACKAGES[document['header']['artifact_type']] / 'owner.yaml'
            for entry, block in native_blocks:
                path, data = companion_bytes(owner_path, document, entry, block)
                reference = pin(project, path)
                input_refs.append(reference)
                dependencies.append({'ref': reference, 'text': data.decode('utf-8')})
        for reference in assignment['scope']['context_refs']:
            dependencies.append({'ref': reference, 'text': resolve_pin(project, reference).read_text(encoding='utf-8')})
        linked = {ref_key(link)[:2] for doc in candidates + dependencies if 'header' in doc
                  for link in doc['header']['traceability']}
        for reference, path, decision, basis in decision_sources(project):
            if ref_key(reference)[:2] not in linked:
                continue
            dependencies.append({'ref': reference, 'decision': decision})
            input_refs.extend([pin(project, path), *basis])
            for evidence in decision['evidence_refs']:
                attached = {'ref': evidence, 'text': resolve_pin(project, evidence).read_text(encoding='utf-8')}
                if attached not in dependencies:
                    dependencies.append(attached)
        decisions = task.decisions or []
        if decisions:
            input_refs.append(pin(project, folder / 'decisions-gates.yaml'))
            for decision in decisions:
                for reference in decision['decision']['evidence_refs']:
                    input_refs.append(reference)
                    dependencies.append({'ref': reference, 'text': resolve_pin(project, reference).read_text(encoding='utf-8')})
        package_content = {}
        if self.uses_package:
            types = {p['artifact_type'] for p in assignment['packages'] if PRODUCERS[p['artifact_type']] == role} if self.artifact_type else {d['header']['artifact_type'] for d in candidates}
            for kind in sorted(types):
                content = {}
                for name in ('schema.json', 'checks.yaml', 'checks-schema.json'):
                    path = package_for(kind) / name
                    input_refs.append(pin(FRAMEWORK, path, 'framework'))
                    if name == 'schema.json':
                        content[name] = read(path)
                    elif name == 'checks.yaml':
                        content[name] = [{k: c[k] for k in ('id', 'description')} for c in read(path)['checks']]
                instruction_path = package_for(kind) / 'README.md'
                if instruction_path.exists():
                    input_refs.append(pin(FRAMEWORK, instruction_path, 'framework'))
                    content['instructions'] = instruction_path.read_text(encoding='utf-8')
                if content['schema.json'].get('x-ai-pdlc-business-logic'):
                    input_refs.append(pin(FRAMEWORK, LOGIC_SCHEMA, 'framework'))
                    content['business_logic_schema'] = read(LOGIC_SCHEMA)
                    logic_instructions = FRAMEWORK / 'templates/BUSINESS-LOGIC.md'
                    input_refs.append(pin(FRAMEWORK, logic_instructions, 'framework'))
                    content['business_logic_instructions'] = logic_instructions.read_text(encoding='utf-8')
                    native_seed = FRAMEWORK / 'templates/DMN-TEMPLATE.dmn'
                    input_refs.append(pin(FRAMEWORK, native_seed, 'framework'))
                    content['dmn_template'] = native_seed.read_text(encoding='utf-8')
                    for name in ('business_logic.cjs', 'package.json', 'package-lock.json'):
                        input_refs.append(pin(FRAMEWORK, FRAMEWORK / 'tooling' / name, 'framework'))
                package_content[kind] = content
            if len(package_content) == 1:
                package_content = next(iter(package_content.values()))
        scope_keys = {ref_key(r) for r in selected}
        findings = [f for f in report['findings'] if not f['source_refs'] or
                    any(ref_key(r) in scope_keys for r in f['source_refs']) or
                    any(r['artifact_id'] in own_ids for r in f['target_refs'])]
        # Supply only the linked deferrals intersecting this portion, pinned to their
        # immutable producer return rather than the mutable origin report.
        for link in assignment.get('resumes_deferrals', []):
            origin = load('report', inside(project, 'workspace/work-items/' + link['work_item'] + '/report.yaml'))
            finding = next(f for f in origin['findings'] if f['id'] == link['finding_id'])
            if not any(ref_key(r) in scope_keys for r in finding['source_refs']):
                continue
            handoff = next(h for h in origin['handoffs'] if read(resolve_pin(project, h['request']))['id'] == finding['request_id'])
            resolve_pin(project, handoff['response'])
            input_refs.append(handoff['response'])
            dependencies.append({'ref': handoff['response'], 'text': finding['issue'],
                                 'source_refs': finding['source_refs']})
        # Group summaries retain ownership cues, not every source member of unrelated groups.
        groups = [g for g in mapping['groups'] if g['id'] == group_id] if group_id else [
            {**g, 'members': []} for g in mapping['groups']]
        latest = {}
        for h, _, _ in records:
            prior = latest.get(h['artifact_id'])
            if prior is None or (h['revision'].isdigit() and prior['revision'].isdigit() and int(h['revision']) > int(prior['revision'])):
                latest[h['artifact_id']] = h
        context_versions = {ref_key(o)[:2] for o in latest_outputs(report)} | {ref_key(r)[:2] for r in wanted}
        eligible_context = [h for h, _, _ in records if h['artifact_type'] == 'project_context' and ref_key(h)[:2] in context_versions]
        visible = [h for h in latest.values() if role == 'knowledge' or PRODUCERS.get(h['artifact_type']) == role
                   or h['artifact_id'] in own_ids]
        visible.extend(h for h in eligible_context if h not in visible)
        index = [{k: h.get(k) for k in ('artifact_id', 'revision', 'artifact_type', 'title', 'description', 'status')} for h in visible]
        available = []
        for source in mapping['sources']:
            refs = [{**{k: source[k] for k in ('artifact_id', 'revision')}, 'element_id': f['element_id']} for f in source['fragments']]
            for i, reference in enumerate(refs):
                if reference in selected:
                    available.extend(r for r in refs[max(0, i - 1):i + 2] if ref_key(r) in source_keys and r not in selected)
        available.extend({k: h[k] for k in ('artifact_id', 'revision')} for h in visible if h['artifact_id'] not in own_ids)
        model_input = {'task': self.task, 'scope': scope, 'group_id': group_id, 'instructions': instructions,
                       'sources': sources, 'records': {'assignment': {k: assignment[k] for k in
                       ('work_item', 'operation', 'acceptance_criteria', 'permitted_actions')}, 'groups': groups,
                       'findings': findings, 'canonical_index': index, 'decisions': decisions,
                       'coverage_claims': claims,
                       'canonical_pins': canonical_pins, 'editable_refs': editable,
                       'available_context': available, 'context_candidates': [
                           {k: h[k] for k in ('artifact_id', 'revision')} for h in eligible_context] if role == 'requirements' else [],
                       'package': package_content}, 'output_contract': {
                           'result': narrow_contract('reasoning_result'), 'payload': narrow_contract('payload_' + role)},
                       'headers': headers, 'candidates': candidates, 'dependencies': dependencies, 'correction': correction}
        model_input['records']['assignment']['scope'] = {
            key: assignment['scope'].get(key) for key in ('purpose', 'project_scope')}
        budget = {'status': 'incomplete', 'count': None, 'limit': executor['input_token_limit'],
                  'reason': 'Executor limit, compatible counter and complete input overhead must be configured.'}
        if executor['input_token_limit'] is not None and executor['counter'] is not None and executor['overhead_tokens'] is not None:
            counter_path = resolve_pin(project, executor['counter'])
            input_refs.append(executor['counter'])
            try:
                measured = subprocess.run([sys.executable, str(counter_path)],
                                          input=render(model_input).encode('utf-8'),
                                          capture_output=True, timeout=30, check=True)
                value = json.loads(measured.stdout)
                if not isinstance(value, dict) or set(value) != {'input_tokens'} or type(value['input_tokens']) is not int or value['input_tokens'] < 0:
                    raise RecordError('Counter must return {input_tokens: nonnegative integer}.')
                count = value['input_tokens'] + executor['overhead_tokens']
                budget = {'status': 'pass' if count <= executor['input_token_limit'] else 'exceeded',
                          'count': count, 'limit': executor['input_token_limit'],
                          'reason': 'Measured serialized input plus configured adapter overhead.'}
            except Exception as exc:
                budget['reason'] = 'Counter failed: ' + str(exc)
        if budget['status'] == 'exceeded' and len(scope) > 1 and not correction and not retrieved:
            # Rebuild from a smaller exact source portion; never truncate a candidate or summarize evidence.
            return self.prepare_request(replace(task, scope=scope[:max(1, len(scope) // 2)]))
        input_refs = [json.loads(value) for value in dict.fromkeys(json.dumps(r, sort_keys=True) for r in input_refs)]
        request = {'id': work_item + '/' + call_id, 'work_item': work_item, 'role': role, 'executor': executor,
                   'inventory_digest': inventory_digest,
                   'input_refs': input_refs, 'input_digest': digest(render(model_input).encode('utf-8')),
                   'budget': budget, 'model_input': model_input}
        validate('request', request)
        request_path = call_folder / 'request.yaml'
        immutable(request_path, render(request))
        report['pending_request'] = pin(project, request_path)
        report['unfinished'] = [role + ': waiting for file response' if budget['status'] == 'pass'
                                else role + ': input budget is ' + budget['status'] + '; call not authorized']
        save(folder / 'report.yaml', report, 'report')
        return request_path

    def apply_response(self, project, folder, assignment, report, response):
        request_path = resolve_pin(project, report['pending_request'])
        request, response = validate_return(project, request_path, response)
        self.check_context(project, report, request)
        role, payload = request['role'], response['payload']
        if role != self.role:
            raise RecordError('Agent received another role response.')
        response_text = render(response)
        retained = request_path.parent / 'response.yaml'
        mapping = load('map', inside(project, MAP))
        state = next(w for w in mapping['work_items'] if w['work_item'] == assignment['work_item'])
        writes = {}
        if response['status'] == 'needs_input' and payload['kind'] == 'context':
            permitted = {ref_key(r) for r in request['model_input']['records']['available_context']}
            if not {ref_key(r) for r in payload['refs']} <= permitted or len({ref_key(r) for r in payload['refs']}) != len(payload['refs']):
                raise RecordError('Context request must name unique refs from available_context; scope expansion is a separate hold.')
        if response['status'] == 'needs_input':
            if not any(f.get('request_id') == request['id'] for f in report['findings']):
                report['findings'].append({'id': next_id('F-', {f['id'] for f in report['findings']}),
                    'request_id': request['id'], 'group_id': request['model_input']['group_id'],
                    'source_refs': request['model_input']['scope'], 'target_refs': [], 'issue': response['message'],
                    'affected_operations': [assignment['operation']], 'owner': role,
                    'kind': {'context': 'context_request', 'business_decision': 'source_gap',
                             'configuration': 'configuration', 'scope_change': 'scope_change'}[payload['kind']],
                    'requested_refs': payload['refs'],
                    'resolution': {'status': 'open', 'evidence_refs': []}})
        if response['status'] == 'completed':
            scope = {ref_key(r) for r in request['model_input']['scope']}
            processed = payload.get('processed', payload.get('examined', []))
            if not processed or len({ref_key(r) for r in processed}) != len(processed) or not {ref_key(r) for r in processed} <= scope:
                raise RecordError('Response must identify unique actually processed references within the request.')
            issues = payload.get('findings', payload.get('observations', []))
            for observation in issues:
                if (role == 'verification' and not observation.get('target_refs')
                        and len(request['model_input']['candidates']) > 1):
                    raise RecordError('L4 must identify exact observation targets when inspecting multiple candidates.')
                issue = {k: v for k, v in observation.items() if k not in ('kind', 'target_refs')}
                if not {ref_key(r) for r in issue['source_refs']} <= scope:
                    raise RecordError('Finding cites sources outside the request scope.')
                targets = observation.get('target_refs', payload['candidate_refs']) if role == 'verification' else []
                allowed_targets = {ref_key(r) for r in payload.get('candidate_refs', [])}
                allowed_targets.update(ref_key(t) for h in request['model_input']['records'].get('coverage_claims', [])
                                       for t in h['covered_by'])
                if targets and not {ref_key(r) for r in targets} <= allowed_targets:
                    raise RecordError('L4 observation target lies outside inspected candidates.')
                owner, finding_group = role, request['model_input']['group_id']
                if role == 'verification' and observation['kind'] == 'source_gap' and request['model_input']['candidates']:
                    routes = set()
                    for target in targets:
                        target_owners = target_routes(project, report, target, issue['source_refs'])
                        if not target_owners:
                            raise RecordError('L4 source-gap target has no retained producing handoff.')
                        routes.update(target_owners)
                    if len(routes) != 1:
                        raise RecordError('Split a source-gap observation by producing pod and source group.')
                    owner, finding_group = next(iter(routes))
                finding = {**issue, 'target_refs': targets, 'owner': owner,
                           'kind': observation.get('kind', 'source_gap'), 'group_id': finding_group,
                           'request_id': request['id'],
                           'resolution': {'status': 'open', 'evidence_refs': []}}
                if not any(f['resolution']['status'] == 'open' and finding_key(f) == finding_key(finding)
                           for f in report['findings']):
                    report['findings'].append({'id': next_id('F-', {f['id'] for f in report['findings']}), **finding})
            handled = set()
            for handling in payload.get('handling', []):
                handling = deepcopy(handling)
                if ref_key(handling['source_ref']) not in {ref_key(r) for r in processed}:
                    raise RecordError('Handling lies outside processed scope.')
                if not any(handling.get(k) for k in ('finding_refs', 'deferral', 'exclusion', 'covered_by')):
                    raise RecordError('Handling needs coverage, a finding, deferral or exclusion.')
                if handling.get('covered_by'):
                    if role not in PRODUCERS.values():
                        raise RecordError('Only a producing pod may propose existing coverage.')
                    if sum(h['source_ref'] == handling['source_ref'] for h in payload['handling']) != 1:
                        raise RecordError('Combine coverage and partial handling for a fragment in one handling entry.')
                    loaded = request['model_input']['candidates'] + request['model_input']['dependencies']
                    for target in handling['covered_by']:
                        matches = [d for d in loaded if 'header' in d and ref_key(d['header'])[:2] == ref_key(target)[:2]]
                        if len(matches) != 1 or list(element_ids(matches[0])).count(target['element_id']) != 1:
                            raise RecordError('Coverage requires an inspected exact target element; retrieve it first.')
                        if target['artifact_id'] in {c['artifact_id'] for c in payload['candidates']}:
                            raise RecordError('Do not return the same artifact as a candidate and existing coverage.')
                    coverage_outputs(project, [handling])
                if handling.get('finding_refs'):
                    allowed = {assignment['work_item'] + '/' + f['id'] for f in report['findings']}
                    if not set(handling['finding_refs']) <= allowed:
                        raise RecordError('Unknown finding reference.')
                if handling.get('exclusion'):
                    if not all(assignment['scope'].get(k) for k in ('purpose', 'project_scope')):
                        raise RecordError('Exclusion requires explicit assignment purpose and project_scope; request clarification.')
                    grouped = [r for g in payload.get('groups', []) for r in g['members']]
                    traced = [r for c in payload.get('candidates', []) for r in c['traceability']
                              if r['relation'] == 'derived_from']
                    if (handling.get('deferral') or handling.get('covered_by') or
                            any(ref_key(r) == ref_key(handling['source_ref']) for r in grouped + traced)):
                        raise RecordError('An excluded fragment cannot also be routed or represented; refine mixed content first.')
                if handling.get('deferral'):
                    if role == 'verification':
                        raise RecordError('Verification reports gaps; it cannot defer source processing.')
                    deferred = {'source_refs': [handling['source_ref']], 'target_refs': [],
                                'issue': handling['deferral']['reason'] + ' Revisit: ' + handling['deferral']['revisit'],
                                'affected_operations': [assignment['operation']], 'owner': role,
                                'kind': 'deferred_work', 'group_id': request['model_input']['group_id'],
                                'request_id': request['id'], 'resolution': {'status': 'open', 'evidence_refs': []}}
                    finding = next((f for f in report['findings'] if f['resolution']['status'] == 'open'
                                    and finding_key(f) == finding_key(deferred)), None)
                    if finding is None:
                        finding = {**deferred, 'id': next_id('F-', {f['id'] for f in report['findings']})}
                        report['findings'].append(finding)
                    reference = assignment['work_item'] + '/' + finding['id']
                    handling['finding_refs'] = sorted(set(handling.get('finding_refs', []) + [reference]))
                if handling not in state['handling']:
                    state['handling'].append(handling)
                handled.add(ref_key(handling['source_ref']))
            handled.update(ref_key(r) for issue in issues for r in issue['source_refs'])
            self.apply_payload(project, assignment, report, request, response, mapping, state,
                               payload, processed, scope, handled, writes)
            if not {ref_key(r) for r in processed} <= handled:
                raise RecordError('Processed scope has no group, candidate trace or explicit handling/finding.')
            if role in PRODUCERS.values():
                replace_coverage(project, report, state, request, response)
        response_pin = {'root': 'project', 'location': retained.relative_to(project).as_posix(),
                        'digest': digest(response_text.encode('utf-8'))}
        if request['model_input']['correction']:
            retrieval_id = request['model_input']['correction'].get('context_request')
            if retrieval_id:
                finding = next(f for f in report['findings'] if f['id'] == retrieval_id)
                if response['status'] == 'completed' and not {ref_key(r) for r in finding['source_refs']} <= {ref_key(r) for r in processed}:
                    raise RecordError('Context continuation must re-examine its original scope.')
                finding['resolution'] = {'status': 'resolved', 'evidence_refs': [response_pin]}
        if response['status'] == 'completed':
            approved = {entry['finding_id']: entry for entry in request['model_input']['records'].get('decisions', [])}
            for identity in payload.get('resolved_findings', []):
                finding = next((f for f in report['findings'] if f['id'] == identity), None)
                if role == 'verification' and finding and finding.get('kind', 'defect') == 'defect':
                    continue
                if finding is None or identity not in approved or finding['owner'] != role:
                    raise RecordError('Resolve only an owned question with its authorized answer in this request.')
                if response['status'] == 'completed' and not {ref_key(r) for r in finding['source_refs']} <= {ref_key(r) for r in processed}:
                    raise RecordError('Finding resolution must re-examine its source scope.')
                for target in finding['target_refs']:
                    for output in latest_outputs(report):
                        if output['artifact_id'] != target['artifact_id']:
                            continue
                        document = json.loads(writes[output['location']]) if output['location'] in writes else read(inside(project, output['location']))
                        body = document[document['header']['artifact_type']]
                        if any(q['id'] == target.get('element_id') for q in body['open_issues']):
                            raise RecordError('Cannot resolve a finding while its artifact question remains open.')
                finding['resolution'] = {'status': 'resolved', 'evidence_refs': [response_pin,
                    pin(project, folder / 'decisions-gates.yaml')]}
        if response['status'] == 'completed' and role == 'verification':
            for identity in payload.get('resolved_findings', []):
                finding = next((f for f in report['findings'] if f['id'] == identity), None)
                if finding and finding.get('kind') == 'source_gap' and finding['resolution']['status'] == 'resolved':
                    continue
                current = {(r['artifact_id'], r['revision']) for r in payload['candidate_refs']}
                previous_claims = []
                if finding and finding.get('request_id'):
                    for handoff in report['handoffs']:
                        old_request = read(resolve_pin(project, handoff['request']))
                        if old_request['id'] == finding['request_id']:
                            previous_claims = old_request['model_input']['records'].get('coverage_claims', [])
                affected = []
                if finding:
                    affected = [h for h in previous_claims if
                        (not finding['source_refs'] or h['source_ref'] in finding['source_refs']) and
                        any(ref_key(t)[:2] == ref_key(target)[:2] and
                            (not target.get('element_id') or t['element_id'] == target['element_id'])
                            for t in h['covered_by'] for target in finding['target_refs'])]
                current_claims = request['model_input']['records'].get('coverage_claims', [])
                changed_coverage = (bool(affected) and all(
                    {ref_key(t) for h in previous_claims if ref_key(h['source_ref']) == source for t in h['covered_by']} !=
                    {ref_key(t) for h in current_claims if ref_key(h['source_ref']) == source for t in h['covered_by']}
                    for source in {ref_key(h['source_ref']) for h in affected}) and
                    all(any(ref_key(t)[:2] == ref_key(target)[:2] and
                            (not target.get('element_id') or t['element_id'] == target['element_id'])
                            for h in affected for t in h['covered_by']) for target in finding['target_refs']))
                if (finding is None or finding.get('kind', 'defect') != 'defect' or not finding['target_refs'] or payload['result'] != 'pass' or
                        not {ref_key(r) for r in finding['source_refs']} <= {ref_key(r) for r in payload['examined']} or
                        (not changed_coverage and (any((r['artifact_id'], r['revision']) in current for r in finding['target_refs']) or
                         not {r['artifact_id'] for r in finding['target_refs']} <= {r[0] for r in current}))):
                    raise RecordError('Only rechecked L4 defects on changed candidates or coverage can be resolved by this return.')
                finding['resolution'] = {'status': 'resolved', 'evidence_refs': [response_pin]}
        report['handoffs'].append({'request': pin(project, request_path), 'response': response_pin})
        report['pending_request'] = None
        report['unfinished'] = [response['message']] if response['status'] == 'needs_input' else []
        writes[MAP] = render(validate('map', mapping))
        writes[(folder / 'report.yaml').relative_to(project).as_posix()] = render(validate('report', report))
        planned = []
        for location, content in writes.items():
            path = inside(project, location)
            if location.startswith('workspace/artifacts') and path.exists() and path.read_bytes() != content.encode('utf-8'):
                raise RecordError('Candidate revision is already bound to different bytes.')
            planned.append({'location': location, 'before': digest(path.read_bytes()) if path.exists() else None, 'content': content})
        immutable(retained, response_text)
        transaction(project, folder / 'deltas' / (request_path.parent.name + '.apply.yaml'),
                    {'basis': request['input_refs'] + [response_pin], 'writes': planned})
        return {'action': 'response_applied', 'role': role, 'status': response['status']}


class KnowledgeAgent(DocumentationAgent):
    artifact_type = None
    role = 'knowledge'
    instructions = ('pod-definitions/knowledge/README.md', 'pod-definitions/README.md')
    uses_package = False
    task = 'Classify and group only the supplied source portion. Reuse group IDs; preserve mixed content and unresolved questions. Do not write candidates.'

    index = staticmethod(intake)

    def apply_payload(self, project, assignment, report, request, response, mapping, state,
                      payload, processed, scope, handled, writes):
        for proposal in payload['groups']:
            if not proposal['members'] or not {ref_key(r) for r in proposal['members']} <= {ref_key(r) for r in processed}:
                raise RecordError('Group members must come from this processed portion.')
            if not (FRAMEWORK / 'pod-definitions' / proposal['pod'] / 'README.md').is_file() or '/' in proposal['pod'] or '\\' in proposal['pod']:
                raise RecordError('Unknown pod; record uncertain ownership as a finding.')
            group = next((g for g in mapping['groups'] if g['id'] == proposal['group_id']), None)
            if proposal['group_id'] is not None and group is None:
                raise RecordError('Unknown existing group ID.')
            if group is None:
                group = {'id': next_id('GRP-', {g['id'] for g in mapping['groups']}),
                         'subject': proposal['subject'], 'pod': proposal['pod'], 'members': []}
                mapping['groups'].append(group)
            if (group['subject'], group['pod']) != (proposal['subject'], proposal['pod']):
                raise RecordError('Changing existing group ownership requires explicit reconciliation.')
            group['members'].extend(r for r in proposal['members'] if r not in group['members'])
            handled.update(ref_key(r) for r in proposal['members'])
        state['unexamined'] = [r for r in state['unexamined'] if r not in processed]


class RequirementsAgent(DocumentationAgent):
    artifact_type = 'use_case'
    role = 'requirements'
    instructions = ('pod-definitions/requirements/README.md',)
    uses_package = True
    task = 'Select an authorized existing owner/package and project only the supplied portion. Return candidates or explicit gaps. Use new:<label> for new local IDs; reuse existing IDs. Do not approve.'

    check = staticmethod(run_checks)

    def apply_payload(self, project, assignment, report, request, response, mapping, state,
                      payload, processed, scope, handled, writes):
        if self.role == 'requirements':
            choices = payload['context_selection']
            expected = {ref_key(r) for r in request['model_input']['records']['context_candidates']}
            if len({ref_key(c['ref']) for c in choices}) != len(choices) or {ref_key(c['ref']) for c in choices} != expected:
                raise RecordError('Explicit applicability decision required for each offered context version.')
            loaded = {ref_key(d['header']) for d in request['model_input']['dependencies'] if 'header' in d}
            if any(c['applicable'] and ref_key(c['ref']) not in loaded for c in choices):
                raise RecordError('Retrieve applicable Project Context before projecting requirements.')
        prior = {d['header']['artifact_id']: d for d in request['model_input']['candidates']}
        if sum(c['artifact_id'] not in prior for c in payload['candidates']) > assignment['limits']['new_artifacts_per_call']:
            raise RecordError('New candidate count exceeds the assigned per-call limit across packages.')
        proposed = set()
        for candidate in payload['candidates']:
            identity = candidate['artifact_id']
            if identity in proposed or identity not in request['model_input']['headers']:
                raise RecordError('Duplicate or unallocated candidate identity.')
            proposed.add(identity)
            header = deepcopy(request['model_input']['headers'][identity])
            header.update(title=candidate['title'], description=candidate['description'], traceability=candidate['traceability'])
            reserved = {local_id for h, _, d in catalog(project) if h['artifact_id'] == identity
                        for local_id in element_ids(d)}
            kind = header['artifact_type']
            if PRODUCERS.get(kind) != self.role or kind not in candidate:
                raise RecordError('Candidate body does not match the allocated package/owner.')
            document = local_ids({'header': header, kind: candidate[kind]}, prior.get(identity), reserved)
            writes.update(prepare_companions(project, document, prior.get(identity)))
            old = prior.get(identity)
            if old and document[kind] == old[kind] and all(
                    document['header'][key] == old['header'][key] for key in ('title', 'description', 'traceability')):
                document = old
                header = old['header']
            path = inside(project, f'workspace/artifacts/{PACKAGES[kind]}/{identity.lower()}-r{header["revision"]}.yaml')
            text = render(document)
            # L0-L2 run after persistence. Erroneous drafts are retained for evidence/correction, never accepted.
            writes[path.relative_to(project).as_posix()] = text
            output = {'artifact_id': identity, 'revision': header['revision'],
                                      'location': path.relative_to(project).as_posix(), 'digest': digest(text.encode('utf-8')),
                                      'producer': header['producer'], 'updated_at': header['updated_at']}
            if output not in report['outputs']:
                report['outputs'].append(output)
            group_id = request['model_input']['group_id']
            group = next((g for g in mapping['groups'] if g['id'] == group_id), None)
            seen = {ref_key(r) for r in processed}
            for handoff in report['handoffs']:
                prior_request = read(resolve_pin(project, handoff['request']))
                prior_response = read(resolve_pin(project, handoff['response']))
                if (prior_request['role'] == self.role and prior_request['model_input']['group_id'] == group_id
                        and prior_response['status'] == 'completed'):
                    seen.update(ref_key(r) for r in prior_response['payload']['processed'])
            members = {ref_key(r) for r in group['members']} & {ref_key(r) for r in state['analysis_scope']} if group else set()
            # Ask after the assigned group is examined, so a later fragment can supply a missing fact.
            if not members - seen:
                for question in document[kind].get('open_issues', []):
                    if any(f['owner'] == self.role and any(t['artifact_id'] == identity and t.get('element_id') == question['id']
                           for t in f['target_refs']) and f['resolution']['status'] == 'open' for f in report['findings']):
                        continue
                    report['findings'].append({'id': next_id('F-', {f['id'] for f in report['findings']}),
                        'kind': 'source_gap', 'group_id': group_id, 'source_refs': processed,
                        'target_refs': [{'artifact_id': identity, 'revision': header['revision'], 'element_id': question['id']}],
                        'issue': 'Resolve the referenced artifact open issue; its question remains owned by the artifact.',
                        'affected_operations': ['verified_conversion', 'specification_acceptance'], 'owner': self.role,
                        'resolution': {'status': 'open', 'evidence_refs': []}})
            for link in document['header']['traceability']:
                if link.get('relation') == 'derived_from' and {'artifact_id', 'revision'} <= link.keys():
                    reference = {k: link[k] for k in ('artifact_id', 'revision', 'element_id') if k in link}
                    if ref_key(reference) in scope:
                        handled.add(ref_key(reference))


class ProductStrategyAgent(RequirementsAgent):
    role = 'product-strategy'
    artifact_type = 'project_context'
    instructions = ('pod-definitions/product-strategy/README.md',)
    task = 'Select an authorized strategy package: Project Context, Metric, Idea or Project Risk. Preserve claim basis, exact evidence, and unknowns. Keep detailed behavior with Requirements. Use new:<label> for new local IDs. Do not approve or invent priorities.'


class VerifierAgent(DocumentationAgent):
    artifact_type = None
    role = 'verification'
    instructions = ()
    uses_package = True
    task = 'Compare the assigned sources in both directions with the exact candidates under L4. Report defects and source gaps separately in evidence; do not correct or approve.'

    def apply_payload(self, project, assignment, report, request, response, mapping, state,
                      payload, processed, scope, handled, writes):
        expected = {(d['header']['artifact_id'], d['header']['revision']) for d in request['model_input']['candidates']}
        minimum = assignment['acceptance_criteria'].get('architecture')
        criteria = {c['id']: c for c in minimum['requirements']} if minimum else {}
        readiness = payload.get('readiness', [])
        if len({e['criterion'] for e in readiness}) != len(readiness) or any(e['criterion'] not in criteria for e in readiness):
            raise RecordError('L4 readiness must name unique assigned criteria, not invented criteria.')
        documents = {ref_key(d['header'])[:2]: d for d in request['model_input']['candidates'] + request['model_input']['dependencies'] if 'header' in d}
        relevant = {identity for identity, criterion in criteria.items() if criterion['artifact_type'] in {d['header']['artifact_type'] for d in documents.values()}}
        if payload['result'] == 'pass' and not relevant <= {e['criterion'] for e in readiness}:
            raise RecordError('Passing L4 must assess each assigned readiness criterion supported by its candidate/dependency types.')
        for entry in readiness:
            if entry['result'] == 'pass' and not entry['refs']:
                raise RecordError('Readiness pass requires exact supporting candidate refs.')
            for reference in entry['refs']:
                document = documents.get(ref_key(reference)[:2])
                if document is None or document['header']['artifact_type'] != criteria[entry['criterion']]['artifact_type']:
                    raise RecordError('Readiness evidence names an uninspected/wrong-type candidate.')
                if reference.get('element_id') and reference['element_id'] not in set(element_ids(document)):
                    raise RecordError('Readiness evidence names a missing candidate element.')

        has_defect = any(o['kind'] == 'defect' for o in payload['observations'])
        if (payload['result'] == 'error') != has_defect:
            raise RecordError('L4 error requires a defect observation; a reported defect cannot pass.')
        claims = request['model_input']['records'].get('coverage_claims', [])
        claimed_sources = {ref_key(h['source_ref']) for h in claims}
        pending = [f for f in request['model_input']['records']['findings'] if f['resolution']['status'] == 'open']
        pending += payload['observations']
        if payload['result'] == 'pass' and (any(h.get('deferral') or h.get('exclusion') for h in claims) or
                any(f.get('kind') == 'source_gap' and any(ref_key(r) in claimed_sources for r in f['source_refs'])
                    for f in pending)):
            raise RecordError('Unresolved or partial existing coverage cannot pass L4.')
        if {(r['artifact_id'], r['revision']) for r in payload['candidate_refs']} != expected:
            raise RecordError('L4 did not identify the exact candidate set.')
        producers = {d['header']['producer'] for d in request['model_input']['candidates']}
        for handoff in report['handoffs']:
            prior_request, prior_response = read(resolve_pin(project, handoff['request'])), read(resolve_pin(project, handoff['response']))
            if any(produces_target(prior_request, prior_response, target, [h['source_ref']])
                   for h in request['model_input']['records'].get('coverage_claims', []) for target in h['covered_by']):
                producers.add(prior_request['executor']['id'])
        if payload['independence'] == 'independent' and response['executor'] in producers:
            raise RecordError('Producer switching roles is self-review, not independent L4.')
        if {ref_key(r) for r in processed} != scope:
            raise RecordError('Partial L4 must return needs_input; it cannot cover unexamined scope.')
        handled.update(scope)


AGENTS = {agent.role: agent for agent in (KnowledgeAgent(), ProductStrategyAgent(), RequirementsAgent(), VerifierAgent())}
