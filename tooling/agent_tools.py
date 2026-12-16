"""Deterministic persistence, identity and validation tools used by documentation agents."""

from copy import deepcopy
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from platform import python_version
import re

from source_intake import MAP, next_id, excerpt
from trace_catalog import catalog, decision_sources, element_ids, validate_links, coverage_outputs
from validate_artifact import validate_artifact
from business_logic import representations, companion_bytes, companion_path, runtime_identity
from validate_records import (FRAMEWORK, RecordError, atomic_text, digest, immutable,
                              inside, load, pin, read, render, resolve_pin, save, validate, package_for, PRODUCERS, PACKAGES)

def now():
    return datetime.now(timezone.utc).isoformat()


def latest_outputs(report):
    result = {}
    for output in report['outputs']:
        result[output['artifact_id']] = output
    return list(result.values())


def next_revision(project, identity):
    versions = [h['revision'] for h, _, _ in catalog(project) if h['artifact_id'] == identity]
    for path in (project / 'workspace/work-items').glob('*/deltas/approval-*.yaml'):
        header = read(path)['header']
        if header['artifact_id'] == identity:
            versions.append(header['revision'])
    if not all(v.isdigit() for v in versions):
        raise RecordError('Nonnumeric revision requires explicit owner versioning.')
    return str(max(map(int, versions), default=0) + 1)


def transaction(project, path, data=None):
    if data is not None:
        validate('transaction', data)
        immutable(path, render(data))
    data = load('transaction', path)
    report_location = (path.parent.parent / 'report.yaml').relative_to(project).as_posix()
    writes = {entry['location']: entry for entry in data['writes']}
    if len(writes) != len(data['writes']):
        raise RecordError('Duplicate transaction destination.')
    # A companion write is permitted only when a canonical YAML write references
    # its exact owner/path/hash. A model never chooses an arbitrary output path.
    permitted_companions = {}
    from checks_preflight import parse_yaml
    for location, entry in writes.items():
        if location.startswith('workspace/artifacts/') and location.endswith('.yaml'):
            document = parse_yaml(entry['content'])[0]
            for owner, block in representations(document):
                if block.get('format') == 'dmn/1.1-table':
                    native_target = companion_path(project / location, document, owner, block)
                    permitted_companions[native_target.relative_to(project).as_posix()] = block['digest']
    for location, entry in writes.items():
        folders = '|'.join(re.escape(PACKAGES[kind]) for kind in PRODUCERS)
        companion = location in permitted_companions and digest(entry['content'].encode('utf-8')) == permitted_companions[location]
        if location not in (MAP, report_location) and not companion and not re.fullmatch(r'workspace/artifacts/(' + folders + r')/[a-z0-9-]+-r[0-9]+\.yaml', location):
            raise RecordError('Transaction writes outside the route: ' + location)
        target = inside(project, location)
        current = digest(target.read_bytes()) if target.exists() else None
        if current not in (entry['before'], digest(entry['content'].encode('utf-8'))):
            raise RecordError('Concurrent edit blocks recovery: ' + location)
    for reference in data['basis']:
        if reference['root'] == 'project' and reference['location'] in writes:
            if reference['digest'] != writes[reference['location']]['before']:
                raise RecordError('Transaction input does not match previous bytes.')
        else:
            resolve_pin(project, reference)
    for location, entry in writes.items():
        target = inside(project, location)
        if not target.exists() or target.read_bytes() != entry['content'].encode('utf-8'):
            atomic_text(target, entry['content'])
    path.unlink()


