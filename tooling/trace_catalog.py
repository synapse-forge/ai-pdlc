"""L3 reference checks and deterministic views of retained documentation records."""

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

from checks_preflight import parse_yaml
from source_intake import MAP, excerpt
from validate_artifact import validate_artifact, select, Value, unknown
from business_logic import representations, companion_bytes, companion_path
from validate_records import (FRAMEWORK, RecordError, atomic_text, digest, immutable, inside,
                              load, pin, project_lock, read, render, resolve_pin, validate, package_for, PACKAGES)


def element_ids(value):
    if isinstance(value, dict):
        if isinstance(value.get('id'), str):
            yield value['id']
        for child in value.values():
            yield from element_ids(child)
    elif isinstance(value, list):
        for child in value:
            yield from element_ids(child)


def catalog(project, reader=read):
    """Derived each time from canonical files, not a second editable relationship registry."""
    records = []
    for path in sorted((Path(project) / 'workspace/artifacts').glob('*/*.yaml')):
        document = reader(path)
        header = document.get('header', {}) if isinstance(document, dict) else {}
        if not {'artifact_id', 'revision', 'artifact_type'} <= header.keys():
            raise RecordError('Canonical artifact lacks identity: ' + str(path))
        records.append((header, path, document))
    return records


def coverage_claims(mapping, work_item, scope=None):
    keys = None if scope is None else {tuple(r.get(k) for k in ('artifact_id', 'revision', 'element_id')) for r in scope}
    return [h for w in mapping['work_items'] if w['work_item'] == work_item for h in w['handling']
            if h.get('covered_by') and (keys is None or
                tuple(h['source_ref'].get(k) for k in ('artifact_id', 'revision', 'element_id')) in keys)]


def coverage_outputs(project, claims):
    """Resolve existing, exact target elements without creating/editing an artifact."""
    records, outputs = catalog(project), {}
    for claim in claims:
        for ref in claim['covered_by']:
            identity = (ref['artifact_id'], ref['revision'])
            matches = [(h, p, d) for h, p, d in records if (h['artifact_id'], h['revision']) == identity]
            if len(matches) != 1:
                raise RecordError('Coverage target must resolve to one retained revision: ' + str(identity))
            header, path, document = matches[0]
            if list(element_ids(document)).count(ref['element_id']) != 1:
                raise RecordError('Coverage target element is missing or ambiguous: ' + ref['element_id'])
            outputs[identity] = {**{k: header[k] for k in ('artifact_id', 'revision', 'producer', 'updated_at')},
                                 **{k: v for k, v in pin(project, path).items() if k != 'root'}}
    return list(outputs.values())


def decision_sources(project):
    """Resolve exact human answers recorded through the existing question gates."""
    records = []
    config = load('project', Path(project) / 'project.yaml')
    policy = load('policy', resolve_pin(project, config['policies']))
    authority = {h['id']: h['roles'] for ref in config['authority_refs']
                 for h in load('authority', resolve_pin(project, ref))['humans']}
    for path in sorted((Path(project) / 'workspace/work-items').glob('*/decisions-gates.yaml')):
        report_path = path.parent / 'report.yaml'
        if not report_path.exists():
            continue
        report = load('report', report_path)
        decisions = load('decisions', path)['decisions']
        assignment = load('assignment', path.parent / 'description.yaml')
        for gate in report['gate_requirements']:
            if not gate['id'].startswith('resolution:'):
                continue
            matches = [d for d in decisions if gate['id'] in (d['gate'] if isinstance(d['gate'], list) else [d['gate']])
                       and d['basis_digest'] == gate['basis_digest']]
            if not matches:
                continue
            matches.sort(key=lambda d: d['decided_at'])
            d = matches[-1]
            if (d['id'] not in report['decision_refs'] or d['outcome'] != 'approve' or d['conditions'] or
                    d['reviewer'] != policy['reviewers'].get(d['role']) or d['reviewer'] == assignment['author'] or
                    d['role'] not in authority.get(d['reviewer'], []) or d['role'] not in gate['roles'] or
                    d['operation'] != gate['basis']['operation'] or d['boundary'] != gate['boundary'] or
                    (len(matches) > 1 and matches[-2]['decided_at'] == d['decided_at'])):
                continue
            if digest(render(gate['basis']).encode('utf-8')) != d['basis_digest']:
                raise RecordError('Question gate basis changed.')
            refs = gate['basis']['configuration'] + d['evidence_refs']
            for ref in refs:
                resolve_pin(project, ref)
            records.append(({'artifact_id': assignment['work_item'] + '.' + d['id'],
                             'revision': digest(render(d).encode('utf-8'))}, path, d, refs))
    return records


