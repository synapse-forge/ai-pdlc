"""Retain local UTF-8 sources and exact line fragments; no semantic classification."""

import argparse
import json
from pathlib import Path
import re

from validate_records import RecordError, digest, inside, load, save, validate


MAP = 'workspace/context-packs/maps/source-processing.yaml'


def next_id(prefix, identities):
    numbers = [int(value[len(prefix):]) for value in identities
               if re.fullmatch(re.escape(prefix) + r'\d+', value)]
    return f'{prefix}{max(numbers, default=0) + 1:04d}'


def ref_key(reference):
    return (reference['artifact_id'], reference['revision'], reference.get('element_id'))


def source_ref(source, fragment=None):
    result = {key: source[key] for key in ('artifact_id', 'revision')}
    if fragment:
        result['element_id'] = fragment['element_id']
    return result


def discover(directory, exclusions=()):
    """Inventory a folder deterministically; binary/extraction support is never inferred."""
    root = Path(directory).resolve()
    if not root.is_dir():
        raise RecordError('Source directory does not exist.')
    excluded = set(exclusions)
    files, seen = [], set()
    for path in sorted(root.rglob('*')):
        if path.is_symlink() or path.resolve() != path:
            raise RecordError('Source folder inventory does not follow symlinks/junctions: ' + str(path))
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        seen.add(relative)
        if relative in excluded:
            continue
        data = path.read_bytes()
        try:
            text = data.decode('utf-8')
            supported = bool(text.splitlines()) and '\x00' not in text and path.suffix.lower() not in ('.pdf', '.docx', '.xlsx', '.pptx')
        except UnicodeError:
            supported = False
        files.append({'location': str(path), 'digest': digest(data),
                      'status': 'supported_utf8' if supported else 'unsupported',
                      'reason': 'Exact text intake; code is raw evidence, not static analysis.' if supported else 'Requires a separate extraction step or explicit exclusion.'})
    if excluded - seen:
        raise RecordError('Excluded paths are not present in the source folder: ' + ', '.join(sorted(excluded - seen)))
    return {'files': files, 'excluded': sorted(excluded)}


