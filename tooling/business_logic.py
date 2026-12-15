"""Shared optional representations, immutable DMN companions and local checks."""

from functools import lru_cache
from decimal import Decimal
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

from jsonschema import Draft202012Validator, ValidationError, SchemaError
from referencing import Registry
import xmlschema


ROOT = Path(__file__).resolve().parent
SCHEMA = ROOT.parent / 'schemas/business-logic.schema.json'
URI = 'urn:ai-pdlc:business-logic:0.1.0'
DMN = 'http://www.omg.org/spec/DMN/20151101/dmn.xsd'
XSD = ROOT / 'node_modules/dmn-moddle/resources/dmn/xsd/dmn.xsd'
PROFILES = ('feel/1.1-simple', 'dmn/1.1-table')


def sha(data):
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def representations(document):
    """Only slots explicitly supported by the owning package, never arbitrary text."""
    kind = document.get('header', {}).get('artifact_type')
    body = document.get(kind, {})
    if not isinstance(body, dict):
        return
    if not isinstance(kind, str) or not re.fullmatch('[a-z_]+', kind):
        return
    package_schema = ROOT.parent / 'templates' / kind.replace('_', '-') / 'schema.json'
    if not package_schema.exists() or json.loads(package_schema.read_text(encoding='utf-8')).get('x-ai-pdlc-business-logic') != '0.1.0':
        return
    def visit(value, owner):
        if isinstance(value, dict):
            if value.get('format') in PROFILES:
                yield owner, value
                return
            owner = value if 'id' in value else owner
            for child in value.values():
                yield from visit(child, owner)
        elif isinstance(value, list):
            for child in value:
                yield from visit(child, owner)
    yield from visit(body, {'id': document['header']['artifact_id']})


def companion_path(artifact, document, entry, block):
    filename = block['file']
    expected = f'{document["header"]["artifact_id"].lower()}-{entry["id"].lower()}-{block["digest"][7:]}.dmn'
    if filename != expected or not re.fullmatch(r'[a-z0-9._:-]+-[a-f0-9]{64}\.dmn', filename) or ':' in filename:
        raise ValueError('Companion filename must match its owner, element and digest.')
    artifact = Path(artifact).resolve()
    # Approval candidates stay in work-item deltas and refer to retained canonical companions.
    if artifact.parent.name == 'deltas':
        project = next((p for p in artifact.parents if (p / 'project.yaml').is_file()), None)
        if project is None:
            raise ValueError('Approval companion has no project root.')
        folder = project / 'workspace/artifacts' / document['header']['artifact_type'].replace('_', '-')
    else:
        folder = artifact.parent
    path = (folder / filename).resolve()
    if path.parent != folder.resolve():
        raise ValueError('Companion escapes its owner folder.')
    return path


def companion_bytes(artifact, document, entry, block):
    path = companion_path(artifact, document, entry, block)
    data = path.read_bytes()
    if sha(data) != block['digest']:
        raise ValueError('DMN companion digest mismatch.')
    return path, data


def prepare_companions(project, document, previous):
    """Extract response-only XML; the canonical YAML contains file/hash references."""
    writes = {}
    kind = document['header']['artifact_type']
    folder = Path(project) / 'workspace/artifacts' / kind.replace('_', '-')
    prior = {entry['id']: block for entry, block in representations(previous or {})}
    for entry, block in representations(document):
        if block.get('format') != 'dmn/1.1-table':
            continue
        content = block.pop('content', None)
        if content is None:
            old = prior.get(entry['id'])
            if not old or any(block.get(k) != old.get(k) for k in ('file', 'digest')):
                raise ValueError('A new/changed DMN companion needs response content.')
            _, data = companion_bytes(folder / 'owner.yaml', document, entry, old)
            content = data.decode('utf-8')
        if not isinstance(content, str) or len(content.encode('utf-8')) > 131072:
            raise ValueError('DMN content must be UTF-8 text up to 128 KiB.')
        block['digest'] = sha(content.encode('utf-8'))
        block['file'] = f'{document["header"]["artifact_id"].lower()}-{entry["id"].lower()}-{block["digest"][7:]}.dmn'
        path = companion_path(folder / 'owner.yaml', document, entry, block)
        if path.exists() and path.read_bytes() != content.encode('utf-8'):
            raise ValueError('Immutable DMN companion was changed.')
        writes[path.relative_to(project).as_posix()] = content
    return writes


