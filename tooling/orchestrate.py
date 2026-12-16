"""Run documentation agents until reasoning, a decision, missing input, or completion."""

import argparse
from copy import deepcopy
from pathlib import Path
import re
import subprocess
import sys
from functools import lru_cache

from checks_preflight import preflight

from source_intake import MAP, ref_key, excerpt
from trace_catalog import catalog, element_ids, rebuild_projection, coverage_claims, coverage_outputs
from validate_records import (FRAMEWORK, RecordError, digest, inside, load, pin, read,
                              project_lock, render, resolve_pin, save, package_for, package_header, PRODUCERS,
                              immutable, PACKAGES, validate)

from agent_tools import latest_outputs, next_revision, transaction, now, check_coverage
from agents import AGENTS, AgentTask, produces_target
from reasoning import FileReasoning


@lru_cache(maxsize=8)
def package_preflight(package, file_digests):
    # Cache only identical configuration within this process; never run package examples per artifact.
    preflight(package)


def work_paths(project, work_item):
    if not re.fullmatch(r'WI-[0-9]{3,}-[a-z0-9-]+', work_item):
        raise RecordError('Invalid work-item ID.')
    folder = inside(project, 'workspace/work-items/' + work_item)
    return folder, folder / 'description.yaml', folder / 'report.yaml'


def is_correction(request):
    correction = request['model_input']['correction']
    return correction is not None and 'context_request' not in correction


def empty_report(work_item):
    return {'work_item': work_item, 'outputs': [], 'checks': [], 'findings': [], 'unfinished': [],
            'decision_refs': [], 'handoffs': [], 'pending_request': None, 'cancelled_requests': [], 'gate_requirements': []}


def deferred_work(project):
    """Derive the project backlog from existing reports/maps; never feed it all to reasoning."""
    project = Path(project)
    mapping = load('map', project / MAP) if (project / MAP).exists() else {'work_items': []}
    assignments = [load('assignment', p) for p in sorted((project / 'workspace/work-items').glob('*/description.yaml'))]
    entries, linked, tracked = [], set(), set()
    for path in sorted((project / 'workspace/work-items').glob('*/report.yaml')):
        report = load('report', path)
        for finding in report['findings']:
            if finding.get('kind') != 'deferred_work':
                continue
            key = (report['work_item'], finding['id'])
            linked.add('/'.join(key))
            tracked.update((key[0], ref_key(r), finding['issue']) for r in finding['source_refs'])
            if finding['resolution']['status'] != 'open':
                try:
                    if not finding['resolution']['evidence_refs']:
                        raise RecordError('Missing closure evidence.')
                    for reference in finding['resolution']['evidence_refs']:
                        resolve_pin(project, reference)
                except (OSError, ValueError) as exc:
                    raise RecordError('Invalid closure evidence for ' + '/'.join(key) + '; reconcile explicitly: ' + str(exc)) from exc
                continue
            entries.append({'work_item': key[0], 'finding_id': key[1], 'owner': finding['owner'],
                            'source_refs': finding['source_refs'], 'reason': finding['issue'],
                            'continuations': [a['work_item'] for a in assignments if
                                {'work_item': key[0], 'finding_id': key[1]} in a.get('resumes_deferrals', [])]})
    # Old records must remain visible even before their lifecycle has been reconciled.
    for state in mapping['work_items']:
        for handling in state['handling']:
            if (handling.get('deferral') and not set(handling.get('finding_refs', [])) & linked and
                    (state['work_item'], ref_key(handling['source_ref']),
                     handling['deferral']['reason'] + ' Revisit: ' + handling['deferral']['revisit']) not in tracked):
                entry = {'work_item': state['work_item'], 'finding_id': None, 'owner': None,
                         'source_refs': [handling['source_ref']], 'reason': handling['deferral']['reason'],
                         'revisit': handling['deferral']['revisit'], 'continuations': [],
                         'required_action': 'Reconcile this legacy deferral with a deferred_work finding.'}
                if not any(e['work_item'] == entry['work_item'] and e['source_refs'] == entry['source_refs'] for e in entries):
                    entries.append(entry)
    return entries


def continuation_findings(project, assignment, mapping=None):
    """Explicit links authorize consideration, not closure or scope expansion."""
    result, needed_sources = [], set()
    for link in assignment.get('resumes_deferrals', []):
        if link['work_item'] == assignment['work_item']:
            raise RecordError('A deferral continuation requires a separate authorized work item.')
        _, _, path = work_paths(project, link['work_item'])
        report = load('report', path)
        matches = [f for f in report['findings'] if f['id'] == link['finding_id'] and f.get('kind') == 'deferred_work']
        if len(matches) != 1 or not matches[0]['source_refs']:
            raise RecordError('Continuation must identify an existing deferred_work finding with exact source refs.')
        finding = matches[0]
        if finding['resolution']['status'] == 'resolved':
            _, own_assignment, _ = work_paths(project, assignment['work_item'])
            if pin(project, own_assignment) not in finding['resolution']['evidence_refs']:
                raise RecordError('Deferred work was already resolved by another assignment.')
        source_map = mapping or load('map', project / MAP)
        assigned = {(s['location'], s['digest']) for s in assignment['scope']['sources']}
        for ref in finding['source_refs']:
            excerpt(project, source_map, ref)
            source = next(s for s in source_map['sources'] if ref_key(s)[:2] == ref_key(ref)[:2])
            needed_sources.add((source.get('origin'), source['digest']))
            if (source.get('origin'), source['digest']) not in assigned:
                raise RecordError('Continuation source/version is outside its authorized source scope.')
        if mapping is not None:
            state = next(w for w in mapping['work_items'] if w['work_item'] == assignment['work_item'])
            if not {ref_key(r) for r in finding['source_refs']} <= {ref_key(r) for r in state['analysis_scope']}:
                raise RecordError('Continuation does not include the exact deferred fragments.')
        result.append((path, report, finding))
    if result and needed_sources != {(s['location'], s['digest']) for s in assignment['scope']['sources']}:
        raise RecordError('A continuation processes linked deferred fragments only; assign other source work separately.')
    return result


def settle_deferrals(project, work_item, result):
    """Close only explicitly linked work after a complete, independently reviewed conversion."""
    folder, assignment_path, report_path = work_paths(project, work_item)
    assignment = load('assignment', assignment_path)
    if not assignment.get('resumes_deferrals'):
        return []
    if result.get('action') != 'completed' or result.get('limitations') or result.get('l4') != 'required':
        return []
    mapping = load('map', project / MAP)
    origins = continuation_findings(project, assignment, mapping)
    report = load('report', report_path)
    checks = [c for c in report['checks'] if c['check'] == 'L4' and c['result'] == 'pass']
    inspected, proof = set(), [pin(project, assignment_path)]
    for check in checks:
        try:
            for reference in check['input_refs']:
                resolve_pin(project, reference)
        except (OSError, ValueError):
            continue  # Historical passes on changed inputs cannot close current work.
        for evidence in check['evidence_refs']:
            response = read(resolve_pin(project, evidence))
            if response['payload']['independence'] == 'independent':
                inspected.update(ref_key(r) for r in response['payload']['examined'])
                proof.append(evidence)
    represented = set()
    for output in latest_outputs(report):
        document = read(resolve_pin(project, {'root': 'project', **{k: output[k] for k in ('location', 'digest')}}))
        represented.update(ref_key(r) for r in document['header']['traceability']
                           if r['relation'] == 'derived_from' and r.get('element_id'))
    represented.update(ref_key(h['source_ref']) for h in coverage_claims(mapping, work_item))
    for _, _, finding in origins:
        if not {ref_key(r) for r in finding['source_refs']} <= inspected & represented:
            raise RecordError('Continuation lacks verified representation of the exact deferred fragments.')
    for check in report['checks']:
        if check['result'] == 'pass':
            proof.extend(r for r in check['evidence_refs'] if r not in proof)
    proof.extend(r for r in (pin(project, inside(project, o['location'])) for o in latest_outputs(report)) if r not in proof)
    closed = []
    # One atomic report write per origin. Repeating after an interruption is idempotent.
    for path in sorted({p for p, _, _ in origins}):
        original = load('report', path)
        ids = {f['id'] for p, _, f in origins if p == path}
        for finding in original['findings']:
            if finding['id'] in ids and finding['resolution']['status'] == 'open':
                finding['resolution'] = {'status': 'resolved', 'evidence_refs': proof}
                closed.append(original['work_item'] + '/' + finding['id'])
        save(path, original, 'report')
    return closed