def validate_links(project, artifact, mapping=None, local_report=None):
    project, artifact = Path(project).resolve(), Path(artifact).resolve()
    report = {'execution': 'completed', 'level': 'L3', 'result': None, 'findings': [],
              'input_refs': [], 'rule_refs': [], 'executor': 'trace-catalog/0.1.0'}
    for path in (FRAMEWORK / 'methodology/traceability.md', FRAMEWORK / 'schemas/records.schema.json',
                 Path(__file__), FRAMEWORK / 'tooling/source_intake.py',
                 FRAMEWORK / 'tooling/validate_records.py', FRAMEWORK / 'tooling/validate_artifact.py',
                 FRAMEWORK / 'tooling/checks_preflight.py'):
        report['rule_refs'].append(pin(FRAMEWORK, path, 'framework'))
    try:
        document = read(artifact)
        package = package_for(document['header']['artifact_type'])
        report['rule_refs'].append(pin(FRAMEWORK, package / 'schema.json', 'framework'))
        local = local_report if local_report is not None else validate_artifact(package, artifact)
        if local_report is not None:
            for reference in local['input_refs'] + local['rule_refs'] + local['executor']['source_refs']:
                if digest(Path(reference['location']).read_bytes()) != reference['digest']:
                    raise RecordError('Local check evidence is stale.')
            if not any(Path(r['location']).resolve() == artifact for r in local['input_refs']):
                raise RecordError('Local check evidence belongs to another artifact.')
        first = {c['check']: c['result'] for c in local['checks']}
        report['local_executor'] = dict(local['executor'])
        for reference in local['executor']['source_refs'] + local['rule_refs']:
            report['rule_refs'].append(pin(FRAMEWORK, Path(reference['location']), 'framework'))
        for reference in local['input_refs']:
            path = Path(reference['location']).resolve()
            if path != artifact:
                report['input_refs'].append(pin(project, path))
        for entry, block in representations(document):
            if block.get('format') == 'dmn/1.1-table':
                try:
                    companion_bytes(artifact, document, entry, block)
                except OSError:
                    report['findings'].append({'path': '$', 'result': 'incomplete', 'message': 'Required DMN companion is unavailable.'})
                except (ValueError, KeyError) as exc:
                    report['findings'].append({'path': '$', 'result': 'error', 'message': str(exc)})
        if local['execution'] != 'completed' or first.get('L0') != 'pass' or first.get('L1') != 'pass':
            raise RecordError('L0/L1 must pass before L3.')
        report['input_refs'].append(pin(project, artifact))
        map_path = inside(project, MAP)
        mapping = load('map', map_path) if mapping is None else mapping
        report['input_refs'].append(pin(project, map_path))
        records = catalog(project)
        if artifact.parent.name == 'deltas' and artifact.name.startswith('approval-'):
            work = load('report', artifact.parent.parent / 'report.yaml')
            for output in work.get('approval_candidates', []):
                path = inside(project, output['location'])
                if digest(path.read_bytes()) != output['digest']:
                    raise RecordError('Approval candidate changed.')
                candidate = read(path)
                records.append((candidate['header'], path, candidate))
        answers = decision_sources(project)
        report['decision_refs'] = [r for r, _, _, _ in answers]
        identity_collisions = {s['artifact_id'] for s in mapping['sources']} & {h['artifact_id'] for h, _, _ in records}
        report['catalog_refs'] = [pin(project, path) for _, path, _ in records]
        # Pin the complete current target inventory. New conflicting identities invalidate reuse.
        report['input_refs'].extend(pin(project, path) for _, path, _ in records)
        document = read(artifact)
        for number, link in enumerate(document['header']['traceability']):
            identity = (link['artifact_id'], link['revision'])
            sources = [s for s in mapping['sources'] if (s['artifact_id'], s['revision']) == identity]
            targets = [(h, p, d) for h, p, d in records if (h['artifact_id'], h['revision']) == identity]
            decisions = [(p, d, refs) for r, p, d, refs in answers if (r['artifact_id'], r['revision']) == identity]
            result, reason = 'pass', 'Pinned target and relationship resolved.'
            if identity[0] in identity_collisions or len(sources) + len(targets) + len(decisions) > 1:
                result, reason = 'error', 'Conflicting identity/revision.'
            elif not sources and not targets and not decisions:
                result, reason = 'incomplete', 'Required target snapshot is unavailable.'
            else:
                try:
                    if decisions:
                        path, decision, refs = decisions[0]
                        report['input_refs'].extend([pin(project, path), *refs])
                        if link['relation'] != 'derived_from' or link.get('element_id'):
                            result, reason = 'error', 'Decision evidence uses derived_from to the exact whole decision.'
                    elif sources:
                        source = sources[0]
                        path = inside(project, source['location'])
                        if digest(path.read_bytes()) != source['digest']:
                            raise RecordError('Source digest mismatch.')
                        report['input_refs'].append(pin(project, path))
                        reference = {k: link[k] for k in ('artifact_id', 'revision', 'element_id') if k in link}
                        excerpt(project, mapping, reference)
                        if link['relation'] != 'derived_from':
                            result, reason = 'error', 'Raw source evidence is not a canonical typed definition.'
                    else:
                        header, path, target = targets[0]
                        if header.get('product') != document['header']['product']:
                            result, reason = 'error', 'Unqualified reference resolved to another product.'
                        elif header['artifact_type'] not in PACKAGES:
                            result, reason = 'incomplete', 'Target package/type validator is not implemented.'
                        else:
                            target_package = package_for(header['artifact_type'])
                            report['rule_refs'].append(pin(FRAMEWORK, target_package / 'schema.json', 'framework'))
                            target_local = validate_artifact(target_package, path)
                            for reference in target_local['input_refs']:
                                native_path = Path(reference['location']).resolve()
                                if native_path != path.resolve():
                                    report['input_refs'].append(pin(project, native_path))
                            if target_local['executor'].get('business_logic') is not None:
                                report['local_executor']['business_logic'] = target_local['executor']['business_logic']
                            for reference in target_local['executor']['source_refs'] + target_local['rule_refs']:
                                report['rule_refs'].append(pin(FRAMEWORK, Path(reference['location']), 'framework'))
                            target_checks = {c['check']: c['result'] for c in target_local['checks']}
                            if target_local['execution'] != 'completed' or target_checks.get('L1') != 'pass':
                                result, reason = 'incomplete', 'Target structure could not be verified.'
                            elif target_local['local_result'] == 'error':
                                result, reason = 'error', 'Referenced target fails local consistency checks.'
                            elif any(c['check'].endswith('-BUSINESS-LOGIC') and c['result'] != 'pass' for c in target_local['checks']):
                                result, reason = 'incomplete', 'Referenced business logic is not fully checked under its declared profile.'
                            elif link.get('element_id') and link['element_id'] not in set(element_ids(target)):
                                result, reason = 'error', 'Known target snapshot has no such element.'
                            elif header['artifact_type'] == 'use_case' and link['relation'] != 'invokes':
                                result, reason = 'error', 'Use Case target is only supported by invokes.'
                            elif header['artifact_type'] == 'scoped_specification':
                                ids = {e['id'] for e in target['scoped_specification']['requirements'] or []}
                                ids.update(b['id'] for _, block in representations(target) for b in block.get('bindings', []))
                                if link['relation'] != 'constrained_by' or link.get('element_id') not in ids:
                                    result, reason = 'error', 'Scoped Specification links must constrain an exact requirement/rule element.'
                            elif header['artifact_type'] == 'project_context':
                                field = {'derived_from': 'goals_and_success_criteria',
                                         'constrained_by': 'key_constraints'}.get(link['relation'])
                                ids = {e['id'] for e in target['project_context'].get(field, []) or []} if field else set()
                                if not field or link.get('element_id') not in ids:
                                    result, reason = 'error', 'Context link must address a goal (derived_from) or constraint (constrained_by).'
                            else:
                                paths = read(target_package / 'schema.json').get('x-ai-pdlc-targets', {}).get(link['relation'], [])
                                selected = [n for selector in paths for n in select(Value(target, '$'), selector)]
                                addressed = link.get('element_id', header['artifact_id'])
                                ids = {n.value for n in selected if not unknown(n.value)}
                                if addressed not in ids:
                                    result, reason = ('incomplete', 'Target elements are unknown.') if any(unknown(n.value) for n in selected) else (
                                        'error', 'Relationship does not address an allowed target element type.')
                                elif any(c['check'].endswith('-NATIVE') and c['result'] != 'pass' for c in target_local['checks']):
                                    result, reason = 'incomplete', 'Native target conformance is not fully verified.'
                except FileNotFoundError:
                    result, reason = 'incomplete', 'Required retained snapshot is unavailable.'
                except (RecordError, UnicodeError) as exc:
                    result, reason = 'error', str(exc)
            report['findings'].append({'path': f'$.header.traceability[{number}]', 'result': result,
                                       'target': identity, 'message': reason})
        precedence = {'pass': 0, 'review': 1, 'incomplete': 2, 'error': 3}
        for rule in read(package / 'schema.json').get('x-ai-pdlc-required-links', []):
            for source in [n for path in rule['sources'] for n in select(Value(document, '$'), path)]:
                matching = [link for link in document['header']['traceability']
                            if link['from'] == source.value and link['relation'] in rule['targets']]
                result, message = 'incomplete', 'Required canonical link is missing or its target is unavailable.'
                for link in matching:
                    targets = [h for h, _, _ in records if (h['artifact_id'], h['revision']) == (link['artifact_id'], link['revision'])]
                    if any(h['artifact_type'] in rule['targets'][link['relation']] for h in targets):
                        result, message = 'pass', 'Required canonical target type is present; individual link findings govern validity.'
                        break
                    if targets:
                        result, message = 'error', 'Required link addresses the wrong canonical artifact type.'
                report['findings'].append({'path': source.path, 'result': result, 'message': message})
        report['result'] = max((f['result'] for f in report['findings']), key=precedence.get, default='pass')
    except Exception as exc:
        report['execution'] = 'tool_error'
        report['message'] = str(exc)
    # Stable deduplication retains all evidence without repeating whole pins.
    for field in ('input_refs', 'rule_refs'):
        report[field] = [json.loads(value) for value in dict.fromkeys(
            json.dumps(reference, sort_keys=True) for reference in report[field])]
    return report