def local_ids(document, previous, reserved=()):
    known = set(element_ids(previous)) if previous else set()
    seen, replacements = set(), {}
    for identity in element_ids(document):
        if identity in seen:
            raise RecordError('Duplicate local identity in model response: ' + identity)
        seen.add(identity)
        if identity not in known:
            if not re.fullmatch(r'new:[A-Za-z0-9_-]+', identity):
                raise RecordError('New local identities must use new:<label>: ' + identity)
            replacements[identity] = next_id('E-', known | set(reserved) | set(replacements.values()))
    reference_fields = {'id', 'actor', 'branches_from', 'postconditions', 'resumes_at', 'element_id', 'from',
                        'entity', 'source', 'target', 'selected_option', 'depends_on'}
    def replace(value, field=None):
        if isinstance(value, dict):
            return {k: replace(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [replace(v, field) for v in value]
        return replacements.get(value, value) if field in reference_fields and isinstance(value, str) else value
    body = document['header']['artifact_type']
    result = {'header': deepcopy(document['header']), body: replace(document[body])}
    for link in result['header']['traceability']:
        # Target element_id is external; only from identifies a local element.
        if isinstance(link.get('from'), str):
            link['from'] = replacements.get(link['from'], link['from'])
    return result


def cached_check(project, report, name, output):
    scope = [{'artifact_id': output['artifact_id'], 'revision': output['revision']}]
    for entry in reversed(report['checks']):
        if entry['check'] != name or entry['scope'] != scope:
            continue
        try:
            evidence = read(resolve_pin(project, entry['evidence_refs'][0]))
            for reference in entry['input_refs'] + entry['rule_refs']:
                resolve_pin(project, reference)
            if name == 'L3':
                expected_catalog = [pin(project, p) for _, p, _ in catalog(project)]
                if '/deltas/approval-' in output['location']:
                    expected_catalog += [pin(project, inside(project, o['location'])) for o in report.get('approval_candidates', [])]
                if evidence['catalog_refs'] != expected_catalog:
                    continue
                if evidence.get('decision_refs', []) != [r for r, _, _, _ in decision_sources(project)]:
                    continue
                executor = evidence['local_executor']
                if executor['python'] != python_version() or any(version(k) != v for k, v in executor['dependencies'].items()):
                    continue
            else:
                executor = evidence['executor']
                if executor['python'] != python_version() or any(version(k) != v for k, v in executor['dependencies'].items()):
                    continue
                for reference in executor['source_refs']:
                    if digest(Path(reference['location']).read_bytes()) != reference['digest']:
                        raise RecordError('Validator changed.')
                for reference in evidence['input_refs'] + evidence['rule_refs']:
                    if digest(Path(reference['location']).read_bytes()) != reference['digest']:
                        raise RecordError('Native input or rule changed.')
            if executor.get('business_logic') is not None and executor['business_logic'] != runtime_identity():
                continue
            return evidence
        except (OSError, ValueError, KeyError):
            continue
    return None


def run_checks(project, folder, report, outputs=None):
    evidence = []
    results = []
    for output in latest_outputs(report) if outputs is None else outputs:
        path = inside(project, output['location'])
        if digest(path.read_bytes()) != output['digest']:
            raise RecordError('Returned candidate changed without a new revision.')
        package = package_for(read(path)['header']['artifact_type'])
        local = cached_check(project, report, 'L0-L2', output) or validate_artifact(package, path)
        trace = cached_check(project, report, 'L3', output) or validate_links(project, path, local_report=local)
        for name, result in (('L0-L2', local), ('L3', trace)):
            text = render(result)
            location = project / 'workspace/evaluations/reports' / (name.lower() + '-' + digest(text.encode('utf-8'))[7:] + '.json')
            immutable(location, text)
            evidence.append(pin(project, location))
            if name == 'L0-L2':
                result_value = result['local_result']
                refs = [pin(project, path)]
                rules = [pin(FRAMEWORK, package / n, 'framework') for n in ('schema.json', 'checks.yaml', 'checks-schema.json')]
            else:
                result_value = result['result']
                refs, rules = result['input_refs'], result['rule_refs']
            if result['execution'] == 'completed' and result_value is not None:
                entry = {'check': name, 'scope': [{'artifact_id': output['artifact_id'], 'revision': output['revision']}],
                         'input_refs': refs, 'rule_refs': rules, 'executor': 'tooling/' + name,
                         'result': result_value, 'evidence_refs': [pin(project, location)]}
                if entry not in report['checks']:
                    report['checks'].append(entry)
                results.append(result_value)
            else:
                results.append('missing_l3' if name == 'L3' else 'missing_l2')
    save(folder / 'report.yaml', report, 'report')
    return results, evidence


def check_coverage(project, folder, report, mapping, claims):
    """Record mechanical resolution separately from the semantic coverage verdict."""
    if not claims:
        return []
    refs = [pin(project, project / MAP)]
    scope = []
    for claim in claims:
        excerpt(project, mapping, claim['source_ref'])
        source = next(s for s in mapping['sources'] if
                      (s['artifact_id'], s['revision']) == (claim['source_ref']['artifact_id'], claim['source_ref']['revision']))
        refs.append(pin(project, inside(project, source['location'])))
        scope.extend([claim['source_ref'], *claim['covered_by']])
    refs.extend(pin(project, inside(project, o['location'])) for o in coverage_outputs(project, claims))
    rules = [pin(FRAMEWORK, FRAMEWORK / name, 'framework') for name in (
        'tooling/agent_tools.py', 'tooling/trace_catalog.py', 'tooling/source_intake.py',
        'tooling/validate_records.py', 'schemas/records.schema.json', 'methodology/traceability.md')]
    evidence = {'execution': 'completed', 'result': 'pass', 'claims': claims,
                'input_refs': refs, 'rule_refs': rules}
    text = render(evidence)
    path = project / 'workspace/evaluations/reports' / ('l3-coverage-' + digest(text.encode('utf-8'))[7:] + '.json')
    immutable(path, text)
    reference = pin(project, path)
    entry = {'check': 'L3-coverage', 'scope': scope, 'input_refs': refs, 'rule_refs': rules,
             'executor': 'tooling/L3-coverage', 'result': 'pass', 'evidence_refs': [reference]}
    if entry not in report['checks']:
        report['checks'].append(entry)
    save(folder / 'report.yaml', report, 'report')
    return [reference]