def collect_configuration(project, work_item):
    folder, assignment_path, report_path = work_paths(project, work_item)
    config = load('project', project / 'project.yaml')
    assignment = load('assignment', assignment_path)
    if assignment['work_item'] != work_item:
        raise RecordError('Assignment ID differs from its folder.')
    policy_path = resolve_pin(project, config['policies'])
    policy = load('policy', policy_path)
    known_gates = {'risk:R2:spec', 'risk:R3:spec', 'spec:PO', 'r0_audit'} | {
        'forced:' + t for t in ('scope_change', 'first_of_kind', 'new_external', 'critical', 'incident', 'reviewed_change')}
    extra_ids = [g['id'] for g in policy['extra_gates']]
    if len(set(extra_ids)) != len(extra_ids) or set(extra_ids) & known_gates:
        raise RecordError('Duplicate/reserved extra gate identity.')
    if not set(policy['stage3_gates']) <= known_gates | set(extra_ids):
        raise RecordError('Unknown Stage 3 gate; policy cannot be silently ignored.')
    if 'reviewed_change' in assignment['triggers']:
        raise RecordError('Changed reviewed content needs its original reviewer set; automatic reconstruction is not implemented.')
    authority = {}
    for reference in config['authority_refs']:
        for human in load('authority', resolve_pin(project, reference))['humans']:
            if human['id'] in authority:
                raise RecordError('Ambiguous human authority: ' + human['id'])
            authority[human['id']] = set(human['roles'])
    register = load('risk_register', resolve_pin(project, assignment['risk_ref']))
    if register['product'] != config['product']:
        raise RecordError('Risk register belongs to another product.')
    decisions = [d for d in register['decisions'] if d['work_item'] == work_item]
    if not decisions or decisions[-1]['id'] != assignment['risk_decision']:
        raise RecordError('Initial/latest risk decision is missing or stale.')
    previous = None
    for decision in decisions:
        if decision['from_class'] != previous:
            raise RecordError('Broken risk classification history.')
        if previous and decision['to_class'] < previous:
            if decision['raised_by'] != 'human' or 'RO' not in authority.get(decision['approved_by'], set()):
                raise RecordError('Risk lowering requires a named human with RO authority.')
        previous = decision['to_class']
    risk = previous
    assessment = decisions[-1]
    if ('critical' in assignment['triggers']) != assessment['critical']:
        raise RecordError('Critical trigger must match the current risk assessment.')
    if 'first_of_kind' in assignment['triggers'] and assessment['likelihood'] != 'high':
        raise RecordError('First-of-kind work requires high likelihood in the current risk assessment.')
    if not {'index', 'propose'} <= set(assignment['permitted_actions']):
        raise RecordError('This route requires explicit index and propose permissions.')
    minimum = assignment['acceptance_criteria'].get('architecture')
    if minimum:
        requirements = minimum['requirements']
        if assignment['operation'] != 'specification_acceptance':
            raise RecordError('Architecture handoff requires specification_acceptance.')
        if {c['subject'] for c in requirements} != {'context', 'behavior', 'constraints'} or len({c['id'] for c in requirements}) != len(requirements):
            raise RecordError('Architecture minimum needs unique criteria covering context, behavior and constraints.')
        allowed_types = {'context': {'project_context'}, 'behavior': {'use_case', 'scoped_specification'},
                         'constraints': {'project_context', 'scoped_specification'}}
        if any(c['artifact_type'] not in allowed_types[c['subject']] for c in requirements):
            raise RecordError('Architecture criterion type does not match its subject.')
        if not {c['artifact_type'] for c in requirements} <= {p['artifact_type'] for p in assignment['packages']}:
            raise RecordError('Architecture minimum names an unauthorized package.')
    if not assignment['packages']:
        raise RecordError('No available package is authorized.')
    for allowed in assignment['packages']:
        kind = allowed['artifact_type']
        header = package_header(kind)
        if allowed['template_version'] != header['template_version']:
            raise RecordError('The assigned package version is not available; do not dispatch reasoning.')
        if not assignment['executors'].get(PRODUCERS[kind]):
            raise RecordError('No assigned executor for authorized package: ' + kind)
        package = package_for(kind)
        package_preflight(str(package), tuple(digest((package / name).read_bytes())
                                             for name in ('schema.json', 'checks-schema.json', 'checks.yaml', 'template.yaml'))
                          + (digest((FRAMEWORK / 'schemas/business-logic.schema.json').read_bytes()),))
    if not any(e and e['kind'] == 'test' for e in assignment['executors'].values()):
        baseline = assignment['baseline']
        repository = Path(baseline['repository'])
        if not repository.is_dir() or not re.fullmatch(r'[0-9a-fA-F]{40,64}', baseline['commit']):
            raise RecordError('A real run requires an existing local Git repository and exact baseline commit.')
        result = subprocess.run(['git', '-C', str(repository), 'cat-file', '-t', baseline['commit']],
                                text=True, capture_output=True, timeout=10)
        if result.returncode or result.stdout.strip() != 'commit':
            raise RecordError('Recorded baseline commit cannot be resolved locally.')
    references = [pin(project, project / 'project.yaml'), pin(project, assignment_path),
                  config['policies'], assignment['risk_ref'], *config['authority_refs'],
                  *assignment['scope']['context_refs']]
    references.extend(pin(FRAMEWORK, FRAMEWORK / name, 'framework') for name in (
        'methodology/gates.md', 'risk-model/risk-model.md', 'risk-model/scoring/matrix.md',
        'tooling/orchestrate.py', 'tooling/validate_records.py', 'schemas/records.schema.json'))
    for reference in references:
        resolve_pin(project, reference)
    readonly = assignment['scope'].get('artifact_refs', [])
    editable = assignment['scope'].get('editable_artifact_refs', [])
    if {r['artifact_id'] for r in readonly} & {r['artifact_id'] for r in editable}:
        raise RecordError('An artifact cannot be both an editable owner and a read-only dependency.')
    if len({r['artifact_id'] for r in editable}) != len(editable) or any(r.get('element_id') for r in editable):
        raise RecordError('Editable owners require one exact whole-artifact revision each.')
    for reference in readonly + editable:
        matches = [(h, p, d) for h, p, d in catalog(project) if (h['artifact_id'], h['revision']) == ref_key(reference)[:2]]
        if len(matches) != 1:
            raise RecordError('Explicit canonical dependency is missing or ambiguous: ' + str(reference))
        header, path, document = matches[0]
        if header.get('product') != config['product']:
            raise RecordError('Explicit canonical dependency belongs to another product.')
        if reference.get('element_id') and reference['element_id'] not in set(element_ids(document)):
            raise RecordError('Explicit canonical dependency has no such element.')
        if reference in editable:
            if header['artifact_type'] not in {p['artifact_type'] for p in assignment['packages']}:
                raise RecordError('Editable owner package is not authorized.')
            versions = [h['revision'] for h, _, _ in catalog(project) if h['artifact_id'] == header['artifact_id']]
            if not all(v.isdigit() for v in versions):
                raise RecordError('Nonnumeric editable revision requires an explicit owner versioning rule.')
            if any(header[k] != v for k, v in package_header(header['artifact_type']).items()):
                raise RecordError('Editable owner requires explicit migration to the authorized package version.')
            if int(header['revision']) != max(map(int, versions)):
                # Once this work item has produced a next revision, its original edit basis stays pinned.
                prior_report = load('report', report_path) if report_path.exists() else {}
                if not any(o['artifact_id'] == header['artifact_id'] and o['revision'] == str(max(map(int, versions)))
                           for o in prior_report.get('outputs', [])):
                    raise RecordError('Editable owner is not the latest retained revision.')
        references.append(pin(project, matches[0][1]))
    report = load('report', report_path) if report_path.exists() else empty_report(work_item)
    if report['work_item'] != work_item:
        raise RecordError('Report belongs to another work item.')
    continuation_findings(project, assignment)
    return folder, config, assignment, policy, authority, risk, references, report


def required_gates(config, assignment, policy, risk, boundary):
    gates = []
    if boundary == 'intake':
        for trigger in assignment['triggers']:
            roles = {'scope_change': ['TR'], 'first_of_kind': ['TR'], 'new_external': ['TR'],
                     'critical': ['PO', 'TR', 'RO', 'RA', 'security'], 'incident': ['RO'],
                     'reviewed_change': ['TR']}[trigger]
            if trigger == 'new_external' and risk == 'R3':
                roles = ['TR', 'RO']
            gates.append({'id': 'forced:' + trigger, 'boundary': boundary, 'roles': roles})
    if boundary == 'spec' and assignment['operation'] == 'specification_acceptance':
        if risk in ('R0', 'R1'):
            gates.append({'id': 'spec:PO', 'boundary': boundary, 'roles': ['PO']})
        elif risk == 'R2':
            gates.append({'id': 'risk:R2:spec', 'boundary': boundary, 'roles': ['PO', 'TR', 'RO']})
        elif risk == 'R3':
            gates.append({'id': 'risk:R3:spec', 'boundary': boundary,
                          'roles': ['PO', 'TR', 'RO', 'RA', 'security']})
    audit = policy['r0_audit']
    if risk == 'R0' and audit['selected'] and audit['boundary'] == boundary:
        gates.append({'id': 'r0_audit', 'boundary': boundary, 'roles': ['TR']})
    gates.extend(g for g in policy['extra_gates'] if g['boundary'] == boundary)
    mode = config['adoption_mode']
    for gate in gates:
        gate['enforced'] = mode in ('greenfield', 'brownfield-4') or (
            mode == 'brownfield-3' and gate['id'] in policy['stage3_gates'])
    return gates


