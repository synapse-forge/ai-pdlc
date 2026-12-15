"""Validate the bounded documentation-route records; no business or authority inference."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import tempfile
from functools import lru_cache

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry

from checks_preflight import parse_yaml


FRAMEWORK = Path(__file__).resolve().parents[1]
SCHEMA = FRAMEWORK / 'schemas/records.schema.json'
PACKAGES = {'use_case': 'use-case', 'project_context': 'project-context',
            'scoped_specification': 'scoped-specification',
            **{name: name.replace('_', '-') for name in (
                'glossary', 'domain_model', 'metric', 'idea', 'project_risk', 'user_journey',
                'data_schema', 'interface_contract', 'architecture_specification', 'architecture_decision',
                'design_tokens', 'tone_guide', 'narrative_guide', 'system_message', 'notification',
                'ui_component', 'ui_layout', 'navigation_specification', 'user_story',
                'gherkin_tests', 'delivery_plan', 'release_record')}}
PRODUCERS = {'use_case': 'requirements', 'project_context': 'product-strategy',
             'scoped_specification': 'requirements',
             **{name: 'requirements' for name in ('glossary', 'domain_model', 'data_schema', 'user_story')},
             **{name: 'product-strategy' for name in ('metric', 'idea', 'project_risk')}}


def package_for(artifact_type):
    if artifact_type not in PACKAGES:
        raise RecordError('Unsupported artifact package: ' + str(artifact_type))
    return FRAMEWORK / 'templates' / PACKAGES[artifact_type]


def package_header(artifact_type):
    properties = read(package_for(artifact_type) / 'schema.json')['$defs']['header']['properties']
    return {key: properties[key]['const'] for key in ('artifact_type', 'family', 'schema_ref', 'template_version')}


class RecordError(ValueError):
    pass


def digest(data):
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def render(value):
    # JSON is a strict YAML subset. Stable bytes are used for persisted records and pins.
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n'


def read(path):
    documents = parse_yaml(Path(path).read_text(encoding='utf-8'))
    if len(documents) != 1:
        raise RecordError('Expected exactly one document: ' + str(path))
    return documents[0]


@lru_cache(maxsize=4)
def checked_schema(data):
    schema = json.loads(data)
    Draft202012Validator.check_schema(schema)
    return schema


def contract(kind):
    schema = checked_schema(SCHEMA.read_bytes())
    if kind not in schema['$defs']:
        raise RecordError('Unsupported record: ' + kind)
    return {**schema, '$ref': '#/$defs/' + kind}


@lru_cache(maxsize=64)
def record_validator(kind, data):
    schema = checked_schema(data)
    if kind not in schema['$defs']:
        raise RecordError('Unsupported record: ' + kind)
    return Draft202012Validator({**schema, '$ref': '#/$defs/' + kind},
                                format_checker=FormatChecker(), registry=Registry())


def risk_floor(assessment):
    """Minimum from risk-model/scoring/matrix.md; inputs are schema-validated."""
    if assessment['critical']:
        return 'R3'
    consequence = {'low': 0, 'medium': 1, 'high': 2}[assessment['consequence']]
    return 'R' + str(consequence + (assessment['likelihood'] == 'high'))


def validate(kind, value):
    errors = sorted(record_validator(kind, SCHEMA.read_bytes()).iter_errors(value),
                    key=lambda error: str(list(error.absolute_path)))
    if errors:
        raise RecordError('; '.join(f'{list(error.absolute_path)}: {error.message}' for error in errors))
    collections = []
    if kind == 'map':
        collections = [(value['sources'], ('artifact_id', 'revision')), (value['groups'], ('id',)),
                       (value['work_items'], ('work_item',))]
        collections.extend((source['fragments'], ('element_id',)) for source in value['sources'])
    elif kind == 'report':
        collections = [(value['findings'], ('id',)), (value['outputs'], ('artifact_id', 'revision'))]
    elif kind == 'risk_register':
        collections = [(value[key], ('id',)) for key in ('risks', 'decisions', 'escalations')]
        for entries, field in ((value['risks'], 'class'), (value['decisions'], 'to_class')):
            for entry in entries:
                minimum = risk_floor(entry)
                if entry[field] < minimum:
                    raise RecordError(f"Risk assessment {entry['id']}: {field} is below assessed minimum {minimum}.")
    for collection, keys in collections:
        identities = [tuple(entry[key] for key in keys) for entry in collection]
        if len(identities) != len(set(identities)):
            raise RecordError('Duplicate record identity in ' + kind + ': ' + str(keys))
    return value


def load(kind, path):
    return validate(kind, read(path))


def inside(root, location):
    """Reject absolute paths, traversal, and symlinks escaping the declared root."""
    relative = Path(location)
    root = Path(root).resolve()
    path = (root / relative).resolve()
    if relative.is_absolute() or path == root or not path.is_relative_to(root):
        raise RecordError('Path escapes its root: ' + str(location))
    return path


def pin(root, path, root_name='project'):
    path = Path(path).resolve()
    relative = path.relative_to(Path(root).resolve()).as_posix()
    return {'root': root_name, 'location': relative, 'digest': digest(path.read_bytes())}


def resolve_pin(project, reference):
    validate('pin', reference)
    root = FRAMEWORK if reference['root'] == 'framework' else project
    path = inside(root, reference['location'])
    if digest(path.read_bytes()) != reference['digest']:
        raise RecordError('Stale or changed pin: ' + reference['location'])
    return path


@contextmanager
def project_lock(project):
    path = inside(project, 'workspace/.orchestration.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        stream.write(str(os.getpid()))
    try:
        yield
    finally:
        path.unlink()


def atomic_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix='.' + path.name + '-', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8', newline='\n') as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def save(path, value, kind=None):
    if kind:
        validate(kind, value)
    atomic_text(path, render(value))


def immutable(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != text.encode('utf-8'):
            raise RecordError('Attempt to rebind immutable file: ' + str(path))
        return
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(text)


def check_request(project, request):
    """Check the same budget and input pins before reasoning and before applying a return."""
    if request['budget']['status'] != 'pass':
        raise RecordError('Model input budget is not verified.')
    if request['input_digest'] != digest(render(request['model_input']).encode('utf-8')):
        raise RecordError('Model input digest mismatch.')
    for reference in request['input_refs']:
        resolve_pin(project, reference)


def validate_reasoning(request, result):
    validate('reasoning_result', result)
    if result['status'] == 'completed':
        validate('payload_' + request['role'], result['payload'])
    else:
        validate('need', result['payload'])
        need = result['payload']
        if (need['kind'] == 'context') != bool(need['refs']):
            raise RecordError('Only a context request carries nonempty exact retrieval refs.')
    return result


def validate_response(project, request_path, response_path):
    return validate_return(project, request_path, read(response_path))


def validate_return(project, request_path, response):
    request = load('request', request_path)
    validate('response', response)
    if (response['request_id'] != request['id'] or
            response['request_digest'] != digest(Path(request_path).read_bytes()) or
            response['executor'] != request['executor']['id']):
        raise RecordError('Response does not belong to this request/executor/version.')
    check_request(project, request)
    content = {key: response[key] for key in ('status', 'message', 'payload')}
    validate_reasoning(request, content)
    if 'reasoning_ref' in response:
        result = load('reasoning_result', resolve_pin(project, response['reasoning_ref']))
        if result != content:
            raise RecordError('Agent return differs from retained reasoning output.')
    return request, response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind')
    parser.add_argument('record', type=Path)
    args = parser.parse_args()
    try:
        load(args.kind, args.record)
        print(json.dumps({'result': 'pass', 'scope': 'structure only', 'record': str(args.record)}))
        return 0
    except Exception as exc:
        print(json.dumps({'result': 'error', 'message': str(exc)}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
