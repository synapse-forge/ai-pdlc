"""Create project/first-assignment records from explicit inputs; never run agents."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import yaml
from jsonschema import SchemaError, ValidationError
from referencing.exceptions import Unresolvable

from orchestrate import collect_configuration, work_paths
from validate_records import (RecordError, digest, immutable, inside, read, render,
                              project_lock, resolve_pin, validate)


def content_pin(location, content):
    return {'root': 'project', 'location': location, 'digest': digest(content.encode('utf-8'))}


def record_text(value):
    # Object-key order in supplied YAML must not change installed bytes or pins.
    return render(json.loads(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)))


def derived(record, key, value, label):
    if key in record and record[key] != value:
        raise RecordError('Supplied ' + label + ' differs from the computed value.')
    record[key] = value


def prepare_assignment(assignment, base, risk_content, *, retained_sources=False):
    assignment = deepcopy(assignment)
    if not isinstance(assignment, dict):
        raise RecordError('assignment must be an object.')
    derived(assignment, 'risk_ref', content_pin('workspace/risks/risk-register.yaml', risk_content), 'risk_ref')
    scope = assignment.get('scope')
    sources = scope.get('sources') if isinstance(scope, dict) else None
    if isinstance(sources, list):
        for source in sources:
            if not isinstance(source, dict) or not isinstance(source.get('location'), str):
                continue  # Report structural errors through the existing assignment schema.
            path = (base / source['location']).resolve()
            if not retained_sources:
                derived(source, 'digest', digest(path.read_bytes()), 'source digest: ' + str(path))
            # Continuations keep explicit old pins; Orchestration validates them
            # against the linked retained sources before accepting the assignment.
            source['location'] = str(path)
    baseline = assignment.get('baseline')
    if isinstance(baseline, dict) and isinstance(baseline.get('repository'), str):
        repository = (base / baseline['repository']).resolve()
        revision = baseline.get('commit', 'HEAD')
        if not isinstance(revision, str) or not revision:
            raise RecordError('baseline.commit must identify a Git commit.')
        result = subprocess.run(
            ['git', '-C', str(repository), 'rev-parse', '--verify', '--end-of-options', revision + '^{commit}'],
            capture_output=True, text=True, timeout=10)
        if result.returncode:
            raise RecordError('Cannot resolve baseline commit in ' + str(repository))
        baseline.update(repository=str(repository), commit=result.stdout.strip())
    return assignment


def initialize(project, *, product, adoption_mode, policy, authority, risk_register, assignment, base_dir=None):
    project = Path(project).resolve()
    base = Path(base_dir).resolve() if base_dir is not None else Path.cwd()
    records = {'policy.yaml': ('policy', policy), 'authority.yaml': ('authority', authority),
               'workspace/risks/risk-register.yaml': ('risk_register', risk_register)}
    errors = []
    for location, (kind, value) in records.items():
        try:
            validate(kind, value)
        except RecordError as exc:
            errors.append(location + ': ' + str(exc))
    if errors:
        raise RecordError('\n'.join(errors))
    files = {location: record_text(value) for location, (_, value) in records.items()}
    assignment = prepare_assignment(assignment, base, files['workspace/risks/risk-register.yaml'])
    config = {'product': product, 'adoption_mode': adoption_mode,
              'policies': content_pin('policy.yaml', files['policy.yaml']),
              'authority_refs': [content_pin('authority.yaml', files['authority.yaml'])]}
    for kind, value in (('project', config), ('assignment', assignment)):
        try:
            validate(kind, value)
        except RecordError as exc:
            errors.append(kind + ': ' + str(exc))
    if errors:
        raise RecordError('\n'.join(errors))
    work_item = assignment['work_item']
    _, assignment_path, _ = work_paths(project, work_item)
    files['project.yaml'] = record_text(config)
    files[assignment_path.relative_to(project).as_posix()] = record_text(assignment)
    files['README.md'] = (
        '# ' + product + ' — AI-PDLC\n\n'
        'Project state initialized by `tooling/init_project.py`.\n\n'
        '- `project.yaml` pins the project policy and named human authority records.\n'
        '- `workspace/` retains canonical artifacts, source snapshots, findings, decisions and verification evidence.\n'
        '- `projection/` contains rebuildable views of retained records; edit their canonical owners.\n'
        '- Initialization creates configuration and the first assignment only; it does not process sources or approve results.\n'
        '- Intake creates source snapshots and the processing map; agents create canonical candidates, exchanges and work-item reports.\n'
        '- L0-L3 evidence is stored in `workspace/evaluations/reports/`; L4 evidence remains in the verifier exchange, referenced from the work-item report.\n'
        '- A completed conversion rebuilds `projection/`; its manifest pins inputs and generated files. Check freshness before using a view.\n'
        '- Version canonical records and decisions in Git; preserve referenced source and artifact revisions.\n\n'
        'First assignment: `workspace/work-items/' + work_item + '/description.yaml`.\n'
        'Run `tooling/orchestrate.py <this-project-folder> ' + work_item + '` from the framework.\n'
        'Check views with `tooling/trace_catalog.py <this-project-folder> --check-projection`.\n')

    # Validate exactly the bytes to be installed using the runtime's existing
    # cross-record checks. Temporary records are removed even on failure.
    dependencies = list(assignment['scope']['context_refs'])
    dependencies.extend(e['counter'] for e in assignment['executors'].values() if e and e['counter'] is not None)
    with tempfile.TemporaryDirectory(prefix='aipdlc-init-check-') as temporary:
        staging = Path(temporary)
        for location, content in files.items():
            immutable(inside(staging, location), content)
        for reference in dependencies:
            if reference['root'] == 'project' and reference['location'] in files:
                resolve_pin(staging, reference)
            else:
                path = resolve_pin(project, reference)
                if reference['root'] == 'project':
                    target = inside(staging, reference['location'])
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(path.read_bytes())
                    resolve_pin(staging, reference)
        collect_configuration(staging, work_item)

    def pending_files():
        pending = []
        conflicts = []
        for location, content in files.items():
            path = inside(project, location)
            if path.exists():
                if not path.is_file() or path.read_bytes() != content.encode('utf-8'):
                    conflicts.append(location)
            else:
                pending.append(location)
        if conflicts:
            raise RecordError('Initialization would change existing files: ' + ', '.join(conflicts))
        return pending

    created = pending_files()
    if created:
        # Reuse the same writer lock as orchestration; recheck every destination
        # before creating any file. Existing runtime records are never reset.
        with project_lock(project):
            created = pending_files()
            for location in created:
                immutable(inside(project, location), files[location])
    return {'status': 'initialized' if created else 'unchanged', 'project': str(project),
            'work_item': work_item, 'created': created, 'files': list(files)}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('--product', required=True)
    parser.add_argument('--adoption-mode', required=True)
    for name in ('policy', 'authority', 'risk-register', 'assignment'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        result = initialize(args.project, product=args.product, adoption_mode=args.adoption_mode,
                            policy=read(args.policy), authority=read(args.authority),
                            risk_register=read(args.risk_register), assignment=read(args.assignment),
                            base_dir=args.assignment.resolve().parent)
    except (ValueError, OSError, yaml.YAMLError, subprocess.SubprocessError,
            SchemaError, ValidationError, Unresolvable) as exc:
        print(render({'status': 'error', 'detail': str(exc)}), end='')
        return 2
    print(render(result), end='')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