def gate_check(project, folder, config, assignment, policy, authority, risk, references, report, boundary, *, question=None, review=None):
    gates = required_gates(config, assignment, policy, risk, boundary) if question is None else [
        {'id': 'resolution:' + question['id'], 'boundary': boundary,
         'roles': ['PO'], 'enforced': True}]
    if review is not None:
        gates = [{'id': 'review:' + review['scope'][0]['artifact_id'] + ':' + review['scope'][0]['revision'] + ':' + review['check'],
                  'boundary': boundary, 'roles': ['PO'], 'enforced': True}]
    if not gates:
        report['gate_requirements'] = [g for g in report['gate_requirements'] if g['boundary'] != boundary or g['id'].startswith(('resolution:', 'review:'))]
        return [], []
    retained = retain_inputs(project, folder, references)
    basis = {'operation': assignment['operation'], 'boundary': boundary,
             'configuration': [r['retained'] for r in retained], 'configuration_sources': retained,
             'sources': assignment['scope']['sources'],
             'outputs': latest_outputs(report) if boundary != 'intake' else []}
    if review is not None:
        basis['review'] = review
    if question is not None:
        basis['question'] = {k: v for k, v in question.items() if k != 'resolution'}
    if boundary == 'spec' and report.get('approval_candidates'):
        basis['approval_candidates'] = report['approval_candidates']
    if boundary != 'intake':
        basis['dependencies'] = [pin(project, p) for _, p, _ in catalog(project)]
        if (project / MAP).exists():
            basis['source_map'] = pin(project, project / MAP)
    basis_digest = digest(render(basis).encode('utf-8'))
    path = folder / 'decisions-gates.yaml'
    decisions = load('decisions', path)['decisions'] if path.exists() else []
    seen = set()
    for decision in decisions:
        if decision['id'] in seen:
            raise RecordError('Duplicate decision ID.')
        seen.add(decision['id'])
    missing, accepted = [], []
    for gate in gates:
        gate['basis_digest'] = basis_digest
        gate['basis'] = basis
        if not gate['enforced']:
            continue
        for role in gate['roles']:
            reviewer = policy['reviewers'].get(role)
            if not reviewer or role not in authority.get(reviewer, set()) or reviewer == assignment['author']:
                missing.append(gate['id'] + ': missing independent authorized reviewer for ' + role)
                continue
            matches = [d for d in decisions if gate['id'] in (d['gate'] if isinstance(d['gate'], list) else [d['gate']]) and d['role'] == role
                       and d['reviewer'] == reviewer and d['basis_digest'] == basis_digest
                       and d['operation'] == assignment['operation'] and d['boundary'] == boundary]
            if not matches:
                missing.append(gate['id'] + ': decision required from ' + reviewer)
                continue
            matches.sort(key=lambda d: d['decided_at'])
            decision = matches[-1]
            if len(matches) > 1 and matches[-2]['decided_at'] == decision['decided_at']:
                missing.append(gate['id'] + ': conflicting simultaneous decisions')
            elif decision['outcome'] != 'approve' or decision['conditions']:
                missing.append(gate['id'] + ': ' + decision['outcome'] + '; unresolved conditions/changes')
            else:
                for evidence in decision['evidence_refs']:
                    resolve_pin(project, evidence)
                accepted.append(decision['id'])
    report['decision_refs'] = sorted(set(report['decision_refs'] + accepted))
    gate_ids = {g['id'] for g in gates}
    report['gate_requirements'] = [g for g in report['gate_requirements'] if g['id'] not in gate_ids and
                                  (question is not None or review is not None or g['id'].startswith(('resolution:', 'review:')) or g['boundary'] != boundary)] + gates
    return gates, missing


def history(project, report):
    result = []
    for handoff in report['handoffs']:
        request = load('request', resolve_pin(project, handoff['request']))
        response = load('response', resolve_pin(project, handoff['response']))
        if 'reasoning_ref' in response:
            resolve_pin(project, response['reasoning_ref'])
        result.append((request, response))
    return result


def resolution_context(project, folder, assignment, report, finding, gates):
    """The signed answer is source evidence, not an instruction to bypass checks."""
    decisions = load('decisions', folder / 'decisions-gates.yaml')['decisions']
    gate = gates[0]
    matches = [d for d in decisions if d['id'] in report['decision_refs'] and d['basis_digest'] == gate['basis_digest']
               and gate['id'] in (d['gate'] if isinstance(d['gate'], list) else [d['gate']])
               and d['role'] in gate['roles'] and d['outcome'] == 'approve' and not d['conditions']
               and d['operation'] == assignment['operation'] and d['boundary'] == gate['boundary']]
    decision = max(matches, key=lambda d: d['decided_at'])
    return {'finding_id': finding['id'], 'ref': {'artifact_id': assignment['work_item'] + '.' + decision['id'],
            'revision': digest(render(decision).encode('utf-8'))}, 'decision': decision}


def prepare_approval(project, folder, policy, report):
    """Prepare exact reviewed bytes outside canonical artifacts; publish only after gates."""
    approver = policy['reviewers'].get('PO')
    if not approver:
        raise RecordError('Specification acceptance needs a named PO reviewer.')
    drafts = latest_outputs(report)
    existing = report.get('approval_candidates', [])
    documents = [read(inside(project, o['location'])) for o in drafts]
    # Reuse a prepared set only while all body/header inputs and intended reviewer still match.
    if len(existing) == len(drafts):
        staged = [read(resolve_pin(project, {'root': 'project', **{k: o[k] for k in ('location', 'digest')}})) for o in existing]
        revisions = {(d['header']['artifact_id'], d['header']['revision']): a['header']['revision']
                     for d, a in zip(documents, staged)}
        if all(approval_document(d, a['header']['revision'], a['header']['updated_at'], approver, revisions) == a
               for d, a in zip(documents, staged)):
            return existing
    revisions = {}
    for document in documents:
        h = document['header']
        revisions[(h['artifact_id'], h['revision'])] = next_revision(project, h['artifact_id'])
    outputs = []
    for draft, document in zip(drafts, documents):
        h = document['header']
        revision = revisions[(h['artifact_id'], h['revision'])]
        candidate = approval_document(document, revision, now()[:10], approver, revisions)
        path = folder / 'deltas' / f'approval-{h["artifact_id"].lower()}-r{revision}.yaml'
        text = render(candidate)
        immutable(path, text)
        outputs.append({**draft, 'revision': revision, 'location': path.relative_to(project).as_posix(),
                        'digest': digest(text.encode('utf-8')), 'updated_at': candidate['header']['updated_at']})
    report['approval_candidates'] = outputs
    save(folder / 'report.yaml', report, 'report')
    return outputs


def approval_document(document, revision, date, approver, revisions):
    result = deepcopy(document)
    result['header'].update(status='approved', approver=approver, revision=revision, updated_at=date)
    for link in result['header']['traceability']:
        target = (link['artifact_id'], link['revision'])
        if target in revisions:
            link['revision'] = revisions[target]
    return result


def publish_approval(project, folder, assignment, references, report):
    staged = report['approval_candidates']
    outputs, writes = [], []
    for output in staged:
        path = inside(project, output['location'])
        document = read(path)
        content = path.read_text(encoding='utf-8')
        if digest(content.encode('utf-8')) != output['digest']:
            raise RecordError('Approval candidate changed before publication.')
        h = document['header']
        location = f'workspace/artifacts/{PACKAGES[h["artifact_type"]]}/{h["artifact_id"].lower()}-r{h["revision"]}.yaml'
        if inside(project, location).exists():
            raise RecordError('Approval revision already exists outside this publication.')
        outputs.append({**output, 'location': location})
        writes.append({'location': location, 'before': None, 'content': content})
    decisions = pin(project, folder / 'decisions-gates.yaml')
    basis = references + [decisions] + [pin(project, inside(project, o['location'])) for o in staged]
    # Retain exact evidence and source/dependency versions used to accept this set.
    evidence = [r for c in report['checks'] for r in c['evidence_refs']]
    linked = {ref_key(r)[:2] for o in staged for r in read(inside(project, o['location']))['header']['traceability']}
    linked.update(ref_key(r)[:2] for r in assignment['scope'].get('artifact_refs', []))
    linked.update(ref_key(t)[:2] for h in coverage_claims(load('map', project / MAP), assignment['work_item'])
                  for t in h['covered_by'])
    dependencies = [pin(project, p) for h, p, _ in catalog(project) if (h['artifact_id'], h['revision']) in linked]
    from business_logic import representations, companion_bytes
    for owner_path in [inside(project, o['location']) for o in staged] + [inside(project, r['location']) for r in dependencies]:
        owner = read(owner_path)
        for entry, block in representations(owner):
            if block.get('format') == 'dmn/1.1-table':
                companion, _ = companion_bytes(owner_path, owner, entry, block)
                reference = pin(project, companion)
                if reference not in dependencies:
                    dependencies.append(reference)
                if reference not in basis:
                    basis.append(reference)
    mapping = load('map', project / MAP)
    dependencies += [pin(project, inside(project, s['location'])) for s in mapping['sources']
                     if s['digest'] and (s['artifact_id'], s['revision']) in linked]
    active_reviews = {identity for r in report.get('review_resolutions', []) for identity in r['decision_refs']}
    decision_data = load('decisions', folder / 'decisions-gates.yaml')['decisions']
    active = [d['id'] for d in decision_data if d['id'] in report['decision_refs'] and any(
        g['basis_digest'] == d['basis_digest'] and g['id'] in (d['gate'] if isinstance(d['gate'], list) else [d['gate']])
        and (not g['id'].startswith('review:') or d['id'] in active_reviews) for g in report['gate_requirements'])]
    report['accepted'] = {'outputs': outputs, 'decision_refs': active,
                          'basis_refs': basis, 'dependencies': dependencies, 'evidence_refs': evidence,
                          'retained_inputs': retain_inputs(project, folder, basis),
                          'content_commit': report['content_commit']}
    report['outputs'].extend(o for o in outputs if o not in report['outputs'])
    report_path = folder / 'report.yaml'
    writes.append({'location': report_path.relative_to(project).as_posix(),
                   'before': digest(report_path.read_bytes()), 'content': render(report)})
    transaction(project, folder / 'deltas' / 'CRP-acceptance.apply.yaml', {'basis': basis, 'writes': writes})


