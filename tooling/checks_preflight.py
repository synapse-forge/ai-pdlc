"""Validate package family/seed and checks configuration; no artifact checks."""

import argparse
import json
from pathlib import Path
import re

import yaml
from jsonschema import Draft202012Validator, ValidationError, SchemaError
from referencing import Registry, Resource
from referencing.exceptions import Unresolvable


class ConfigurationError(ValueError):
    pass


def package_registry():
    from business_logic import URI, SCHEMA
    return Registry().with_resource(URI, Resource.from_contents(json.loads(SCHEMA.read_text(encoding='utf-8'))))


class StrictLoader(yaml.SafeLoader):
    # Dates stay strings, as required by the JSON-compatible YAML contract.
    yaml_implicit_resolvers = {
        key: [(tag, pattern) for tag, pattern in entries
              if tag != 'tag:yaml.org,2002:timestamp']
        for key, entries in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ConfigurationError('YAML aliases are not allowed')
        node = super().compose_node(parent, index)
        if node.tag not in {'tag:yaml.org,2002:' + name for name in
                            ('null', 'bool', 'int', 'float', 'str', 'seq', 'map')}:
            raise ConfigurationError('Non-JSON YAML tag: ' + node.tag)
        return node

    def construct_mapping(self, node, deep=False):
        return unique_mapping((self.construct_object(k, deep=deep),
                               self.construct_object(v, deep=deep)) for k, v in node.value)


def unique_mapping(pairs):
    result = {}
    for key, value in pairs:
        if not isinstance(key, str) or key in result:
            raise ConfigurationError('Non-string or duplicate key: ' + repr(key))
        result[key] = value
    return result


def load_yaml(path):
    return parse_yaml(Path(path).read_text(encoding='utf-8'))


def parse_yaml(text):
    docs = list(yaml.load_all(text, Loader=StrictLoader))
    for doc in docs:
        json.dumps(doc, allow_nan=False)
    return docs


def local_ref(schema, ref):
    from business_logic import URI, SCHEMA
    if ref.startswith(URI + '#/'):
        schema = json.loads(SCHEMA.read_text(encoding='utf-8'))
        ref = ref[len(URI):]
    if not ref.startswith('#/'):
        raise ConfigurationError('Only local JSON Pointer references are supported: ' + ref)
    node = schema
    try:
        for key in ref[2:].split('/'):
            node = node[key.replace('~1', '/').replace('~0', '~')]
    except (KeyError, TypeError) as exc:
        raise ConfigurationError('Unresolved schema reference: ' + ref) from exc
    return node


def shapes(schema, node, visited=(), alternatives=True):
    if not isinstance(node, dict):
        raise ConfigurationError('Boolean schemas are unsupported for selector resolution')
    yield node
    if '$ref' in node:
        ref = node['$ref']
        if ref in visited:
            raise ConfigurationError('Recursive selector schema: ' + ref)
        yield from shapes(schema, local_ref(schema, ref), visited + (ref,), alternatives)
    for keyword in (('anyOf', 'oneOf', 'allOf') if alternatives else ('allOf',)):
        for branch in node.get(keyword, []):
            yield from shapes(schema, branch, visited, alternatives)


def resolve(schema, path, bases=None, relative=False):
    body = path if relative else path.removeprefix('$.')
    if (not relative and not path.startswith('$.')) or not re.fullmatch(
        r'[A-Za-z_][A-Za-z0-9_]*(?:\[\*\])?(?:\.[A-Za-z_][A-Za-z0-9_]*(?:\[\*\])?)*', body
    ):
        raise ConfigurationError('Unsupported selector: ' + path)
    nodes = [schema] if bases is None else bases
    for token in re.findall(r'[A-Za-z_][A-Za-z0-9_]*|\[\*\]', body):
        following = []
        for node in nodes:
            for shape in shapes(schema, node):
                if token == '[*]' and 'items' in shape:
                    following.append(shape['items'])
                elif token in shape.get('properties', {}):
                    following.append(shape['properties'][token])
        if not following:
            raise ConfigurationError('Unresolved selector: ' + path)
        nodes = following
    return nodes


def require_type(schema, nodes, allowed, label):
    types = set()
    for node in nodes:
        for shape in shapes(schema, node):
            declared = shape.get('type', [])
            types.update([declared] if isinstance(declared, str) else declared)
    types.discard('null')
    if not types or not types <= allowed:
        raise ConfigurationError('Wrong or unspecified selector type: ' + label)


def schema_family(schema):
    # Only unconditional constraints establish required membership. A const in
    # one optional anyOf/oneOf branch does not constrain the other branches.
    nodes = [schema]
    for name in ('header', 'family'):
        constraints = [shape for node in nodes for shape in shapes(schema, node, alternatives=False)]
        if not any(s.get('type') in ('object', ['object']) for s in constraints):
            raise ConfigurationError('Family contract requires an object containing ' + name)
        if not any(name in s.get('required', []) for s in constraints):
            raise ConfigurationError('Family contract requires ' + name)
        nodes = [s['properties'][name] for s in constraints if name in s.get('properties', {})]
        if not nodes:
            raise ConfigurationError('Family contract has no property definition for ' + name)
    constants = [s['const'] for node in nodes for s in shapes(schema, node, alternatives=False) if 'const' in s]
    families = ('scenario', 'catalog', 'scoped_specification', 'context_and_rationale')
    if not constants or any(value not in families or value != constants[0] for value in constants):
        raise ConfigurationError('header.family must have one supported unconditional const')
    return constants[0]


def validate_configuration(schema, meta, config):
    for document in (schema, meta):
        if not isinstance(document, dict) or document.get('$schema') != 'https://json-schema.org/draft/2020-12/schema':
            raise ConfigurationError('Only JSON Schema Draft 2020-12 is supported')
        Draft202012Validator.check_schema(document)
    schema_family(schema)
    for relation, paths in schema.get('x-ai-pdlc-targets', {}).items():
        if relation not in ('uses', 'derived_from', 'constrained_by', 'invokes') or not isinstance(paths, list) or not paths:
            raise ConfigurationError('Invalid canonical target rule')
        for path in paths:
            require_type(schema, resolve(schema, path), {'string'}, 'canonical target: ' + path)
    for rule in schema.get('x-ai-pdlc-required-links', []):
        if set(rule) != {'sources', 'targets'} or not rule['sources'] or not rule['targets']:
            raise ConfigurationError('Invalid required-link rule')
        for path in rule['sources']:
            require_type(schema, resolve(schema, path), {'string'}, 'required link: ' + path)
        for relation, kinds in rule['targets'].items():
            if relation not in ('uses', 'derived_from', 'constrained_by', 'invokes') or not isinstance(kinds, list) or not kinds or not all(isinstance(k, str) for k in kinds):
                raise ConfigurationError('Invalid required-link target type')
    # No remote schema retrieval: missing dependencies must not be guessed or fetched.
    Draft202012Validator(meta, registry=Registry()).validate(config)
    if config['format'] not in ('ai-pdlc-checks/0.3', 'ai-pdlc-checks/0.4', 'ai-pdlc-checks/0.5'):
        raise ConfigurationError('Unsupported checks format')
    if config['schema_ref'] != schema.get('$id'):
        raise ConfigurationError('schema_ref does not match schema.$id')
    supported = {'unique', 'different', 'references', 'unique_links',
                 'documented_unknowns', 'reachable_groups', 'review_if_empty', 'unique_within', 'native_document', 'acyclic', 'unique_by', 'business_logic'}
    if config['format'] != 'ai-pdlc-checks/0.5':
        supported.remove('business_logic')
    if config['format'] == 'ai-pdlc-checks/0.3':
        supported.remove('unique_within')
        supported.remove('native_document')
        supported.remove('acyclic')
        supported.remove('unique_by')
    if set(config['operations']) - supported:
        raise ConfigurationError('Unsupported operation definition')
    for name, paths in config['collections'].items():
        for path in paths:
            require_type(schema, resolve(schema, path),
                         {'string', 'integer', 'number', 'boolean'}, name + ': ' + path)
    seen = set()
    selector_types = {
        'left': {'string', 'integer', 'number', 'boolean'},
        'right': {'string', 'integer', 'number', 'boolean'},
        'root_id': {'string'}, 'root': {'object'}, 'groups': {'object'},
        'records': {'object'}, 'issues': {'object'}, 'select': {'array'},
    }
    for check in config['checks']:
        label = check['id']
        if label in seen:
            raise ConfigurationError('Duplicate check ID: ' + label)
        seen.add(label)
        op = check['operation']
        if op not in supported or op not in config['operations']:
            raise ConfigurationError(label + ': missing or unsupported operation definition')
        for field in ('values', 'targets'):
            if field in check and check[field] not in config['collections']:
                raise ConfigurationError(label + ': unknown collection ' + check[field])
        resolved = {}
        for field, allowed in selector_types.items():
            if field in check:
                path = check[field]
                if field in ('left', 'right', 'root', 'root_id', 'select') and '[*]' in path:
                    raise ConfigurationError(label + ': ' + field + ' must select one value')
                resolved[field] = resolve(schema, path)
                require_type(schema, resolved[field], {'object', 'string'} if op == 'business_logic' and field == 'groups' else allowed, label + ': ' + field)
        if op == 'reachable_groups':
            for field in ('identifier', 'members', 'attachments', 'returns'):
                if field in ('identifier', 'returns') and '[*]' in check[field]:
                    raise ConfigurationError(label + ': ' + field + ' must select one value per group')
                owners = ('root', 'groups') if field in ('identifier', 'members') else ('groups',)
                for owner in owners:
                    nodes = resolve(schema, check[field], resolved[owner], relative=True)
                    require_type(schema, nodes, {'string'}, label + ': ' + owner + '.' + field)
        if op == 'unique_within':
            nodes = resolve(schema, check['key'], resolved['groups'], relative=True)
            require_type(schema, nodes, {'string', 'integer', 'number', 'boolean'}, label + ': key')
        if op == 'acyclic':
            for field in ('identifier', 'members'):
                nodes = resolve(schema, check[field], resolved['groups'], relative=True)
                require_type(schema, nodes, {'string'}, label + ': ' + field)
            if '[*]' in check['identifier']:
                raise ConfigurationError(label + ': identifier must select one value per group')
        if op == 'native_document':
            for path in ('format', 'content', 'bindings[*].id', 'bindings[*].locator'):
                require_type(schema, resolve(schema, path, resolved['root'], relative=True), {'string'}, label + ': ' + path)
        if op == 'unique_by':
            for path in check['keys']:
                if '[*]' in path:
                    raise ConfigurationError(label + ': keys must select one scalar per record')
                require_type(schema, resolve(schema, path, resolved['records'], relative=True),
                             {'string', 'integer', 'number', 'boolean'}, label + ': ' + path)
        if op == 'business_logic':
            if schema.get('x-ai-pdlc-business-logic') != '0.1.0':
                raise ConfigurationError('Package must explicitly declare the shared business-logic profile.')
            for path in ('format', 'input_schema', 'output_schema', 'examples[*].inputs', 'examples[*].expected'):
                require_type(schema, resolve(schema, path, resolved['groups'], relative=True), {'string'}, label + ': ' + path)


def preflight(package):
    package = Path(package)
    schema, meta = [json.loads((package / name).read_text(encoding='utf-8'),
                              object_pairs_hook=unique_mapping)
                    for name in ('schema.json', 'checks-schema.json')]
    docs = load_yaml(package / 'checks.yaml')
    if len(docs) != 1:
        raise ConfigurationError('checks.yaml must contain exactly one document')
    validate_configuration(schema, meta, docs[0])
    seeds = load_yaml(package / 'template.yaml')
    if len(seeds) != 1 or not isinstance(seeds[0], dict) or not isinstance(seeds[0].get('header'), dict):
        raise ConfigurationError('template.yaml must contain one object with a header object')
    if seeds[0]['header'].get('family') != '{{' + schema_family(schema) + '}}':
        raise ConfigurationError('template.yaml header.family marker must match schema family')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    args = parser.parse_args()
    try:
        preflight(args.package)
    except (ValueError, OSError, yaml.YAMLError, ValidationError, SchemaError, Unresolvable) as exc:
        print(json.dumps({'configuration': 'error', 'detail': str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({'configuration': 'pass'}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