def intake(project, assignment, selected_refs=None):
    project = Path(project).resolve()
    validate('assignment', assignment)
    if assignment.get('resumes_deferrals') and selected_refs is None:
        raise RecordError('Continuation intake requires deferred scope validated by Orchestration.')
    map_path = inside(project, MAP)
    mapping = load('map', map_path) if map_path.exists() else {'sources': [], 'groups': [], 'work_items': []}
    existing = [entry for entry in mapping['work_items'] if entry['work_item'] == assignment['work_item']]
    if existing:
        # Scope changes require an explicit new/revised work item, not silent reindexing.
        expected = {entry['digest'] for entry in assignment['scope']['sources']}
        assigned = {r['revision'] for r in existing[0]['analysis_scope']}
        accounted = assigned | set(existing[0]['unavailable']) | set(existing[0]['unsupported'])
        if expected != accounted:
            raise RecordError('Source scope changed; reassessment and explicit reindexing are required.')
        if selected_refs is not None and {ref_key(r) for r in selected_refs} != {ref_key(r) for r in existing[0]['analysis_scope']}:
            raise RecordError('Deferred continuation scope changed; reconcile explicitly.')
        if not existing[0]['unavailable']:
            return mapping
        # No model dispatch occurs while intake is incomplete; retry the same pinned scope.
        mapping['work_items'].remove(existing[0])
    state = {'work_item': assignment['work_item'], 'analysis_scope': [], 'unexamined': [],
             'unavailable': [], 'unsupported': [], 'handling': []}
    used = {s['artifact_id'] for s in mapping['sources']}
    used.update(p.name for p in (project / 'workspace/sources').glob('SRC-*') if p.is_dir())
    for artifact in (project / 'workspace/artifacts').glob('*/*.yaml'):
        from validate_records import read
        used.add(read(artifact)['header']['artifact_id'])
    for supplied in assignment['scope']['sources']:
        prior = [s for s in mapping['sources'] if s.get('origin') == supplied['location']]
        identities = {s['artifact_id'] for s in prior}
        if len(identities) > 1:
            raise RecordError('Ambiguous source origin: ' + supplied['location'])
        identity = next(iter(identities)) if identities else next_id('SRC-', used)
        used.add(identity)
        try:
            if selected_refs is not None:
                retained = [s for s in prior if s['digest'] == supplied['digest']]
                if len(retained) != 1:
                    raise RecordError('Deferred source snapshot is missing or ambiguous.')
                original = inside(project, retained[0]['location'])
            else:
                original = Path(supplied['location'])
            if not original.is_absolute():
                original = inside(project, supplied['location'])
            data = original.read_bytes()
        except OSError:
            if not prior:
                mapping['sources'].append({'artifact_id': identity, 'revision': None, 'digest': None,
                                           'location': supplied['location'], 'origin': supplied['location'],
                                           'authority': None, 'status': None, 'fragments': []})
            state['unavailable'].append(supplied['digest'])
            continue
        content_digest = digest(data)
        if content_digest != supplied['digest']:
            raise RecordError('Source changed before intake: ' + supplied['location'])
        matches = [s for s in prior if s['digest'] == content_digest]
        if len(matches) > 1:
            raise RecordError('Ambiguous source digest: ' + content_digest)
        if matches:
            source = matches[0]
            if not source['fragments']:
                state['unsupported'].append(content_digest)
                continue
        else:
            mapping['sources'] = [s for s in mapping['sources'] if not (s['artifact_id'] == identity and s['revision'] is None)]
            relative = f'workspace/sources/{identity}/{content_digest[7:]}.txt'
            target = inside(project, relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and target.read_bytes() != data:
                raise RecordError('Source snapshot collision: ' + relative)
            if not target.exists():
                with target.open('xb') as stream:
                    stream.write(data)
            try:
                text = data.decode('utf-8')
                if '\x00' in text or original.suffix.lower() in ('.pdf', '.docx', '.xlsx', '.pptx'):
                    raise ValueError('Binary input')
            except (UnicodeError, ValueError):
                mapping['sources'].append({'artifact_id': identity, 'revision': content_digest, 'digest': content_digest,
                                           'location': relative, 'origin': supplied['location'], 'authority': None, 'status': None, 'fragments': []})
                state['unsupported'].append(content_digest)
                continue
            count = len(text.splitlines())
            if not count:
                mapping['sources'].append({'artifact_id': identity, 'revision': content_digest, 'digest': content_digest,
                                           'location': relative, 'origin': supplied['location'], 'authority': None, 'status': None, 'fragments': []})
                state['unsupported'].append(content_digest)
                continue
            size = assignment['limits']['fragment_lines']
            # A changed version gets fresh fragment IDs; line positions do not prove semantic identity.
            retained_ids = {f['element_id'] for s in prior for f in s['fragments']}
            fragments = []
            for start in range(1, count + 1, size):
                fragment_id = next_id('E-', retained_ids)
                retained_ids.add(fragment_id)
                fragments.append({'element_id': fragment_id,
                                  'locator': {'start_line': start, 'end_line': min(start + size - 1, count)}})
            source = {'artifact_id': identity, 'revision': content_digest, 'digest': content_digest,
                      'location': relative, 'origin': supplied['location'], 'authority': None, 'status': None, 'fragments': fragments}
            mapping['sources'].append(source)
        for fragment in source['fragments']:
            reference = source_ref(source, fragment)
            if reference not in state['analysis_scope']:
                state['analysis_scope'].append(reference)
    if selected_refs is not None:
        selected = {ref_key(r) for r in selected_refs}
        if not selected or not selected <= {ref_key(r) for r in state['analysis_scope']}:
            raise RecordError('Deferred fragments are not present in the retained intake scope.')
        state['analysis_scope'] = [r for r in state['analysis_scope'] if ref_key(r) in selected]
    state['unexamined'] = list(state['analysis_scope'])
    mapping['work_items'].append(state)
    save(map_path, mapping, 'map')
    return mapping


def excerpt(project, mapping, reference):
    matches = [s for s in mapping['sources']
               if (s['artifact_id'], s['revision']) == ref_key(reference)[:2]]
    if len(matches) != 1:
        raise RecordError('Source identity/version is absent or ambiguous: ' + str(reference))
    source = matches[0]
    data = inside(project, source['location']).read_bytes()
    if digest(data) != source['digest']:
        raise RecordError('Source snapshot digest mismatch: ' + source['location'])
    lines = data.decode('utf-8').splitlines(keepends=True)
    if reference.get('element_id'):
        fragments = [f for f in source['fragments'] if f['element_id'] == reference['element_id']]
        if len(fragments) != 1:
            raise RecordError('Unknown or ambiguous fragment: ' + str(reference))
        locator = fragments[0]['locator']
    else:
        locator = {'start_line': 1, 'end_line': len(lines)}
    start, end = locator['start_line'], locator['end_line']
    if not 1 <= start <= end <= len(lines):
        raise RecordError('Invalid source locator: ' + str(locator))
    return {'ref': reference, 'locator': locator, 'text': ''.join(lines[start - 1:end]),
            'authority': source['authority'], 'status': source['status']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('assignment', type=Path)
    args = parser.parse_args()
    try:
        result = intake(args.project, load('assignment', args.assignment))
        print(json.dumps({'execution': 'completed', 'sources': len(result['sources']),
                          'map': MAP, 'scope': 'indexing only; gates belong to the controller'}))
        return 0
    except Exception as exc:
        print(json.dumps({'execution': 'tool_error', 'message': str(exc)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