def retain_inputs(project, folder, references):
    """Keep exact historical configuration bytes without weakening live pin checks."""
    result = []
    for reference in references:
        source = resolve_pin(project, reference)
        location = folder / 'deltas' / ('basis-' + reference['digest'][7:] + '.txt')
        # Inputs are text records/code; preserve their bytes, including newline encoding.
        data = source.read_bytes()
        location.parent.mkdir(parents=True, exist_ok=True)
        if location.exists():
            if location.read_bytes() != data:
                raise RecordError('Retained basis collision.')
        else:
            with location.open('xb') as stream:
                stream.write(data)
        result.append({'source': reference, 'retained': pin(project, location)})
    return result


def pending_reviews(project, report, outputs):
    wanted = {(o['artifact_id'], o['revision']) for o in outputs}
    latest = {}
    for entry in report['checks']:
        if not {ref_key(r)[:2] for r in entry['scope']} <= wanted:
            continue
        latest[(entry['check'], render(entry['scope']))] = entry
    reviews = []
    for entry in latest.values():
        if entry['check'] == 'L0-L2':
            evidence = read(resolve_pin(project, entry['evidence_refs'][0]))
            for check in evidence['checks']:
                if check['result'] == 'review':
                    reviews.append({'check': check['check'], 'scope': entry['scope'], 'evidence_refs': entry['evidence_refs']})
        elif entry['result'] == 'review':
            reviews.append({'check': entry['check'], 'scope': entry['scope'], 'evidence_refs': entry['evidence_refs']})
    return reviews


def validate_current_acceptance(project, report):
    """Historical evidence survives appends; applicable policy, risk and revocation still matter."""
    accepted = report['accepted']
    retained = accepted.get('retained_inputs', [])
    def historic(location):
        match = next((r for r in retained if r['source']['root'] == 'project' and r['source']['location'] == location), None)
        if match is None:
            raise RecordError('Accepted result lacks retained basis: ' + location)
        return read(resolve_pin(project, match['retained']))
    folder = inside(project, 'workspace/work-items/' + report['work_item'])
    assignment = historic((folder / 'description.yaml').relative_to(project).as_posix())
    if read(folder / 'description.yaml') != assignment:
        raise RecordError('Accepted assignment changed; explicit reassessment required.')
    old_config = historic('project.yaml')
    config = load('project', project / 'project.yaml')
    if (config['product'], config['adoption_mode']) != (old_config['product'], old_config['adoption_mode']):
        raise RecordError('Accepted project scope/adoption policy changed.')
    policy = load('policy', resolve_pin(project, config['policies']))
    if policy != historic(old_config['policies']['location']):
        raise RecordError('Applicable acceptance policy changed; reassessment required.')
    authority = {}
    for ref in config['authority_refs']:
        for human in load('authority', resolve_pin(project, ref))['humans']:
            if human['id'] in authority:
                raise RecordError('Ambiguous human authority: ' + human['id'])
            authority[human['id']] = set(human['roles'])
    risk_location = assignment['risk_ref']['location']
    old_risk = historic(risk_location)
    current_risk = load('risk_register', inside(project, risk_location))
    def relevant(register):
        # Per-work-item decisions/escalations; global risk entries/tolerances remain applicable.
        return {k: ([r for r in v if r.get('work_item', report['work_item']) == report['work_item']] if isinstance(v, list) else v)
                for k, v in register.items()}
    if relevant(old_risk) != relevant(current_risk):
        raise RecordError('Applicable risk assessment changed; reassessment required.')
    path = folder / 'decisions-gates.yaml'
    original = historic(path.relative_to(project).as_posix())['decisions']
    current = load('decisions', path)['decisions']
    for identity in accepted['decision_refs']:
        old = next(d for d in original if d['id'] == identity)
        if old not in current or old['role'] not in authority.get(old['reviewer'], []):
            raise RecordError('Accepted decision changed or reviewer authority was revoked.')
        gates = old['gate'] if isinstance(old['gate'], list) else [old['gate']]
        if any(d['id'] != old['id'] and d['basis_digest'] == old['basis_digest'] and d['role'] == old['role']
               and d['reviewer'] == old['reviewer'] and d['decided_at'] >= old['decided_at']
               and set(gates) & set(d['gate'] if isinstance(d['gate'], list) else [d['gate']])
               and (d['outcome'] != 'approve' or d['conditions']) for d in current):
            raise RecordError('Accepted decision was revoked or conditioned.')


def verify_content_commit(project, content):
    validate('content_commit', content)
    repository = Path(content['repository']).resolve()
    for item in content['files']:
        inside(repository, item['path'])
        result = subprocess.run(['git', '-C', str(repository), 'show', content['commit'] + ':' + item['path']],
                                capture_output=True, timeout=10)
        if result.returncode or digest(result.stdout) != item['digest']:
            raise RecordError('Content commit does not contain the exact reviewed bytes: ' + item['path'])


def validate_content_set(project, report, content):
    verify_content_commit(project, content)
    repository = Path(content['repository']).resolve()
    expected = reviewed_content_files(project, report, repository)
    if content['files'] != expected:
        raise RecordError('Content commit is for another candidate set; record the current staged revisions.')


def reviewed_content_files(project, report, repository):
    from business_logic import representations, companion_bytes
    result = []
    for output in report['approval_candidates']:
        path = inside(project, output['location'])
        result.append({'path': path.relative_to(repository).as_posix(), 'digest': output['digest']})
        document = read(path)
        for entry, block in representations(document):
            if block.get('format') == 'dmn/1.1-table':
                companion, data = companion_bytes(path, document, entry, block)
                item = {'path': companion.relative_to(repository).as_posix(), 'digest': digest(data)}
                if item not in result:
                    result.append(item)
    return result


def register_content_commit(project, work_item, repository, commit):
    folder, _, report_path = work_paths(project, work_item)
    report = load('report', report_path)
    if report.get('accepted') or not report.get('approval_candidates'):
        raise RecordError('Record a content commit only for a pending staged approval set.')
    repository = Path(repository).resolve()
    result = subprocess.run(['git', '-C', str(repository), 'rev-parse', '--verify', '--end-of-options', commit + '^{commit}'],
                            capture_output=True, text=True, timeout=10)
    if result.returncode:
        raise RecordError('Content commit cannot be resolved.')
    repository = Path(subprocess.check_output(['git', '-C', str(repository), 'rev-parse', '--show-toplevel'], text=True, timeout=10).strip()).resolve()
    content = {'repository': str(repository), 'commit': result.stdout.strip(),
               'files': reviewed_content_files(project, report, repository)}
    validate_content_set(project, report, content)
    report['content_commit'] = content
    save(report_path, report, 'report')
    return content


def minimum_requested(assignment):
    return assignment['acceptance_criteria'].get('architecture')


def authorized_claim(document, element_id):
    body = document[document['header']['artifact_type']]
    default = body.get('basis')
    def elements(value):
        if isinstance(value, dict):
            yield value
            for child in value.values():
                yield from elements(child)
        elif isinstance(value, list):
            for child in value:
                yield from elements(child)
    target = next((e for e in elements(body) if e.get('id') == element_id), None) if element_id else body
    from business_logic import representations
    for owner, block in representations(document):
        if any(b['id'] == element_id for b in block.get('bindings', [])):
            target = owner
    if target is None:
        return False
    bases = [e['basis'] for e in elements(target) if 'basis' in e]
    if not bases:
        bases = [default]
    return all(b == 'decision' for b in bases)