def runtime_identity():
    """Detect missing/changed code, packages and Node before evidence reuse."""
    lock = ROOT / 'package-lock.json'
    modules = ROOT / 'node_modules'
    if not shutil.which('node') or not lock.exists() or not modules.exists() or not XSD.exists():
        return {'available': False}
    hashes = hashlib.sha256()
    packages = json.loads(lock.read_text(encoding='utf-8'))['packages']
    for location, expected in sorted(packages.items()):
        if not location:
            continue
        package = ROOT / location
        manifest = package / 'package.json'
        if not manifest.exists():
            return {'available': False}
        actual = json.loads(manifest.read_text(encoding='utf-8'))
        if actual['version'] != expected['version'] or actual.get('license') != 'MIT':
            return {'available': False, 'reason': 'Dependency version/license mismatch: ' + location}
        hashes.update(location.encode())
        hashes.update(manifest.read_bytes())
    result = subprocess.run(['node', str(ROOT / 'business_logic.cjs'), '--identity'], capture_output=True,
                            text=True, encoding='utf-8', timeout=5, check=False)
    if result.returncode:
        return {'available': False, 'reason': 'Runtime could not load its pinned modules.'}
    runtime = json.loads(result.stdout)
    if runtime['node'].removeprefix('v') != json.loads((ROOT / 'package.json').read_text())['engines']['node']:
        return {'available': False, 'reason': 'Node version differs from the checked runtime.'}
    # Hash loaded modules, including generated parsers/data, rather than unrelated
    # package tests/docs. The engine is eagerly loaded before returning this list.
    for name in runtime['files']:
        path = Path(name).resolve()
        if not path.is_relative_to(ROOT):
            return {'available': False, 'reason': 'Dependency resolved outside the local installation.'}
        hashes.update(path.relative_to(ROOT).as_posix().encode())
        hashes.update(path.read_bytes())
    return {'available': True, 'node': runtime['node'], 'lock': sha(lock.read_bytes()), 'modules': hashes.hexdigest()}


