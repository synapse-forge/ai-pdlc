"""Execute package preflight and artifact L0-L2; never approve an artifact."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
from platform import python_version
import re
import sys
from urllib.parse import unquote

import yaml
from jsonschema import Draft202012Validator, FormatChecker, SchemaError, ValidationError
from referencing import Registry
from referencing.exceptions import Unresolvable

from checks_preflight import ConfigurationError, parse_yaml, unique_mapping, validate_configuration, package_registry


UNKNOWN = object()
PRECEDENCE = {'pass': 0, 'review': 1, 'incomplete': 2, 'error': 3}


@dataclass
class Value:
    value: object
    path: str
    owner: str | None = None


def select(base, path):
    """Selectors are preflighted. Missing optional properties select nothing."""
    nodes = [base]
    for token in re.findall(r'[A-Za-z_][A-Za-z0-9_]*|\[\*\]', path):
        following = []
        for node in nodes:
            value = node.value
            if value is UNKNOWN or value is None:
                following.append(Value(UNKNOWN, node.path, node.owner))
                continue
            owner = value.get('id', node.owner) if isinstance(value, dict) else node.owner
            if token == '[*]':
                if isinstance(value, list):
                    following.extend(Value(v, f'{node.path}[{i}]', owner) for i, v in enumerate(value))
            elif isinstance(value, dict) and token in value:
                following.append(Value(value[token], node.path + '.' + token, owner))
        nodes = following
    for node in nodes:
        if isinstance(node.value, dict) and 'id' in node.value:
            node.owner = node.value['id']
    return nodes


def unknown(value):
    return value is UNKNOWN or value is None


def scalar_key(value):
    # JSON booleans are distinct from numbers (Python equates True and 1).
    return ('bool' if isinstance(value, bool) else 'number' if isinstance(value, (int, float))
            else 'string', value)


def finding(status, node, message):
    return {'result': status, 'path': node.path,
            'element_ids': [node.owner] if node.owner else [], 'message': message}


def outcome(check, findings):
    return {'check': check, 'level': 'L2',
            'result': max((f['result'] for f in findings), key=PRECEDENCE.get, default='pass'),
            'findings': findings}


def documented_unknowns(base, check):
    roots, root_ids = select(base, check['root']), select(base, check['root_id'])
    issues = select(base, check['issues'])
    if not roots or not root_ids or unknown(roots[0].value) or unknown(root_ids[0].value):
        return [finding('incomplete', base, 'Root or root identity is unknown.')]
    root = roots[0]
    index = defaultdict(list)
    nulls = []

    def walk(node, owner, relative):
        value = node.value
        if isinstance(value, dict):
            if 'id' in value:
                owner, relative = value['id'], ''
                if not any(existing is value for existing in index[owner]):
                    index[owner].append(value)
            for key, child in value.items():
                walk(Value(child, node.path + '.' + key, owner), owner,
                     relative + '.' + key if relative else key)
        elif isinstance(value, list):
            for i, child in enumerate(value):
                walk(Value(child, f'{node.path}[{i}]', owner), owner, relative)
        elif value is None:
            nulls.append((owner, relative, node))

    root_id = root_ids[0].value
    index[root_id].append(root.value)
    walk(root, root_id, '')
    findings, covered = [], set()
    for item in issues:
        issue = item.value
        if unknown(issue):
            findings.append(finding('incomplete', item, 'Questions are unknown.'))
            continue
        target = index.get(issue['element_id'], [])
        field = issue.get('field')
        if not target:
            findings.append(finding('error', item, 'Question target does not exist: ' + issue['element_id']))
            continue
        if len(target) != 1:
            findings.append(finding('incomplete', item, 'Question target is ambiguous due to duplicate IDs.'))
            continue
        node = target[0]
        if field:
            for key in field.split('.'):
                if not isinstance(node, dict) or key not in node:
                    findings.append(finding('error', item, 'Question field does not resolve: ' + field))
                    break
                node = node[key]
            else:
                covered.add((issue['element_id'], field))
                findings.append(finding('incomplete', item, 'An unresolved question remains.'))
        else:
            findings.append(finding('incomplete', item, 'An unresolved question remains.'))
    for owner, field, node in nulls:
        status = 'incomplete' if (owner, field) in covered else 'error'
        findings.append(finding(status, node, 'Unknown field has a question.' if status == 'incomplete'
                                else 'Null requires a question for the exact owning ID and field: ' + field))
    return findings


def reachable_groups(base, check):
    roots = select(base, check['root'])
    groups = select(base, check['groups'])
    root = roots[0] if roots else Value(UNKNOWN, check['root'], base.owner)
    nodes = [root] + [n for n in groups if not unknown(n.value)]
    findings = [finding('incomplete', n, 'Groups are unknown.') for n in groups if unknown(n.value)]
    owners, unknown_members = defaultdict(set), set()
    edges = defaultdict(set)
    for i, node in enumerate(nodes):
        if isinstance(node.value, dict):
            identifiers = select(node, check['identifier'])
            node.owner = identifiers[0].value if identifiers else node.owner
        members = select(node, check['members'])
        for member in members:
            if unknown(member.value):
                unknown_members.add(i)
                findings.append(finding('incomplete', member, 'Group members are unknown.'))
            else:
                owners[scalar_key(member.value)].add(i)
    for member, groups_with_member in owners.items():
        if len(groups_with_member) > 1:
            for i in sorted(groups_with_member):
                findings.append(finding('error', nodes[i], 'Member has multiple group owners: ' + str(member[1])))
    possible_owners = set().union(*owners.values(), unknown_members)

    def destinations(link):
        if unknown(link.value):
            findings.append(finding('incomplete', link, 'Flow link is unknown.'))
            return possible_owners
        # A known member cannot be reassigned to an unknown-members group.
        return owners.get(scalar_key(link.value), unknown_members)

    for i, node in enumerate(nodes):
        if i:
            for link in select(node, check['attachments']):
                for owner in destinations(link):
                    edges[owner].add(i)
            for link in select(node, check['returns']):
                edges[i].update(destinations(link))
    reached, pending = {0}, [0]
    while pending:
        current = pending.pop()
        for target in sorted(edges[current] - reached):
            reached.add(target)
            pending.append(target)
    for i, node in enumerate(nodes[1:], 1):
        if i not in reached:
            findings.append(finding('error', node, 'Group is unreachable from root even through possible edges.'))
    return findings


def native_pointer(document, pointer):
    """Resolve an RFC 6901 pointer, without URI fetching or Python indexing shortcuts."""
    if pointer == '':
        return document
    if not pointer.startswith('/') or re.search(r'~(?![01])', pointer):
        raise ValueError('Invalid JSON Pointer: ' + pointer)
    value = document
    for token in pointer[1:].split('/'):
        token = token.replace('~1', '/').replace('~0', '~')
        if isinstance(value, list):
            if not re.fullmatch(r'0|[1-9][0-9]*', token):
                raise ValueError('Invalid array index in pointer: ' + pointer)
            value = value[int(token)]
        elif isinstance(value, dict):
            value = value[token]
        else:
            raise ValueError('Pointer traverses a scalar: ' + pointer)
    return value


def native_document(node):
    """Validate preserved native text and stable element bindings; never execute it."""
    body = node.value
    if unknown(body) or body.get('content') is None:
        return [finding('incomplete', node, 'Native content is unknown.')]
    profile, content = body['format'], body['content']
    findings = []
    try:
        if profile == 'gherkin/29':
            from gherkin.parser import Parser
            from gherkin.pickles.compiler import Compiler
            parsed = Parser().parse(content)
            feature = parsed.get('feature')
            if not feature:
                raise ValueError('A Gherkin Feature is required.')
            parsed['uri'] = 'retained.feature'
            Compiler().compile(parsed)
            scenarios = []

            def visit(children):
                for child in children:
                    if 'scenario' in child:
                        scenarios.append(child['scenario'])
                    if 'rule' in child:
                        visit(child['rule']['children'])

            visit(feature['children'])
            if not scenarios:
                raise ValueError('At least one scenario is required.')
            locators = [b['locator'] for b in body['bindings']]
            for scenario in scenarios:
                tags = [t['name'] for t in scenario['tags']]
                if sum(t in locators for t in tags) != 1:
                    raise ValueError('Each scenario needs exactly one stable binding tag.')
                if not scenario['steps']:
                    raise ValueError('A scenario cannot have an empty behavior.')
                if scenario.get('examples') and not any(e.get('tableBody') for e in scenario['examples']):
                    raise ValueError('Scenario Outline has no example rows.')
            for locator in locators:
                if sum(locator in [t['name'] for t in s['tags']] for s in scenarios) != 1:
                    raise ValueError('Binding tag must resolve to exactly one scenario: ' + locator)
            return findings
        native = json.loads(content, object_pairs_hook=unique_mapping,
                            parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Non-JSON number: ' + value)))
        for binding in body['bindings']:
            native_pointer(native, binding['locator'])
        if profile == 'json-schema/2020-12':
            if not isinstance(native, bool) and (not isinstance(native, dict) or native.get('$schema') != 'https://json-schema.org/draft/2020-12/schema'):
                raise ValueError('Data Schema requires a boolean schema or an explicit Draft 2020-12 object schema.')
            Draft202012Validator.check_schema(native)
            # Inspect only schema-bearing keywords, never examples/default values.
            mappings = ('$defs', 'properties', 'patternProperties', 'dependentSchemas')
            singles = ('additionalProperties', 'unevaluatedProperties', 'propertyNames', 'items',
                       'unevaluatedItems', 'contains', 'not', 'if', 'then', 'else', 'contentSchema')

            def inspect(schema, root=False, nested=False):
                if not isinstance(schema, dict):
                    return
                if (not root and '$id' in schema) or any(k in schema for k in ('$dynamicRef', '$dynamicAnchor', '$vocabulary')):
                    findings.append(finding('incomplete', node, 'Nested resource/dynamic/vocabulary resolution needs a supported adapter.'))
                nested = nested or (not root and '$id' in schema)
                reference = schema.get('$ref')
                if reference is not None and not nested:
                    if reference == '#':
                        pass
                    elif reference.startswith('#/'):
                        target = native_pointer(native, unquote(reference[1:]))
                        if not isinstance(target, (dict, bool)):
                            raise ValueError('Schema $ref targets a non-schema value: ' + reference)
                        Draft202012Validator.check_schema(target)
                    else:
                        findings.append(finding('incomplete', node, 'External or named-anchor schema dependency is not resolved: ' + reference))
                for key in mappings:
                    for child in schema.get(key, {}).values():
                        inspect(child, nested=nested)
                for key in singles:
                    inspect(schema.get(key), nested=nested)
                for key in ('allOf', 'anyOf', 'oneOf', 'prefixItems'):
                    for child in schema.get(key, []):
                        inspect(child, nested=nested)

            inspect(native, True)
        elif profile in ('openapi/3.1.2', 'asyncapi/3.0.0'):
            key, expected = ('openapi', '3.1.2') if profile.startswith('openapi') else ('asyncapi', '3.0.0')
            if not isinstance(native, dict) or native.get(key) != expected or not isinstance(native.get('info'), dict):
                raise ValueError('Native interface version/info does not match the declared profile.')
            findings.append(finding('incomplete', node, 'Full interface-standard validation is not installed; parsing and pointer resolution are not conformance.'))
        elif profile == 'dtcg/2025.10':
            if not isinstance(native, dict):
                raise ValueError('Design Tokens require a JSON object.')
            for binding in body['bindings']:
                token = native_pointer(native, binding['locator'])
                if not isinstance(token, dict) or '$value' not in token:
                    raise ValueError('A token binding must point to a native token with $value.')
            findings.append(finding('incomplete', node, 'Full DTCG type, alias and inheritance validation is not installed.'))
        else:
            findings.append(finding('incomplete', node, 'Unsupported native validation profile: ' + profile))
    except (ValueError, KeyError, IndexError, TypeError, SchemaError) as exc:
        findings.append(finding('error', node, str(exc)))
    except Exception as exc:
        # Gherkin reports parse failures using its own CompositeParserException.
        if type(exc).__module__.startswith('gherkin.'):
            findings.append(finding('error', node, str(exc)))
        else:
            raise
    return findings


def run_check(base, config, check, artifact_path=None):
    findings, op = [], check['operation']

    def collection(name):
        return [node for path in config['collections'][name] for node in select(base, path)]

    if op == 'business_logic':
        from business_logic import validate_block, companion_bytes, runtime_identity, json_value, representations
        for node in select(base, check['groups']):
            if not isinstance(node.value, dict):
                continue
            content = None
            try:
                if base.value['header']['artifact_type'] == 'metric':
                    entry = next(e for e, block in representations(base.value) if block is node.value)
                    names = {p['name'] for p in entry['inputs']}
                    if names != set(json_value(node.value['input_schema']).get('properties', {})):
                        findings.append(finding('error', node, 'Metric input names differ from the executable input contract.'))
                        continue
                if not runtime_identity().get('available'):
                    findings.append(finding('incomplete', node, 'Pinned business-logic dependencies are unavailable or changed.'))
                    continue
                if node.value['format'] == 'dmn/1.1-table' and artifact_path is not None:
                    _, data = companion_bytes(artifact_path, base.value, {'id': node.owner}, node.value)
                    content = data.decode('utf-8')
                findings.extend(finding(status, node, message) for status, message in validate_block(node.value, content))
            except OSError as exc:
                findings.append(finding('incomplete', node, 'Companion unavailable: ' + str(exc)))
            except NotImplementedError as exc:
                findings.append(finding('incomplete', node, str(exc)))
            except (ValueError, KeyError) as exc:
                findings.append(finding('error', node, str(exc)))
    elif op == 'native_document':
        for node in select(base, check['root']):
            findings.extend(native_document(node))
    elif op == 'unique':
        groups = defaultdict(list)
        for node in collection(check['values']):
            if unknown(node.value):
                findings.append(finding('incomplete', node, 'Collection contains unknown values.'))
            else:
                groups[scalar_key(node.value)].append(node)
        for duplicates in groups.values():
            if len(duplicates) > 1:
                findings.extend(finding('error', n, 'Duplicate ID: ' + str(n.value)) for n in duplicates)
    elif op == 'unique_by':
        seen = set()
        for record in select(base, check['records']):
            parts = [select(record, key) for key in check['keys']]
            if any(not part or unknown(part[0].value) for part in parts):
                findings.append(finding('incomplete', record, 'Record key is unknown.'))
                continue
            key = tuple(scalar_key(part[0].value) for part in parts)
            if key in seen:
                findings.append(finding('error', record, 'Duplicate record key.'))
            seen.add(key)
    elif op == 'acyclic':
        graph, owners = {}, {}
        for group in select(base, check['groups']):
            identity = select(group, check['identifier'])
            if not identity or unknown(identity[0].value):
                findings.append(finding('incomplete', group, 'Graph identity is unknown.'))
                continue
            key = identity[0].value
            owners[key] = group
            graph[key] = set()
            for edge in select(group, check['members']):
                if unknown(edge.value):
                    findings.append(finding('incomplete', edge, 'Dependency is unknown.'))
                else:
                    graph[key].add(edge.value)
        for key, dependencies in graph.items():
            if dependencies - graph.keys():
                findings.append(finding('error', owners[key], 'Dependency target does not exist.'))
        remaining = {key: dependencies & graph.keys() for key, dependencies in graph.items()}
        while remaining:
            ready = {key for key, dependencies in remaining.items() if not dependencies}
            if not ready:
                findings.extend(finding('error', owners[key], 'Stage participates in or depends on a dependency cycle.') for key in remaining)
                break
            remaining = {key: dependencies - ready for key, dependencies in remaining.items() if key not in ready}
    elif op == 'unique_within':
        for group in select(base, check['groups']):
            seen = set()
            for node in select(group, check['key']):
                if unknown(node.value):
                    findings.append(finding('incomplete', node, 'Group key is unknown.'))
                elif scalar_key(node.value) in seen:
                    findings.append(finding('error', node, 'Duplicate key within its owner: ' + str(node.value)))
                else:
                    seen.add(scalar_key(node.value))
    elif op == 'different':
        left, right = select(base, check['left']), select(base, check['right'])
        if not left or not right or unknown(left[0].value) or right[0].value is UNKNOWN:
            findings.append(finding('incomplete', base, 'Comparison operand is unknown.'))
        elif right[0].value is not None and scalar_key(left[0].value) == scalar_key(right[0].value):
            findings.append(finding('error', right[0], 'Values must differ.'))
    elif op == 'references':
        targets = collection(check['targets'])
        known = {scalar_key(n.value) for n in targets if not unknown(n.value)}
        known.update(scalar_key(v) for v in check.get('allow', []))
        incomplete = any(unknown(n.value) for n in targets)
        for node in collection(check['values']):
            if unknown(node.value):
                findings.append(finding('incomplete', node, 'Reference value is unknown.'))
            elif scalar_key(node.value) not in known:
                findings.append(finding('incomplete' if incomplete else 'error', node,
                                        'Unresolved local reference: ' + str(node.value)))
    elif op == 'unique_links':
        links = defaultdict(list)
        for node in select(base, check['records']):
            if unknown(node.value):
                findings.append(finding('incomplete', node, 'Trace record is unknown.'))
                continue
            node.owner = node.value.get('from', node.owner)
            parts = [node.value.get(k, UNKNOWN) for k in ('from', 'relation', 'artifact_id', 'revision')]
            if any(unknown(v) for v in parts):
                findings.append(finding('incomplete', node, 'Trace tuple is unknown.'))
            else:
                links[tuple(parts) + (node.value.get('element_id'),)].append(node)
        for duplicates in links.values():
            if len(duplicates) > 1:
                findings.extend(finding('error', n, 'Duplicate trace tuple.') for n in duplicates)
    elif op == 'documented_unknowns':
        findings = documented_unknowns(base, check)
    elif op == 'reachable_groups':
        findings = reachable_groups(base, check)
    elif op == 'review_if_empty':
        nodes = select(base, check['select'])
        if not nodes or unknown(nodes[0].value):
            findings.append(finding('incomplete', base, 'Review operand is unknown.'))
        elif not nodes[0].value:
            findings.append(finding('review', nodes[0], 'Review applicability of the empty collection.'))
    else:
        raise ConfigurationError('Unsupported operation: ' + op)
    return outcome(check['id'], findings)


def validate_document(document, schema, config, checks=None, artifact_path=None):
    checks = [] if checks is None else checks
    validator = Draft202012Validator(schema, format_checker=FormatChecker(), registry=package_registry())
    errors = sorted(validator.iter_errors(document), key=lambda e: str(list(e.absolute_path)))
    findings = []
    for error in errors:
        value, location, owner = document, '$', None
        if isinstance(document, dict) and isinstance(document.get('header'), dict):
            owner = document['header'].get('artifact_id')
        for key in error.absolute_path:
            if isinstance(value, dict):
                owner = value.get('id', owner)
            value = value[key]
            location += f'[{key}]' if isinstance(key, int) else '.' + key
        if isinstance(value, dict):
            owner = value.get('id', owner)
        node = Value(value, location, owner if isinstance(owner, str) else None)
        findings.append(finding('error', node, error.message))
    checks.append({'check': 'L1', 'level': 'L1', 'result': 'error' if errors else 'pass', 'findings': findings})
    if not errors:
        identity = document.get('header', {}).get('artifact_id')
        base = Value(document, '$', identity)
        checks.extend(run_check(base, config, check, artifact_path) for check in config['checks'])
    return checks


def digest(data):
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def read_pinned(path, refs):
    data = Path(path).read_bytes()
    refs.append({'location': str(path), 'digest': digest(data)})
    return data.decode('utf-8')


def validate_artifact(package, artifact):
    report = {'execution': 'completed', 'scope': ['L0', 'L1', 'L2'],
              'executor': {'name': 'validate-artifact', 'version': '0.1.0', 'source_refs': [],
                           'python': python_version(),
                           'dependencies': {name: version(name) for name in
                                            ('PyYAML', 'jsonschema', 'attrs', 'jsonschema-specifications', 'referencing', 'rpds-py', 'gherkin-official', 'xmlschema', 'elementpath')}},
              'input_refs': [], 'rule_refs': [], 'configuration': None,
              'checks': [], 'local_result': None,
              'unfinished': [{'check': 'L3', 'reason': 'Not run by the local executor; use trace_catalog.py with retained project inputs.'}]}
    for name in ('validate_artifact.py', 'checks_preflight.py'):
        read_pinned(Path(__file__).with_name(name), report['executor']['source_refs'])
    from business_logic import SCHEMA, ROOT, XSD, representations, companion_path, runtime_identity
    read_pinned(SCHEMA, report['executor']['source_refs'])
    try:
        schema, meta = [json.loads(read_pinned(Path(package) / name, report['rule_refs']),
                                  object_pairs_hook=unique_mapping)
                        for name in ('schema.json', 'checks-schema.json')]
        configs = parse_yaml(read_pinned(Path(package) / 'checks.yaml', report['rule_refs']))
        if len(configs) != 1:
            raise ConfigurationError('checks.yaml must contain one document')
        config = configs[0]
        validate_configuration(schema, meta, config)
        report['configuration'] = {'result': 'pass'}
    except (ValueError, OSError, yaml.YAMLError, ValidationError, SchemaError, Unresolvable) as exc:
        report['execution'] = 'configuration_error'
        report['configuration'] = {'result': 'error', 'message': str(exc)}
        report['unfinished'].append({'check': 'L0-L2', 'reason': 'Configuration preflight failed.'})
        return report
    try:
        text = read_pinned(artifact, report['input_refs'])
        docs = parse_yaml(text)
        if len(docs) != 1:
            raise ValueError('An artifact must contain exactly one YAML document')
        report['checks'].append({'check': 'L0', 'level': 'L0', 'result': 'pass', 'findings': []})
    except OSError as exc:
        report['execution'] = 'tool_error'
        report['unfinished'].append({'check': 'L0-L2', 'reason': str(exc)})
        return report
    except (ValueError, yaml.YAMLError) as exc:
        report['checks'].append({'check': 'L0', 'level': 'L0', 'result': 'error',
                                 'findings': [{'result': 'error', 'path': '$', 'element_ids': [], 'message': str(exc)}]})
        report['local_result'] = 'error'
        report['unfinished'].append({'check': 'L1-L2', 'reason': 'L0 failed.'})
        return report
    try:
        blocks = list(representations(docs[0]))
        if blocks:
            report['executor']['business_logic'] = runtime_identity()
            for path in (ROOT / 'business_logic.py', ROOT / 'business_logic.cjs', ROOT / 'package.json', ROOT / 'package-lock.json'):
                read_pinned(path, report['executor']['source_refs'])
            if XSD.exists():
                read_pinned(XSD, report['rule_refs'])
            for entry, block in blocks:
                if block.get('format') == 'dmn/1.1-table':
                    try:
                        read_pinned(companion_path(artifact, docs[0], entry, block), report['input_refs'])
                    except (OSError, ValueError, KeyError):
                        pass  # The L2 operation records missing or invalid references.
        validate_document(docs[0], schema, config, report['checks'], artifact)
    except Exception as exc:
        report['execution'] = 'tool_error'
        completed = {c['check'] for c in report['checks']}
        for check in ['L1'] + [c['id'] for c in config['checks']]:
            if check not in completed:
                report['unfinished'].append({'check': check, 'reason': str(exc)})
        return report
    if report['checks'][1]['result'] != 'pass':
        report['unfinished'].append({'check': 'L2', 'reason': 'L1 failed.'})
    report['local_result'] = max((c['result'] for c in report['checks']), key=PRECEDENCE.get)
    return report


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('artifact', type=Path)
    parser.add_argument('--output', type=Path, help='Create new JSON evidence file; existing files are never overwritten.')
    args = parser.parse_args()
    try:
        report = validate_artifact(args.package, args.artifact)
        rendered = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
        if args.output:
            with args.output.open('x', encoding='utf-8') as output:
                output.write(rendered)
        else:
            print(rendered, end='')
    except Exception as exc:
        # An executor/configuration defect must never be reported as an artifact defect.
        print(json.dumps({'execution': 'tool_error', 'local_result': None, 'message': str(exc)}))
        return 2
    return 2 if report['execution'] != 'completed' else 0 if report['local_result'] == 'pass' else 1


if __name__ == '__main__':
    raise SystemExit(main())