def architecture_readiness(project, assignment, report, previous, outputs):
    minimum = minimum_requested(assignment)
    current = {ref_key(o)[:2]: read(inside(project, o['location'])) for o in outputs}
    supporting = dict(current)
    for request, response in previous:
        if request['role'] == 'verification' and response['status'] == 'completed' and {ref_key(r)[:2] for r in response['payload']['candidate_refs']} <= current.keys():
            supporting.update({ref_key(d['header'])[:2]: d for d in request['model_input']['dependencies'] if 'header' in d})
    criteria, blockers = [], []
    for requirement in minimum['requirements']:
        entries = []
        for request, response in previous:
            if request['role'] != 'verification' or response['status'] != 'completed' or response['payload']['result'] != 'pass':
                continue
            if not {ref_key(r)[:2] for r in response['payload']['candidate_refs']} <= current.keys():
                continue
            entries.extend(e for e in response['payload'].get('readiness', []) if e['criterion'] == requirement['id'])
        valid = [e for e in entries if e['result'] == 'pass' and e['refs'] and all(
            ref_key(r)[:2] in supporting and supporting[ref_key(r)[:2]]['header']['artifact_type'] == requirement['artifact_type']
            and (not r.get('element_id') or r['element_id'] in set(element_ids(supporting[ref_key(r)[:2]])))
            and (requirement['subject'] == 'context' or authorized_claim(supporting[ref_key(r)[:2]], r.get('element_id'))) for r in e['refs'])]
        if not valid or any(e['result'] != 'pass' for e in entries):
            blockers.append('Architecture criterion not established: ' + requirement['id'])
        criteria.extend(entries)
    return {'target': 'architecture', 'status': 'blocked' if blockers else 'ready', 'criteria': criteria, 'blockers': blockers}


def accepted_result(project, report, _active=None):
    active = set() if _active is None else set(_active)
    if report['work_item'] in active:
        raise RecordError('Cyclic acceptance dependency; explicit reconciliation required.')
    active.add(report['work_item'])
    accepted = report['accepted']
    retained = accepted.get('retained_inputs', [])
    for ref in accepted['basis_refs']:
        archived = next((r['retained'] for r in retained if r['source'] == ref), ref)
        resolve_pin(project, archived)
    for ref in accepted['dependencies'] + accepted['evidence_refs']:
        resolve_pin(project, ref)
    validate_current_acceptance(project, report)
    verify_content_commit(project, accepted['content_commit'])
    for output in accepted['outputs']:
        resolve_pin(project, {'root': 'project', **{k: output[k] for k in ('location', 'digest')}})
    owned = {ref_key(o)[:2] for o in accepted['outputs']}
    required = {ref_key(read(resolve_pin(project, ref))['header'])[:2] for ref in accepted['dependencies']
                if ref['root'] == 'project' and ref['location'].startswith('workspace/artifacts/') and ref['location'].endswith('.yaml')} - owned
    if required:
        reports = [load('report', path) for path in (project / 'workspace/work-items').glob('*/report.yaml')]
        for target in sorted(required):
            matches = [r for r in reports if target in {ref_key(o)[:2] for o in r.get('accepted', {}).get('outputs', [])}]
            if len(matches) != 1:
                raise RecordError('Dependency acceptance is missing or ambiguous: ' + str(target))
            accepted_result(project, matches[0], active)
    return {'action': 'completed', 'outcome': 'specification_acceptance', 'outputs': accepted['outputs'],
            'decision_refs': accepted['decision_refs'], 'limitations': report['unfinished'], 'execution_mode': 'agent_runtime',
            'l4': 'required', 'readiness': report.get('readiness')}


def require_accepted_dependencies(project, assignment, outputs, covered_refs=()):
    owned = {(o['artifact_id'], o['revision']) for o in outputs}
    canonical = {(h['artifact_id'], h['revision']) for h, _, _ in catalog(project)}
    required = {ref_key(r)[:2] for r in assignment['scope'].get('artifact_refs', [])}
    required.update(ref_key(r)[:2] for r in covered_refs)
    for output in outputs:
        document = read(inside(project, output['location']))
        required.update(ref_key(link)[:2] for link in document['header']['traceability']
                        if ref_key(link)[:2] in canonical)
    required -= owned
    accepted = set()
    for path in (project / 'workspace/work-items').glob('*/report.yaml'):
        report = load('report', path)
        if report.get('accepted') and any((o['artifact_id'], o['revision']) in required for o in report['accepted']['outputs']):
            accepted_result(project, report)
            accepted.update((o['artifact_id'], o['revision']) for o in report['accepted']['outputs'])
    return required - accepted