def invoke(request):
    try:
        result = subprocess.run(['node', '--max-old-space-size=96', str(ROOT / 'business_logic.cjs')],
                                input=json.dumps(request, allow_nan=False), capture_output=True,
                                encoding='utf-8', timeout=10, cwd=ROOT, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {'status': 'incomplete', 'message': 'Business-logic runtime unavailable or exceeded its time limit: ' + str(exc)}
    if result.returncode:
        return {'status': 'incomplete', 'message': 'Business-logic runtime failed; no validation established.'}
    return json.loads(result.stdout)


def json_value(text):
    from checks_preflight import unique_mapping
    def number(value):
        decimal = Decimal(value)
        if len(decimal.normalize().as_tuple().digits) > 15:
            raise NotImplementedError('JSON number exceeds the 15 significant digit bridge profile.')
        result = float(value)
        if not decimal.is_finite() or Decimal(str(result)) != decimal:
            raise NotImplementedError('JSON numeric precision/range is unsupported.')
        return int(value) if '.' not in value and 'e' not in value.lower() else result
    return json.loads(text, object_pairs_hook=unique_mapping, parse_float=number, parse_int=number,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Non-JSON number: ' + x)))


def same_value(left, right):
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(same_value(left[k], right[k]) for k in left)
    return left == right


def schema_contract(text, inputs=False):
    schema = json_value(text)
    Draft202012Validator.check_schema(schema)
    if not isinstance(schema, dict) or schema.get('$schema') != 'https://json-schema.org/draft/2020-12/schema':
        raise ValueError('Input/output contracts need explicit JSON Schema Draft 2020-12.')
    allowed = {'$schema', 'title', 'description', 'type', 'properties', 'required', 'additionalProperties',
               'enum', 'const', 'minimum', 'maximum', 'exclusiveMinimum', 'exclusiveMaximum',
               'minLength', 'maxLength'}
    def visit(s):
        if not isinstance(s, dict) or set(s) - allowed:
            raise NotImplementedError('Input/output schema uses unsupported keywords.')
        kinds = s.get('type', [])
        kinds = [kinds] if isinstance(kinds, str) else kinds
        if not kinds or set(kinds) - {'object', 'string', 'number', 'integer', 'boolean', 'null'}:
            raise NotImplementedError('Only explicit scalar types and flat objects are supported.')
        for child in s.get('properties', {}).values():
            if 'object' in ([child.get('type')] if isinstance(child.get('type'), str) else child.get('type', [])):
                raise NotImplementedError('Nested context inputs/outputs are not supported.')
            visit(child)
    visit(schema)
    if inputs and (schema.get('type') != 'object' or schema.get('additionalProperties') is not False or
                   set(schema.get('required', [])) != set(schema.get('properties', {}))):
        raise ValueError('Inputs must be a closed object with every declared input explicitly required.')
    names = list(schema.get('properties', {}))
    if any(not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', name) or name in
           {'constructor', 'prototype', 'isBuiltInFn', 'true', 'false', 'null'} for name in names):
        raise ValueError('Use simple non-reserved input/output names.')
    return schema, Draft202012Validator(schema, registry=Registry())


@lru_cache(maxsize=1)
def dmn_schema(schema_digest):
    return xmlschema.XMLSchema(XSD, allow='local', defuse='always')


def dmn_request(content, block, names, input_schema, output_schema):
    if len(content.encode('utf-8')) > 131072:
        raise NotImplementedError('DMN exceeds the 128 KiB profile limit.')
    if '<!DOCTYPE' in content.upper() or '<!ENTITY' in content.upper():
        raise ValueError('DTD and entity declarations are forbidden.')
    root = ET.fromstring(content)
    if root.tag != '{' + DMN + '}definitions':
        raise NotImplementedError('Only DMN 1.1 is supported by this execution profile.')
    dmn_schema(sha(XSD.read_bytes())).validate(content, use_location_hints=False)
    q = lambda name: '{' + DMN + '}' + name
    allowed = {'definitions', 'description', 'inputData', 'variable', 'decision', 'informationRequirement',
               'requiredInput', 'decisionTable', 'input', 'inputExpression', 'inputValues', 'output',
               'outputValues', 'rule', 'inputEntry', 'outputEntry', 'text'}
    if any(n.tag not in {q(t) for t in allowed} for n in root.iter()):
        raise NotImplementedError('DMN imports, decision dependencies, extensions and other expressions are outside this profile.')
    hints = {'{http://www.w3.org/2001/XMLSchema-instance}schemaLocation',
             '{http://www.w3.org/2001/XMLSchema-instance}noNamespaceSchemaLocation'}
    if any(key.startswith('{') and key not in hints for n in root.iter() for key in n.attrib):
        raise NotImplementedError('Namespaced extension attributes are outside this profile.')
    if any(n.get('expressionLanguage') not in (None, 'http://www.omg.org/spec/FEEL/20140401') for n in root.iter()):
        raise NotImplementedError('Non-FEEL expression language is unsupported.')
    if root.get('expressionLanguage', 'http://www.omg.org/spec/FEEL/20140401') != 'http://www.omg.org/spec/FEEL/20140401':
        raise NotImplementedError('Only the standard FEEL expression language is supported.')
    ids = [n.get('id') for n in root.iter() if n.get('id')]
    if len(ids) != len(set(ids)):
        raise ValueError('DMN IDs must be unique.')
    if set(ids) & {'__proto__', 'constructor', 'prototype'}:
        raise ValueError('DMN IDs must not use reserved runtime names.')
    decisions = root.findall(q('decision'))
    if len(decisions) != 1:
        raise NotImplementedError('This profile supports one decision per companion.')
    decision = decisions[0]
    if decision.get('id') != block['decision_id']:
        raise ValueError('decision_id does not identify the retained decision.')
    table = decision.find(q('decisionTable'))
    if table is None:
        raise NotImplementedError('Only native decision tables are supported.')
    if table.get('hitPolicy', 'UNIQUE') not in ('UNIQUE', 'FIRST') or table.get('aggregation'):
        raise NotImplementedError('Only UNIQUE and FIRST without aggregation are supported.')
    if table.get('hitPolicy') is None:
        raise ValueError('Declare hitPolicy explicitly.')
    input_nodes = table.findall(q('input'))
    def type_matches(type_ref, contract):
        types = contract.get('type', [])
        types = [types] if isinstance(types, str) else types
        types = set(types) - {'null'}
        expected = {'number' if t == 'integer' else t for t in types}
        if expected != {type_ref}:
            raise ValueError('DMN typeRef disagrees with its scalar JSON contract.')
    expressions = []
    input_names = []
    for node in input_nodes:
        expression = node.find(q('inputExpression'))
        name = expression.findtext(q('text')) if expression is not None else None
        if name not in names:
            raise ValueError('Table input must reference a declared scalar input directly.')
        input_names.append(name)
        type_matches(expression.get('typeRef'), input_schema['properties'][name])
        expressions.append({'text': name})
        if node.find(q('inputValues')) is not None:
            raise NotImplementedError('Declare the input domain in the checked input schema; inputValues execution is unsupported.')
    if len(input_names) != len(set(input_names)) or set(input_names) != set(names):
        raise ValueError('Table columns must cover each declared input exactly once.')
    outputs = table.findall(q('output'))
    output_names = [n.get('name') for n in outputs]
    if not outputs or len(output_names) != len(set(output_names)) or any(not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', n or '') or n in {'constructor', 'prototype', '__proto__'} for n in output_names):
        raise ValueError('Table outputs need distinct simple names.')
    if any(n.find(q('outputValues')) is not None for n in outputs):
        raise NotImplementedError('Output priority/value lists are outside this profile.')
    for node in outputs:
        contract = output_schema.get('properties', {}).get(node.get('name'))
        if contract is None:
            raise ValueError('Table output is missing from its output contract.')
        type_matches(node.get('typeRef'), contract)
    inputs = root.findall(q('inputData'))
    input_ids = {n.get('id') for n in inputs}
    declared = {n.find(q('variable')).get('name') for n in inputs if n.find(q('variable')) is not None}
    if declared != set(names) or len(inputs) != len(names):
        raise ValueError('inputData must declare exactly the checked inputs.')
    for node in inputs:
        variable = node.find(q('variable'))
        type_matches(variable.get('typeRef'), input_schema['properties'][variable.get('name')])
    dependencies = [n.get('href') for n in decision.findall(q('informationRequirement') + '/' + q('requiredInput'))]
    if set(dependencies) != {'#' + i for i in input_ids} or len(dependencies) != len(input_ids):
        raise ValueError('Decision input dependencies must resolve exactly once to every inputData.')
    rules = table.findall(q('rule'))
    if not rules or len(rules) > 128:
        raise NotImplementedError('Supported table size is 1..128 rules.')
    for rule in rules:
        tests, values = rule.findall(q('inputEntry')), rule.findall(q('outputEntry'))
        if len(tests) != len(names) or len(values) != len(outputs):
            raise ValueError('Rule cell count does not match the table columns.')
        for node in tests:
            text = node.findtext(q('text'))
            if not text:
                raise ValueError('Empty condition is ambiguous; use the explicit FEEL wildcard -.')
            expressions.append({'text': text, 'unary': True})
        for node, output_node in zip(values, outputs):
            text = node.findtext(q('text'))
            # Constant outputs keep complete finite-domain analysis bounded and avoid hidden dependencies.
            try:
                value = json_value(text)
            except (ValueError, TypeError):
                raise NotImplementedError('This profile supports scalar literal output cells only.')
            if isinstance(value, (dict, list)):
                raise NotImplementedError('Only scalar output cells are supported.')
            Draft202012Validator(output_schema['properties'][output_node.get('name')]).validate(value)
            expressions.append({'text': text})
    required = {decision.get('id'), *(r.get('id') for r in rules)}
    locators = [b['locator'] for b in block['bindings']]
    if None in required or set(locators) != required or len(locators) != len(required):
        raise ValueError('Bind each decision and rule XML ID exactly once to a stable framework element ID.')
    return {'mode': 'dmn', 'xml': content, 'decision_id': block['decision_id'], 'expressions': expressions}, output_names


def validate_block(block, content=None):
    """Return status/message pairs; local success does not establish semantic approval."""
    findings = []
    try:
        inputs, input_validator = schema_contract(block['input_schema'], inputs=True)
        outputs, output_validator = schema_contract(block['output_schema'])
        cases, expected = [], []
        for example in block['examples']:
            values = json_value(example['inputs'])
            result = json_value(example['expected'])
            input_validator.validate(values)
            output_validator.validate(result)
            cases.append(values); expected.append(result)
        if not cases:
            findings.append(('incomplete', 'No independently sourced input/output examples.'))
        names = list(inputs['properties'])
        if block['format'] == 'feel/1.1-simple':
            if block['expression'] is None:
                return [('incomplete', 'Expression is unknown.')]
            request = {'mode': 'feel', 'expressions': [{'text': block['expression']}], 'names': names, 'cases': cases}
        else:
            if content is None:
                return [('incomplete', 'DMN companion bytes were not supplied to the validator.')]
            request, output_names = dmn_request(content, block, names, inputs, outputs)
            if outputs.get('type') != 'object' or outputs.get('additionalProperties') is not False or set(outputs.get('properties', {})) != set(output_names) or set(outputs.get('required', [])) != set(output_names):
                raise ValueError('Output contract must declare exactly the table output names.')
            domains = [s.get('enum', [s['const']] if 'const' in s else None) for s in inputs['properties'].values()]
            if block['coverage'] == 'complete':
                if any(d is None for d in domains):
                    findings.append(('incomplete', 'Complete gap/overlap analysis requires explicit finite enum/const input domains.'))
                else:
                    size = 1
                    for domain in domains:
                        size *= len(domain)
                    if size > 4096:
                        findings.append(('incomplete', 'Complete coverage exceeds the 4096-combination limit.'))
                    else:
                        for row in product(*domains):
                            context = dict(zip(names, row))
                            if input_validator.is_valid(context):
                                cases.append(context)
            else:
                findings.append(('incomplete', 'Examples checked; whole-domain gap/overlap analysis was not requested.'))
            request.update(names=names, cases=cases)
        result = invoke(request)
        if result['status'] != 'pass':
            return findings + [(result['status'], result['message'])]
        for index, value in enumerate(result['values']):
            if block['format'] == 'dmn/1.1-table' and not result['hits'][index]:
                findings.append(('error', 'No decision rule covers checked input case ' + str(index + 1)))
                continue
            output_validator.validate(value)
            if index < len(expected) and not same_value(value, expected[index]):
                findings.append(('error', 'Result differs from independently supplied example ' + str(index + 1)))
    except NotImplementedError as exc:
        findings.append(('incomplete', str(exc)))
    except (ValueError, TypeError, KeyError, ET.ParseError, ValidationError, SchemaError) as exc:
        findings.append(('error', str(exc)))
    except (xmlschema.XMLSchemaException,) as exc:
        findings.append(('error', 'DMN XSD: ' + str(exc)))
    return findings