MANIFEST = 'projection/manifest.yaml'
VIEW_RECORDS = {'projection/artifacts.yaml': 'projection_inventory',
                'projection/trace-catalog.yaml': 'projection_traces'}
INDEX = 'projection/specifications/index.md'


def projection_path(project, location):
    folders = '|'.join(re.escape(folder) for folder in PACKAGES.values())
    if location not in {MANIFEST, INDEX, *VIEW_RECORDS} and not re.fullmatch(
            r'projection/specifications/(' + folders + r')/[^/\\]+\.(yaml|dmn|schema\.json|openapi\.json|asyncapi\.json|tokens\.json|feature)', location):
        raise RecordError('Not a managed projection path: ' + location)
    path = inside(project, location)
    if path != project / location:
        raise RecordError('Projection destinations must not use symlinks/junctions: ' + location)
    return path


def projection_plan(project):
    """Capture exact inputs; render all retained revisions, without interpreting or approving them."""
    captured = {}

    def capture(path, root='project'):
        base = FRAMEWORK if root == 'framework' else project
        location = path.relative_to(base).as_posix()
        key = (root, location)
        if key not in captured:
            captured[key] = inside(base, location).read_bytes()
        return captured[key]

    def record(path, kind=None):
        documents = parse_yaml(capture(path).decode('utf-8-sig'))
        if len(documents) != 1:
            raise RecordError('Expected one retained document: ' + str(path))
        return validate(kind, documents[0]) if kind else documents[0]

    for location in ('tooling/trace_catalog.py', 'tooling/validate_records.py', 'tooling/source_intake.py',
                     'tooling/checks_preflight.py', 'tooling/requirements.txt',
                     'schemas/records.schema.json', 'methodology/WORKING-FILE-LAYOUT.md',
                     'methodology/traceability.md'):
        capture(FRAMEWORK / location, 'framework')
    capture(FRAMEWORK / 'tooling/business_logic.py', 'framework')
    for kind in PACKAGES:
        capture(package_for(kind) / 'schema.json', 'framework')
    config = record(project / 'project.yaml', 'project')
    mapping = record(inside(project, MAP), 'map')
    for source in mapping['sources']:
        if source['digest'] is not None:
            if digest(capture(project / source['location'])) != source['digest']:
                raise RecordError('Source snapshot digest mismatch: ' + source['location'])
    records = catalog(project, reader=record)
    identities, source_ids = set(), {s['artifact_id'] for s in mapping['sources']}
    artifacts, traces, files = [], [], {}
    rows = ['# Specifications', '',
            'Generated copies of all retained document revisions, including drafts and historical errors.',
            'Use canonical work-item reports for checks and decisions; this index grants no approval.', '',
            '| Artifact | Revision | Recorded status | View |', '| --- | --- | --- | --- |']
    for header, path, document in records:
        identity = (header['artifact_id'], header['revision'])
        if identity in identities or identity[0] in source_ids:
            raise RecordError('Conflicting canonical/source identity: ' + str(identity))
        identities.add(identity)
        if header.get('product') != config['product'] or header['artifact_type'] not in PACKAGES:
            raise RecordError('Projection requires a supported package for this product: ' + str(path))
        relative = path.relative_to(project).as_posix()
        location = 'projection/specifications/' + path.relative_to(project / 'workspace/artifacts').as_posix()
        projection_path(project, location)
        data = captured[('project', relative)]
        reference = {'artifact_id': identity[0], 'revision': identity[1]}
        canonical = {'root': 'project', 'location': relative, 'digest': digest(data)}
        view = {**canonical, 'location': location}
        artifacts.append({'ref': reference, 'artifact_type': header['artifact_type'],
                          'status': header.get('status'), 'canonical': canonical, 'view': view})
        # Preserve even invalid draft links. Package/L3 evidence, not rendering, determines validity.
        traces.append({'ref': reference, 'links': header.get('traceability')})
        files[location] = data.decode('utf-8')
        for entry, block in representations(document):
            if block.get('format') == 'dmn/1.1-table':
                native_path = companion_path(path, document, entry, block)
                native_bytes = capture(native_path)
                if digest(native_bytes) != block['digest']:
                    raise RecordError('DMN companion changed: ' + str(native_path))
                native_location = str(Path(location).parent / block['file']).replace('\\', '/')
                projection_path(project, native_location)
                files[native_location] = native_bytes.decode('utf-8')
        body = document.get(header['artifact_type'], {})
        if not isinstance(body, dict):
            body = {}
        native_format = body.get('format')
        extension = {'json-schema/2020-12': '.schema.json', 'openapi/3.1.2': '.openapi.json',
                     'asyncapi/3.0.0': '.asyncapi.json', 'dtcg/2025.10': '.tokens.json',
                     'gherkin/29': '.feature'}.get(native_format if isinstance(native_format, str) else None)
        if extension and isinstance(body.get('content'), str):
            native_location = location.removesuffix('.yaml') + extension
            projection_path(project, native_location)
            files[native_location] = body['content']
        cells = [str(v).translate(str.maketrans({'|': '\\|', '`': '\\`', '[': '\\[', ']': '\\]',
                                               '\n': ' ', '\r': ' '}))
                 for v in (*identity, header.get('status'))]
        rows.append('| ' + ' | '.join(cells) + ' | [YAML](' + quote(location.removeprefix('projection/specifications/')) + ') |')
    inventory = {'product': config['product'], 'sources': sorted(mapping['sources'],
                 key=lambda s: (s['artifact_id'], s['revision'] or '')), 'artifacts': artifacts}
    coverage = []
    for work in mapping['work_items']:
        claims = coverage_claims(mapping, work['work_item'])
        if not claims:
            continue
        report_path = project / 'workspace/work-items' / work['work_item'] / 'report.yaml'
        report_bytes = capture(report_path)
        report_ref = {'root': 'project', 'location': report_path.relative_to(project).as_posix(),
                      'digest': digest(report_bytes)}
        coverage.extend({'work_item': work['work_item'], 'source_ref': h['source_ref'],
                         'covered_by': h['covered_by'], 'report': report_ref} for h in claims)
    links = {'product': config['product'], 'artifacts': traces, 'coverage': coverage}
    for location, value in zip(VIEW_RECORDS, (inventory, links)):
        files[location] = render(validate(VIEW_RECORDS[location], value))
    files[INDEX] = '\n'.join(rows) + '\n'
    references = [{'root': root, 'location': location, 'digest': digest(data)}
                  for (root, location), data in sorted(captured.items())]
    manifest = {'format': 'ai-pdlc-projection/0.1', 'product': config['product'],
                'scope': 'retained-document-revisions', 'generator': 'tooling/trace_catalog.py',
                'input_refs': [r for r in references if r['root'] == 'project'],
                'rule_refs': [r for r in references if r['root'] == 'framework'],
                'outputs': [{'root': 'project', 'location': location, 'digest': digest(text.encode('utf-8'))}
                            for location, text in sorted(files.items())]}
    files[MANIFEST] = render(validate('projection_manifest', manifest))
    for reference in references:
        resolve_pin(project, reference)
    if [p for _, p, _ in records] != sorted((project / 'workspace/artifacts').glob('*/*.yaml')):
        raise RecordError('Canonical inventory changed while preparing projection.')
    return files, manifest