def advance(project, work_item, *, cancel_reason=None, reasoning=None):
    project = Path(project).resolve()
    reasoning = reasoning or FileReasoning()
    with project_lock(project):
        folder, _, _ = work_paths(project, work_item)
        for pending in sorted((folder / 'deltas').glob('CRP-*.apply.yaml')):
            transaction(project, pending)
        retained_report = load('report', folder / 'report.yaml') if (folder / 'report.yaml').exists() else {}
        if retained_report.get('accepted'):
            return accepted_result(project, retained_report)
        folder, config, assignment, policy, authority, risk, references, report = collect_configuration(project, work_item)
        def before_apply():
            gates, missing = gate_check(project, folder, config, assignment, policy, authority,
                                        risk, references, report, 'intake')
            if missing:
                report['unfinished'] = missing
                save(folder / 'report.yaml', report, 'report')
                return {'action': 'human_gate', 'gates': gates, 'missing': missing}
            return None
        if report['pending_request']:
            if cancel_reason:
                report['cancelled_requests'].append({'request': report['pending_request'], 'reason': cancel_reason})
                report['pending_request'] = None
                report['unfinished'] = ['Request cancelled explicitly: ' + cancel_reason]
                save(folder / 'report.yaml', report, 'report')
                return {'action': 'request_cancelled', 'reason': cancel_reason}
            gates, missing = gate_check(project, folder, config, assignment, policy, authority, risk, references, report, 'intake')
            if missing:
                report['unfinished'] = missing
                save(folder / 'report.yaml', report, 'report')
                return {'action': 'human_gate', 'gates': gates, 'missing': missing}
            request_path = resolve_pin(project, report['pending_request'])
            request = load('request', request_path)
            return AGENTS[request['role']].resume(project, folder, assignment, report, reasoning,
                                                   before_apply)
        previous = history(project, report)
        for request, _ in previous:
            original = next(r for r in request['input_refs'] if r['location'].endswith(work_item + '/description.yaml'))
            if original != pin(project, folder / 'description.yaml'):
                raise RecordError('Assignment changed after processing; reconcile explicitly before continuing.')
            for reference in request['input_refs']:
                if reference['root'] == 'framework' or reference in references:
                    resolve_pin(project, reference)
        gates, missing = gate_check(project, folder, config, assignment, policy, authority, risk, references, report, 'intake')
        if missing:
            report['unfinished'] = missing
            save(folder / 'report.yaml', report, 'report')
            return {'action': 'human_gate', 'gates': gates, 'missing': missing}
        continuations = continuation_findings(project, assignment)
        selected_refs = [r for _, _, f in continuations for r in f['source_refs']] if continuations else None
        mapping = AGENTS['knowledge'].index(project, assignment, selected_refs=selected_refs)
        state = next(w for w in mapping['work_items'] if w['work_item'] == work_item)
        continuation_findings(project, assignment, mapping)
        if state['unavailable'] or state['unsupported']:
            report['unfinished'] = ['Source intake incomplete: unavailable/unsupported input; see processing map.']
            save(folder / 'report.yaml', report, 'report')
            return {'action': 'blocked', 'reason': report['unfinished'][0]}
        size = assignment['limits']['fragments_per_call']
        pending_questions = []
        # A supplied answer must be processed by the original owner. No history is rewritten.
        for finding in report['findings']:
            if finding.get('kind') == 'deferred_work':
                continue
            if finding['resolution']['status'] != 'open' or finding.get('kind', 'defect' if finding['target_refs'] else 'source_gap') == 'defect':
                continue
            if finding['affected_operations'] and assignment['operation'] not in finding['affected_operations']:
                continue
            kind = finding.get('kind', 'source_gap')
            if kind in ('configuration', 'scope_change'):
                report['unfinished'] = [kind + ': ' + finding['issue']]
                save(folder / 'report.yaml', report, 'report')
                return {'action': 'blocked', 'category': kind, 'reason': finding['issue'],
                        'required_action': 'Correct the framework/configuration and create a reconciled assignment.' if kind == 'configuration'
                        else 'Reassess scope, risk and authority in a new assignment; existing permissions do not expand.'}
            if kind == 'context_request':
                retrievals = sum(1 for r, _ in previous if (r['model_input']['correction'] or {}).get('context_request'))
                if retrievals >= assignment['limits']['context_requests']:
                    return {'action': 'blocked', 'reason': 'Explicit context retrieval budget exhausted; narrow the assignment.'}
                original = next(r for r, _ in previous if r['id'] == finding['request_id'])
                requested = list(finding['requested_refs'])
                # Retain exact supplemental context across a bounded retrieval chain.
                requested.extend(s['ref'] for s in original['model_input']['sources'] if s['ref'] not in original['model_input']['scope'])
                requested.extend(d['header'] for d in original['model_input']['dependencies'] if 'header' in d)
                requested = [{k: r[k] for k in ('artifact_id', 'revision', 'element_id') if k in r} for r in requested]
                inspected = None
                if finding['owner'] == 'verification':
                    ids = {d['header']['artifact_id'] for d in original['model_input']['candidates']}
                    inspected = [o for o in report.get('approval_candidates', latest_outputs(report)) +
                                 coverage_outputs(project, coverage_claims(mapping, work_item)) if o['artifact_id'] in ids]
                return AGENTS[finding['owner']].start(AgentTask(project, folder, config, assignment, references, report, mapping,
                    finding['source_refs'], finding.get('group_id'), correction={'context_request': finding['id']},
                    decisions=original['model_input']['records'].get('decisions', []), candidate_outputs=inspected,
                    retrieval_refs=requested), reasoning, before_apply)
            question_gates, missing = gate_check(project, folder, config, assignment, policy, authority,
                                                risk, references, report, 'return', question=finding)
            if missing:
                pending_questions.append((finding, question_gates, missing))
                continue
            owner = finding['owner']
            if owner not in AGENTS:
                pending_questions.append((finding, question_gates, ['Missing finding owner.']))
                continue
            answer = resolution_context(project, folder, assignment, report, finding, question_gates)
            attempts = sum(1 for r, _ in previous if is_correction(r))
            if attempts >= assignment['limits']['correction_attempts'] or 'correct' not in assignment['permitted_actions']:
                return {'action': 'blocked', 'reason': 'Question answer requires correction permission and remaining attempt budget.'}
            save(folder / 'report.yaml', report, 'report')
            inspected = None
            if owner == 'verification':
                original = next(r for r, _ in previous if r['id'] == finding.get('request_id'))
                ids = {d['header']['artifact_id'] for d in original['model_input']['candidates']}
                inspected = [o for o in report.get('approval_candidates', latest_outputs(report)) +
                             coverage_outputs(project, coverage_claims(mapping, work_item)) if o['artifact_id'] in ids]
            return AGENTS[owner].start(AgentTask(project, folder, config, assignment, references, report, mapping,
                finding['source_refs'], finding.get('group_id'), correction={'finding_id': finding['id']},
                decisions=[answer], candidate_outputs=inspected), reasoning, before_apply)
        blocked_keys = {ref_key(r) for f, _, _ in pending_questions for r in f['source_refs']}
        # Record all missing decisions, but continue source groups that do not depend on them.
        if state['unexamined']:
            available = [r for r in state['unexamined'] if ref_key(r) not in blocked_keys]
            if not available:
                save(folder / 'report.yaml', report, 'report')
                return {'action': 'human_gate', 'gates': [g for _, gs, _ in pending_questions for g in gs],
                        'missing': [m for _, _, ms in pending_questions for m in ms]}
            return AGENTS['knowledge'].start(AgentTask(project, folder, config, assignment, references, report, mapping,
                                                     available[:size]), reasoning, before_apply)
        processed = {}
        for request, response in previous:
            if request['role'] in PRODUCERS.values() and response['status'] == 'completed':
                processed.setdefault(request['model_input']['group_id'], set()).update(
                    ref_key(r) for r in response['payload']['processed'])
        assigned_scope = {ref_key(r) for r in state['analysis_scope']}
        excluded = {ref_key(h['source_ref']) for h in state['handling'] if h.get('exclusion')}
        unrouted = []
        for group in sorted(mapping['groups'], key=lambda g: (g['pod'] != 'product-strategy', g['id'])):
            members = [r for r in group['members'] if ref_key(r) in assigned_scope - excluded]
            remaining = [r for r in members if ref_key(r) not in processed.get(group['id'], set())]
            if not remaining:
                continue
            if any(ref_key(r) in blocked_keys for r in members):
                unrouted.append(group['id'] + ': dependent on an unresolved question')
                continue
            role = group['pod']
            kinds = {k for k, v in PRODUCERS.items() if v == role}
            if not kinds & {p['artifact_type'] for p in assignment['packages']}:
                unrouted.append(group['id'] + ': route/package for ' + role + ' is not available or authorized')
                continue
            return AGENTS[role].start(AgentTask(project, folder, config, assignment, references, report, mapping,
                                                        remaining[:size], group['id']), reasoning, before_apply)
        if pending_questions:
            report['unfinished'] = [m for _, _, ms in pending_questions for m in ms] + unrouted
            save(folder / 'report.yaml', report, 'report')
            return {'action': 'human_gate', 'gates': [g for _, gs, _ in pending_questions for g in gs],
                    'missing': report['unfinished']}
        current_context = [o for o in latest_outputs(report) if read(inside(project, o['location']))['header']['artifact_type'] == 'project_context']
        expected_context = {ref_key(o)[:2] for o in current_context}
        considered = {}
        for request, response in previous:
            if request['role'] == 'requirements' and response['status'] == 'completed':
                considered[request['model_input']['group_id']] = (request, response)
        for request, response in considered.values():
            selected_context = {ref_key(c['ref'])[:2] for c in response['payload']['context_selection']}
            if expected_context <= selected_context:
                continue
            attempts = sum(1 for r, _ in previous if is_correction(r))
            if 'correct' not in assignment['permitted_actions'] or attempts >= assignment['limits']['correction_attempts']:
                return {'action': 'blocked', 'reason': 'New or changed Project Context requires applicability reassessment; correction authority/budget is missing.'}
            return AGENTS['requirements'].start(AgentTask(project, folder, config, assignment, references, report, mapping,
                request['model_input']['scope'], request['model_input']['group_id'],
                correction={'context_applicability': [dict(artifact_id=i, revision=v) for i, v in sorted(expected_context - selected_context)]}),
                reasoning, before_apply)
        claims = coverage_claims(mapping, work_item)
        reused = coverage_outputs(project, claims)
        # A claim is based on inspected immutable bytes, not just a still-resolving ID.
        for request, response in previous:
            if request['role'] in PRODUCERS.values() and response['status'] == 'completed' and any(
                    h in claims for h in response['payload']['handling']):
                for reference in request['model_input']['records']['canonical_pins']:
                    resolve_pin(project, reference)
        if not latest_outputs(report) and not reused:
            report['unfinished'] = unrouted + ['No document candidate returned; findings/handling do not constitute conversion.']
            save(folder / 'report.yaml', report, 'report')
            return {'action': 'blocked', 'reason': report['unfinished']}
        results, evidence = AGENTS['requirements'].check(project, folder, report)
        if 'error' in results:
            attempts = sum(1 for request, _ in previous if is_correction(request))
            if 'correct' not in assignment['permitted_actions'] or attempts >= assignment['limits']['correction_attempts']:
                report['unfinished'] = ['Known validation error; correction permission/attempt budget exhausted.']
                save(folder / 'report.yaml', report, 'report')
                return {'action': 'blocked', 'reason': report['unfinished'][0], 'evidence': evidence}
            failed = next(c for c in report['checks'] if c['result'] == 'error' and
                          any(c['scope'] == [{'artifact_id': o['artifact_id'], 'revision': o['revision']}] for o in latest_outputs(report)))
            identities = {r['artifact_id'] for r in failed['scope']}
            request = next(r for r, s in reversed(previous) if r['role'] in PRODUCERS.values() and s['status'] == 'completed'
                           and identities & {c['artifact_id'] for c in s['payload']['candidates']})
            return AGENTS[request['role']].start(AgentTask(project, folder, config, assignment, references, report, mapping,
                                                        request['model_input']['scope'], request['model_input']['group_id'],
                                                        {'evidence': [read(resolve_pin(project, r)) for r in failed['evidence_refs']]},
                                                        list(identities)), reasoning, before_apply)
        coverage_review = bool(claims) or any(r['role'] == 'verification' and
            r['model_input']['records'].get('coverage_claims') for r, _ in previous)
        require_l4 = (assignment['operation'] != 'draft_conversion' or policy['require_l4'] or coverage_review
                      or bool(assignment.get('resumes_deferrals')))
        review_outputs = latest_outputs(report)
        if assignment['operation'] == 'specification_acceptance' and review_outputs:
            review_outputs = prepare_approval(project, folder, policy, report)
            staged_results, staged_evidence = AGENTS['requirements'].check(project, folder, report, review_outputs)
            results.extend(staged_results)
            evidence.extend(staged_evidence)
        reused_results, reused_evidence = AGENTS['requirements'].check(project, folder, report, reused)
        results.extend(reused_results)
        evidence.extend(reused_evidence)
        evidence.extend(check_coverage(project, folder, report, mapping, claims))
        if set(reused_results) - {'pass', 'review'}:
            report['unfinished'] = ['Existing coverage targets failed required checks; they remain read-only.']
            save(folder / 'report.yaml', report, 'report')
            return {'action': 'blocked', 'reason': report['unfinished'][0], 'evidence': reused_evidence}
        comparison_outputs = list({ref_key(o)[:2]: o for o in review_outputs + reused}.values())
        current_candidates = {(o['artifact_id'], o['revision']) for o in comparison_outputs}
        coverage = {}
        for request, response in previous:
            if request['role'] in PRODUCERS.values() and response['status'] == 'completed':
                for source in response['payload']['processed']:
                    coverage.setdefault(ref_key(source), set()).update(c['artifact_id'] for c in response['payload']['candidates'])
        for output in review_outputs:
            doc = read(inside(project, output['location']))
            for link in doc['header']['traceability']:
                for source in state['analysis_scope']:
                    if ref_key(link)[:2] == ref_key(source)[:2] and (not link.get('element_id') or link['element_id'] == source.get('element_id')):
                        coverage.setdefault(ref_key(source), set()).add(output['artifact_id'])
        for claim in claims:
            coverage.setdefault(ref_key(claim['source_ref']), set()).update(t['artifact_id'] for t in claim['covered_by'])
        reviewed = set()
        semantic_results = []
        for request, response in previous:
            if request['role'] != 'verification' or response['status'] != 'completed':
                continue
            payload = response['payload']
            expected_claims = coverage_claims(mapping, work_item, payload['examined'])
            if request['model_input']['records'].get('coverage_claims', []) != expected_claims:
                continue
            inspected = {(r['artifact_id'], r['revision']) for r in payload['candidate_refs']}
            if not inspected <= current_candidates or any(not coverage.get(ref_key(source), set()) <= {r[0] for r in inspected}
                                                         for source in payload['examined']):
                continue
            try:
                for ref in request['input_refs']:
                    resolve_pin(project, ref)
            except (OSError, ValueError):
                continue
            reviewed.update(ref_key(r) for r in payload['examined'])
            semantic_results.append(payload['result'])
            if payload['independence'] != 'independent':
                semantic_results.append('self_review')
            entry = {'check': 'L4', 'scope': payload['candidate_refs'], 'input_refs': request['input_refs'],
                     'rule_refs': [r for r in request['input_refs'] if r['root'] == 'framework'],
                     'executor': response['executor'], 'result': payload['result'],
                     'evidence_refs': [pin(project, resolve_pin(project, next(h['response'] for h in report['handoffs']
                                        if read(resolve_pin(project, h['request']))['id'] == request['id'])))]}
            if entry not in report['checks']:
                report['checks'].append(entry)
        if require_l4:
            remaining = [r for r in state['analysis_scope'] if ref_key(r) not in reviewed]
            if remaining:
                if assignment['executors']['verification'] is None:
                    report['unfinished'] = ['Required L4 executor is not assigned.']
                    save(folder / 'report.yaml', report, 'report')
                    return {'action': 'blocked', 'reason': report['unfinished'][0]}
                portion = remaining[:size]
                identities = set().union(*(coverage.get(ref_key(r), set()) for r in portion))
                subset = [o for o in comparison_outputs if o['artifact_id'] in identities]
                return AGENTS['verification'].start(AgentTask(project, folder, config, assignment, references, report, mapping,
                                                       portion, candidate_ids=list(identities), candidate_outputs=subset), reasoning, before_apply)
            results.extend(semantic_results)
            if 'error' in semantic_results:
                attempts = sum(1 for request, _ in previous if is_correction(request))
                if 'correct' in assignment['permitted_actions'] and attempts < assignment['limits']['correction_attempts']:
                    review = next((r, s) for r, s in reversed(previous) if r['role'] == 'verification'
                                  and s['status'] == 'completed' and s['payload']['result'] == 'error')
                    targets = {t['artifact_id'] for f in report['findings'] if f['resolution']['status'] == 'open' and f.get('kind', 'defect') == 'defect'
                               for t in f['target_refs']}
                    producer = next(r for r, s in reversed(previous) if any(
                        produces_target(r, s, t, review[1]['payload']['examined'])
                        for f in report['findings'] if f['resolution']['status'] == 'open' and f.get('kind', 'defect') == 'defect'
                        for t in f['target_refs']))
                    own = [c['artifact_id'] for r, s in previous if r['role'] == producer['role'] and s['status'] == 'completed'
                           and r['model_input']['group_id'] == producer['model_input']['group_id']
                           for c in s['payload']['candidates'] if c['artifact_id'] in targets]
                    return AGENTS[producer['role']].start(AgentTask(project, folder, config, assignment, references, report, mapping,
                                                            producer['model_input']['scope'], producer['model_input']['group_id'],
                                                            correction={'L4': review[1]['payload']}, candidate_ids=own), reasoning, before_apply)
        review_gates, review_missing = [], []
        review_items = pending_reviews(project, report, comparison_outputs)
        draft_review_allowed = assignment['operation'] == 'draft_conversion' and 'review' in assignment['acceptance_criteria']['allow_limitations'] and 'review' in policy['draft_limitations']
        if draft_review_allowed:
            review_items = []
        report['review_resolutions'] = []
        for item in review_items:
            gs, ms = gate_check(project, folder, config, assignment, policy, authority, risk, references,
                                report, 'return', review=item)
            review_gates.extend(gs)
            review_missing.extend(ms)
            if not ms:
                decisions = load('decisions', folder / 'decisions-gates.yaml')['decisions']
                ids = [d['id'] for d in decisions if d['id'] in report['decision_refs'] and d['basis_digest'] == gs[0]['basis_digest']
                       and gs[0]['id'] in (d['gate'] if isinstance(d['gate'], list) else [d['gate']])]
                report['review_resolutions'].append({'check': item['check'], 'scope': item['scope'], 'decision_refs': ids})
        limitations = set(results) - {'pass'}
        if review_items and not review_missing:
            limitations.discard('review')
        used_test_executor = any(r['executor']['kind'] == 'test' for r, _ in previous)
        if used_test_executor and assignment['operation'] != 'draft_conversion':
            limitations.add('test_executor')
        if unrouted or any(f['resolution']['status'] == 'open' and (not f['affected_operations'] or
                           assignment['operation'] in f['affected_operations']) for f in report['findings']):
            limitations.add('incomplete')
        allowed = set(assignment['acceptance_criteria']['allow_limitations']) & set(policy['draft_limitations'])
        can_return = not limitations or (assignment['operation'] == 'draft_conversion' and limitations <= allowed)
        # Draft allowances cannot turn an unverified coverage assertion into completed reuse.
        if (claims or assignment.get('resumes_deferrals')) and (not require_l4 or set(semantic_results) != {'pass'}):
            can_return = False
        # L0/L1 cannot be waived, even by draft limitations.
        for reference in evidence:
            result = read(resolve_pin(project, reference))
            if result.get('scope') == ['L0', 'L1', 'L2']:
                checks = {c['check']: c['result'] for c in result['checks']}
                if checks.get('L0') != 'pass' or checks.get('L1') != 'pass':
                    can_return = False
        boundary = 'spec' if assignment['operation'] == 'specification_acceptance' else 'return'
        final_gates, missing = gate_check(project, folder, config, assignment, policy, authority, risk, references, report, boundary)
        audit_gates, audit_pending = gate_check(project, folder, config, assignment, policy, authority, risk, references, report, 'after_return')
        missing += review_missing
        report['unfinished'] = sorted(limitations) + unrouted + missing
        report['unfinished'].extend('Post-return audit: ' + reason for reason in audit_pending)
        if assignment['operation'] == 'specification_acceptance':
            missing_dependencies = require_accepted_dependencies(project, assignment, review_outputs,
                [t for h in claims for t in h['covered_by']])
            dependency_gaps = ['Canonical dependency has no current acceptance evidence: ' + identity + '@' + revision
                               for identity, revision in sorted(missing_dependencies)]
            current = {o['artifact_id']: o['revision'] for o in latest_outputs(report)}
            attempts = sum(1 for r, _ in previous if is_correction(r))
            if 'correct' in assignment['permitted_actions'] and attempts < assignment['limits']['correction_attempts']:
                for output in latest_outputs(report):
                    document = read(inside(project, output['location']))
                    stale = [r for r in document['header']['traceability'] if ref_key(r)[:2] in missing_dependencies
                             and r['artifact_id'] in current and r['revision'] != current[r['artifact_id']]]
                    if not stale:
                        continue
                    producer = next(r for r, s in reversed(previous) if r['role'] in PRODUCERS.values() and s['status'] == 'completed'
                                    and any(c['artifact_id'] == output['artifact_id'] for c in s['payload']['candidates']))
                    return AGENTS[producer['role']].start(AgentTask(project, folder, config, assignment, references, report, mapping,
                        producer['model_input']['scope'], producer['model_input']['group_id'],
                        correction={'unaccepted_dependencies': stale}, candidate_ids=[output['artifact_id']]), reasoning, before_apply)
            report['unfinished'].extend(dependency_gaps)
            can_return = can_return and not dependency_gaps
            if not any(g['enforced'] and 'PO' in g['roles'] for g in final_gates):
                report['unfinished'].append('Adoption policy does not enforce a PO specification decision; acceptance is unavailable.')
                can_return = False
            if can_return and not missing:
                handoff_readiness = architecture_readiness(project, assignment, report, previous, comparison_outputs) if minimum_requested(assignment) else None
                if handoff_readiness is not None and handoff_readiness['status'] != 'ready':
                    report['readiness'] = handoff_readiness
                    report['unfinished'].extend(report['readiness']['blockers'])
                    save(folder / 'report.yaml', report, 'report')
                    return {'action': 'blocked', 'readiness': report['readiness']}
                if not review_outputs:
                    save(folder / 'report.yaml', report, 'report')
                    return {'action': 'completed', 'outcome': 'specification_acceptance', 'outputs': [],
                            'reused_refs': [t for h in claims for t in h['covered_by']],
                            'limitations': report['unfinished'], 'l4': 'required'}
                if not report.get('content_commit'):
                    save(folder / 'report.yaml', report, 'report')
                    return {'action': 'await_content_commit', 'reason': 'Record a Git commit containing the exact staged approval files before publication.', 'outputs': review_outputs}
                validate_content_set(project, report, report['content_commit'])
                if handoff_readiness is not None:
                    report['readiness'] = handoff_readiness
                save(folder / 'report.yaml', report, 'report')
                publish_approval(project, folder, assignment, references, report)
                return accepted_result(project, report)
        save(folder / 'report.yaml', report, 'report')
        return {'action': 'completed' if can_return and not missing else 'human_gate' if missing else 'blocked',
                'outcome': assignment['operation'], 'limitations': report['unfinished'],
                'outputs': latest_outputs(report), 'gates': gates + review_gates + final_gates + audit_gates,
                'reused_refs': [t for h in claims for t in h['covered_by']] if can_return and not missing else [],
                'execution_mode': 'test' if used_test_executor else 'agent_runtime',
                'l4': 'required' if require_l4 else 'not performed; draft-only operation'}


def run(project, work_item, *, reasoning=None, cancel_reason=None):
    """Drive actual agent execution; yield only at an external boundary.

    Each response must advance the durable handoff history. The assignment bounds
    source portions and correction attempts; no model decides whether to retry.
    """
    reasoning = reasoning or FileReasoning()
    while True:
        result = advance(project, work_item, cancel_reason=cancel_reason, reasoning=reasoning)
        cancel_reason = None
        if result['action'] == 'completed':
            with project_lock(Path(project)):
                result['resolved_deferrals'] = settle_deferrals(Path(project), work_item, result)
            result['projection'] = rebuild_projection(project)['manifest']
        if result['action'] != 'response_applied':
            result['deferred_work'] = deferred_work(project)
            return result


def register_decision(project, work_item, decision):
    """Store an operator-supplied decision; never author the human's answer."""
    validate('decision', decision)
    folder, assignment_path, report_path = work_paths(project, work_item)
    report = load('report', report_path)
    if report.get('accepted'):
        if decision['outcome'] == 'approve':
            raise RecordError('A published result can be revoked here; a new approval needs explicit reassessment.')
        assignment = load('assignment', assignment_path)
        config = load('project', project / 'project.yaml')
        policy = load('policy', resolve_pin(project, config['policies']))
        authority = {}
        for ref in config['authority_refs']:
            for human in load('authority', resolve_pin(project, ref))['humans']:
                if human['id'] in authority:
                    raise RecordError('Ambiguous human authority: ' + human['id'])
                authority[human['id']] = set(human['roles'])
    else:
        folder, config, assignment, policy, authority, risk, references, report = collect_configuration(project, work_item)
    named = decision['gate'] if isinstance(decision['gate'], list) else [decision['gate']]
    for identity in named:
        gate = next((g for g in report['gate_requirements'] if g['id'] == identity), None)
        if gate is None or decision['basis_digest'] != gate['basis_digest']:
            raise RecordError('Decision must name an emitted gate and its exact basis digest.')
        if (decision['role'] not in gate['roles'] or decision['boundary'] != gate['boundary']
                or decision['operation'] != assignment['operation']):
            raise RecordError('Decision role/operation/boundary does not match the gate.')
    if (decision['reviewer'] != policy['reviewers'].get(decision['role']) or
            decision['role'] not in authority.get(decision['reviewer'], set()) or decision['reviewer'] == assignment['author']):
        raise RecordError('Decision requires the assigned independent human authority.')
    for reference in decision['evidence_refs']:
        resolve_pin(project, reference)
    path = folder / 'decisions-gates.yaml'
    data = load('decisions', path) if path.exists() else {'decisions': []}
    old = next((d for d in data['decisions'] if d['id'] == decision['id']), None)
    if old is not None:
        if old != decision:
            raise RecordError('Decision identity already records different content.')
        return {'action': 'decision_unchanged', 'id': decision['id']}
    data['decisions'].append(decision)
    save(path, data, 'decisions')
    return {'action': 'decision_recorded', 'id': decision['id']}