def rebuild_projection(project, *, check=False):
    project = Path(project).resolve()
    if not (project / 'project.yaml').is_file():
        raise RecordError('Initialize project.yaml before building views.')
    with project_lock(project):
        if any((project / 'workspace/work-items').glob('*/deltas/CRP-*.apply.yaml')):
            raise RecordError('Recover pending agent writes before building views.')
        files, manifest = projection_plan(project)
        paths = {name: projection_path(project, name) for name in files}
        changed = [name for name, path in paths.items()
                   if not path.exists() or path.read_bytes() != files[name].encode('utf-8')]
        if check:
            return {'status': 'stale' if changed else 'current', 'changed': sorted(changed)}
        old = load('projection_manifest', paths[MANIFEST]) if paths[MANIFEST].exists() else None
        prior = {}
        for reference in old['outputs'] if old else []:
            name = reference['location']
            if reference['root'] != 'project' or name == MANIFEST or name in prior:
                raise RecordError('Invalid or duplicate managed output: ' + name)
            projection_path(project, name)
            prior[name] = reference['digest']
        # Refuse unrelated/manual files. Planned bytes also permit retry after interrupted publication.
        for name in sorted((set(files) | set(prior)) - {MANIFEST}):
            path = projection_path(project, name)
            if path.exists():
                actual = digest(path.read_bytes())
                planned = digest(files[name].encode('utf-8')) if name in files else None
                if actual not in (prior.get(name), planned):
                    raise RecordError('Projection file has unrecognized edits: ' + name)
        for reference in manifest['input_refs'] + manifest['rule_refs']:
            resolve_pin(project, reference)
        for name in changed:
            if name != MANIFEST:
                atomic_text(paths[name], files[name])
        removed = sorted(set(prior) - set(files))
        for name in removed:
            path = projection_path(project, name)
            if path.exists():
                path.unlink()
        # Last publication marker; readers must check it. Individual files are atomic, the set is not.
        if MANIFEST in changed:
            atomic_text(paths[MANIFEST], files[MANIFEST])
        return {'status': 'rebuilt' if changed or removed else 'unchanged',
                'manifest': pin(project, paths[MANIFEST]), 'removed': removed}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('artifact', type=Path, nargs='?')
    parser.add_argument('--output', type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--rebuild', action='store_true', help='Rebuild documentation views without reasoning.')
    modes.add_argument('--check-projection', action='store_true', help='Check view freshness without publishing.')
    args = parser.parse_args()
    if args.rebuild or args.check_projection:
        if args.artifact or args.output:
            parser.error('Projection modes do not take an artifact or --output.')
        try:
            result = rebuild_projection(args.project, check=args.check_projection)
            print(render(result), end='')
            return 1 if result['status'] == 'stale' else 0
        except Exception as exc:
            print(render({'status': 'error', 'message': str(exc)}), end='')
            return 2
    if args.artifact is None:
        parser.error('Supply an artifact for L3, or select a projection mode.')
    report = validate_links(args.project, args.artifact)
    if args.output:
        immutable(args.output, render(report))
    else:
        print(render(report), end='')
    return 2 if report['execution'] != 'completed' else 0 if report['result'] == 'pass' else 1


if __name__ == '__main__':
    raise SystemExit(main())