def add_assignment(project, work_item, assignment_path, sources_dir=None, exclusions=()):
    from init_project import prepare_assignment, record_text
    from source_intake import discover
    config = load('project', project / 'project.yaml')
    assignment = read(assignment_path)
    if assignment.get('work_item') != work_item:
        raise RecordError('Assignment ID differs from the requested work item.')
    discovery = discover(sources_dir, exclusions) if sources_dir else None
    if discovery is not None:
        if assignment['scope'].get('sources'):
            raise RecordError('Choose supplied sources or --sources-dir, not both.')
        assignment['scope']['sources'] = [{k: entry[k] for k in ('location', 'digest')} for entry in discovery['files']]
        assignment['scope']['exclusions'].extend(discovery['excluded'])
    risk_path = project / 'workspace/risks/risk-register.yaml'
    assignment = prepare_assignment(assignment, assignment_path.resolve().parent, risk_path.read_text(encoding='utf-8'),
                                    retained_sources=bool(assignment.get('resumes_deferrals')))
    validate('assignment', assignment)
    folder, path, _ = work_paths(project, work_item)
    content = record_text(assignment)
    if path.exists():
        if path.read_bytes() != content.encode('utf-8'):
            raise RecordError('Assignment already exists with different content.')
        collect_configuration(project, work_item)
        return {'action': 'assignment_unchanged', 'work_item': work_item, 'discovery': discovery}
    # Install only the new assignment; remove that exact file if cross-record validation fails.
    immutable(path, content)
    try:
        collect_configuration(project, work_item)
    except Exception:
        path.unlink()
        raise
    return {'action': 'assignment_created', 'work_item': work_item, 'discovery': discovery,
            'next': 'Resolve unsupported files explicitly, then invoke the existing run command.'}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('work_item')
    parser.add_argument('--cancel-request', metavar='REASON', help='Retain and cancel an unapplied request.')
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--status', action='store_true', help='Read retained state without running agents.')
    options.add_argument('--add-assignment', type=Path, help='Register an explicit operator assignment.')
    options.add_argument('--record-decision', type=Path, help='Register a named human decision against an emitted gate.')
    options.add_argument('--content-commit', help='Record the exact reviewed content commit; creates no commit.')
    parser.add_argument('--content-repository', type=Path)
    parser.add_argument('--sources-dir', type=Path)
    parser.add_argument('--exclude', action='append', default=[], help='Exact relative source path to exclude, repeated as needed.')
    args = parser.parse_args()
    args.project = args.project.resolve()
    try:
        if (args.sources_dir or args.exclude) and not args.add_assignment:
            raise RecordError('--sources-dir/--exclude requires --add-assignment.')
        if args.content_repository and not args.content_commit:
            raise RecordError('--content-repository requires --content-commit.')
        if args.status:
            folder, _, path = work_paths(args.project, args.work_item)
            result = {'action': 'status', 'report': load('report', path) if path.exists() else None,
                      'deferred_work': deferred_work(args.project)}
        elif args.add_assignment or args.record_decision or args.content_commit:
            with project_lock(args.project):
                if args.add_assignment:
                    result = add_assignment(args.project, args.work_item, args.add_assignment, args.sources_dir, args.exclude)
                    result['deferred_work'] = deferred_work(args.project)
                elif args.record_decision:
                    result = register_decision(args.project, args.work_item, read(args.record_decision))
                else:
                    result = {'action': 'content_commit_recorded', 'content_commit': register_content_commit(
                        args.project, args.work_item, args.content_repository or args.project, args.content_commit)}
        else:
            result = run(args.project, args.work_item, cancel_reason=args.cancel_request)
        print(render(result), end='')
        return 0 if result['action'] in ('completed', 'await_response', 'request_cancelled', 'status', 'assignment_created', 'assignment_unchanged', 'decision_recorded', 'decision_unchanged', 'content_commit_recorded') else 1
    except Exception as exc:
        print(render({'action': 'blocked', 'execution': 'tool_or_contract_error', 'reason': str(exc)}), end='')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
