"""Synthetic representation/engine/integration checks, not a model or project run."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from business_logic import (validate_block, companion_bytes, prepare_companions,
                            runtime_identity, sha, same_value)
from checks_preflight import preflight
from validate_artifact import validate_artifact
from validate_records import FRAMEWORK, read, save, digest, RecordError, package_for
from trace_catalog import validate_links, rebuild_projection, element_ids
from agent_tools import cached_check
from orchestrate import run, register_content_commit
import test_file_orchestration as fixtures


METRIC = FRAMEWORK / 'templates/metric'
SPEC = FRAMEWORK / 'templates/scoped-specification'


def feel():
    return deepcopy(read(METRIC / 'examples/valid-feel.yaml')['metric']['metrics'][0]['calculation'])


def dmn():
    doc = read(SPEC / 'examples/valid-dmn.yaml')
    block = doc['scoped_specification']['requirements'][0]['text']
    return deepcopy(block), (SPEC / 'examples' / block['file']).read_text(encoding='utf-8')


def status(findings):
    return max((s for s, _ in findings), key={'pass': 0, 'incomplete': 1, 'error': 2}.get, default='pass')


class BusinessLogicTests(unittest.TestCase):
    def test_examples_preflight_and_real_engine(self):
        self.assertTrue(runtime_identity()['available'])
        for package, names in [(METRIC, [('valid-feel', 'pass'), ('invalid-feel', 'error')]),
                               (SPEC, [('valid-dmn', 'pass')])]:
            preflight(package)
            for name, result in names:
                report = validate_artifact(package, package / 'examples' / (name + '.yaml'))
                self.assertEqual(report['execution'], 'completed', report)
                self.assertEqual(report['local_result'], result, report)
                self.assertIn('business_logic', report['executor'])

    def test_feel_arithmetic_decimal_boundaries_and_unknowns(self):
        cases = [('count * mass', '750', 'pass'), ('0.1 + 0.2', '0.3', 'pass'),
                 ('-count', '-3', 'pass'), ('count > 1', 'true', 'pass'),
                 ('null', 'null', 'pass'), ('null = null', 'true', 'pass'),
                 ('count = null', 'false', 'pass'), ('null != 1', 'true', 'pass'),
                 ('"x" = "x"', 'true', 'pass'), ('true != false', 'true', 'pass'),
                 ('count < null', 'null', 'incomplete'), ('null > null', 'null', 'incomplete'),
                 ('"1" = 1', 'null', 'incomplete'), ('true = 1', 'null', 'incomplete'),
                 ('"a" < "b"', 'true', 'incomplete'), ('count between 1 and 4', 'true', 'incomplete'),
                 ('count + unknown', '0', 'error'), ('count +', '0', 'error'),
                 ('count * mass', '751', 'error'), ('1 / 3', '0', 'incomplete'),
                 ('1 / 0', '0', 'incomplete'), ('1.00000000000000001', '1', 'incomplete'),
                 ('now()', '0', 'incomplete'), ('if count > 0 then 1 else 0', '1', 'incomplete')]
        for expression, expected, wanted in cases:
            with self.subTest(expression=expression):
                block = feel(); block['expression'] = expression
                block['examples'] = [dict(block['examples'][0], expected=expected)]
                block['output_schema'] = json.dumps({'$schema': 'https://json-schema.org/draft/2020-12/schema',
                                                    'type': ['number', 'boolean', 'null']})
                result = validate_block(block)
                self.assertEqual(status(result), wanted, result)

    def test_input_contract_missing_wrong_type_extra_fields_and_schema_dialect(self):
        for value in ('{"count":3}', '{"count":true,"mass":250}', '{"count":3,"mass":250,"extra":1}'):
            block = feel(); block['examples'][0]['inputs'] = value
            self.assertEqual(status(validate_block(block)), 'error')
        block = feel(); block['input_schema'] = '{"$schema":"https://json-schema.org/draft/2020-12/schema","$ref":"https://remote.invalid/schema"}'
        self.assertEqual(status(validate_block(block)), 'incomplete')
        block = feel(); block['examples'] = []
        self.assertEqual(status(validate_block(block)), 'incomplete')
        self.assertFalse(same_value({'x': True}, {'x': 1}))
        self.assertTrue(same_value({'x': 1.0}, {'x': 1}))

    def test_dmn_gap_overlap_and_first_policy(self):
        block, xml = dmn()
        self.assertEqual(validate_block(block, xml), [])
        gap = xml.replace('<text>"member"</text>', '<text>"other"</text>')
        self.assertEqual(status(validate_block(block, gap)), 'error')
        overlap = xml.replace('<text>"standard"</text>', '<text>-</text>')
        self.assertEqual(status(validate_block(block, overlap)), 'error')
        first = overlap.replace('hitPolicy="UNIQUE"', 'hitPolicy="FIRST"')
        block['examples'][0]['expected'] = '{"discount":0}'
        self.assertEqual(validate_block(block, first), [])
        # Exercise finite numeric boundaries and literal null with the real engine.
        for field, test, example in [({'type': 'integer', 'enum': [0, 1, 2]}, '[0..1]', '2'),
                                     ({'type': ['string', 'null'], 'enum': ['standard', None]}, '"standard"', 'null')]:
            block, xml = dmn()
            schema = json.loads(block['input_schema']); schema['properties']['tier'] = field
            block['input_schema'] = json.dumps(schema)
            block['examples'][0]['inputs'] = '{"tier":' + example + '}'
            xml = xml.replace('<text>"standard"</text>', '<text>' + test + '</text>').replace('<text>"member"</text>', '<text>' + example + '</text>')
            if field['type'] == 'integer': xml = xml.replace('typeRef="string"', 'typeRef="number"')
            self.assertEqual(validate_block(block, xml), [])

    def test_dmn_integrity_types_and_unsupported_constructs(self):
        block, xml = dmn()
        for changed in [xml.replace('href="#tierInput"', 'href="#missing"'),
                        xml.replace('id="memberRule"', 'id="standardRule"'),
                        xml.replace('id="memberRule"', 'id="__proto__"'),
                        xml.replace('typeRef="string"', 'typeRef="number"'),
                        xml.replace('<outputEntry><text>10</text>', '<outputEntry><text>true</text>'),
                        xml.replace('<definitions ', '<!DOCTYPE x [<!ENTITY x "bad">]><definitions ', 1)]:
            with self.subTest(xml=changed[:100]):
                self.assertEqual(status(validate_block(block, changed)), 'error')
        for changed in [xml.replace('hitPolicy="UNIQUE"', 'hitPolicy="ANY"'),
                        xml.replace('<text>"member"</text>', '<text>&lt; null</text>'),
                        xml.replace('<text>"member"</text>', '<text>1</text>'),
                        xml.replace('<text>"member"</text>', '<text>[1..3]</text>'),
                        xml.replace('<definitions ', '<definitions xmlns:custom="urn:custom" custom:behavior="x" ', 1),
                        xml.replace('<text>"member"</text>', '<text>&lt; (1 / 3)</text>'),
                        xml.replace('http://www.omg.org/spec/DMN/20151101/dmn.xsd', 'https://www.omg.org/spec/DMN/20230324/MODEL/')]:
            self.assertEqual(status(validate_block(block, changed)), 'incomplete')
        block['bindings'][0]['locator'] = 'missing'
        self.assertEqual(status(validate_block(block, xml)), 'error')

    def test_no_false_complete_coverage_or_unbounded_execution(self):
        block, xml = dmn(); block['coverage'] = 'examples'
        self.assertEqual(status(validate_block(block, xml)), 'incomplete')
        block['coverage'] = 'complete'
        schema = json.loads(block['input_schema']); del schema['properties']['tier']['enum']
        block['input_schema'] = json.dumps(schema)
        self.assertEqual(status(validate_block(block, xml)), 'incomplete')
        schema['properties']['tier']['enum'] = [str(n) for n in range(4097)] + ['member']
        block['input_schema'] = json.dumps(schema)
        self.assertEqual(status(validate_block(block, xml)), 'incomplete')
        block = feel()
        with patch('business_logic.subprocess.run', side_effect=subprocess.TimeoutExpired('node', 10)):
            self.assertEqual(status(validate_block(block)), 'incomplete')

    def test_companion_references_are_hashed_immutable_and_bounded(self):
        document = read(SPEC / 'examples/valid-dmn.yaml')
        entry = document['scoped_specification']['requirements'][0]
        block = entry['text']
        with tempfile.TemporaryDirectory(prefix='aipdlc-logic-') as name:
            root = Path(name); path = root / 'workspace/artifacts/scoped-specification/art-1.yaml'
            path.parent.mkdir(parents=True)
            block['content'] = dmn()[1]
            writes = prepare_companions(root, document, None)
            self.assertNotIn('content', block)
            for location, text in writes.items(): (root / location).write_bytes(text.encode())
            old = deepcopy(document)
            self.assertEqual(prepare_companions(root, document, old), writes)
            native, data = companion_bytes(path, document, entry, block)
            native.write_bytes(data + b' ')
            with self.assertRaisesRegex(ValueError, 'digest'): companion_bytes(path, document, entry, block)
            block['file'] = '../escape.dmn'
            with self.assertRaises(ValueError): companion_bytes(path, document, entry, block)


class BusinessLogicIntegrationTests(unittest.TestCase):
    def route(self, kind):
        fixture = fixtures.FileOrchestrationTests(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        package = package_for(kind)
        value = read(package / 'examples' / ('valid-dmn.yaml' if kind == 'scoped_specification' else 'valid-feel.yaml'))
        role = 'requirements' if kind == 'scoped_specification' else 'product-strategy'
        fixture.assignment['packages'] = [{'artifact_type': kind, 'template_version': value['header']['template_version']}]
        fixture.assignment['executors'][role] = deepcopy(fixture.assignment['executors']['requirements'])
        fixture.persist_assignment(); fixture.policy['require_l4'] = True; fixture.persist_policy()
        test = self
        class Adapter:
            def respond(self, data, executor, exchange):
                current = data['output_contract']['payload']['$ref'].split('payload_')[1]
                if current == 'knowledge':
                    payload = fixture.knowledge({'model_input': data}); payload['groups'][0]['pod'] = role
                elif current == 'verification':
                    if kind == 'scoped_specification':
                        native = [d for d in data['dependencies'] if d.get('ref', {}).get('location', '').endswith('.dmn')]
                        test.assertEqual(len(native), 1)
                        test.assertEqual(native[0]['text'], dmn()[1])
                    payload = {'result': 'pass', 'observations': [], 'examined': data['scope'],
                               'candidate_refs': [{k:d['header'][k] for k in ('artifact_id','revision')} for d in data['candidates']],
                               'independence': 'independent', 'evidence': 'Synthetic transport check only.'}
                else:
                    test.assertIn('business_logic_schema', data['records']['package'])
                    body = deepcopy(value[kind])
                    def rename(v):
                        if isinstance(v, dict): return {k: ('new:'+x if k=='id' else rename(x)) for k,x in v.items()}
                        if isinstance(v, list): return [rename(x) for x in v]
                        return v
                    body = rename(body)
                    if kind == 'scoped_specification':
                        b=body['requirements'][0]['text']; b['content']=dmn()[1]; b.pop('file'); b.pop('digest')
                    links = [{'from': ident, 'relation':'derived_from', **ref} for ident in element_ids(body) for ref in data['scope']]
                    payload = {'processed':data['scope'], 'candidates':[{'artifact_id':next(iter(data['headers'])),
                        'title':'Synthetic business logic', 'description':'Synthetic transport and checks, not source fidelity.',
                        'traceability':links, kind:body}], 'findings':[], 'handling':[], 'ownership':'Fixture owner.'}
                    if role == 'requirements': payload['context_selection']=[]
                return {'status':'completed', 'message':'Synthetic response.', 'payload':payload}
        result = run(fixture.root, fixtures.WI, reasoning=Adapter())
        self.assertEqual(result['action'], 'completed', result)
        return fixture, fixture.root / result['outputs'][0]['location']

    def test_real_agent_routes_and_l4_receive_exact_native_content(self):
        for kind in ('metric','scoped_specification'):
            fixture, path = self.route(kind)
            self.assertEqual(validate_links(fixture.root, path)['result'], 'pass')
            self.assertEqual(validate_artifact(package_for(kind), path)['local_result'], 'pass')

    def test_tampering_invalidates_evidence_and_projection_rebuild(self):
        fixture, path = self.route('scoped_specification')
        report = read(fixture.folder / 'report.yaml'); output = report['outputs'][-1]
        self.assertIsNotNone(cached_check(fixture.root, report, 'L0-L2', output))
        document = read(path); entry = document['scoped_specification']['requirements'][0]
        native, data = companion_bytes(path, document, entry, entry['text'])
        projected = fixture.root / 'projection/specifications/scoped-specification' / native.name
        self.assertEqual(projected.read_bytes(), data)
        projected.write_text('broken view')
        with self.assertRaises(RecordError): rebuild_projection(fixture.root)
        projected.unlink()
        rebuild_projection(fixture.root); self.assertEqual(projected.read_bytes(), data)
        native.write_bytes(data + b' ')
        self.assertIsNone(cached_check(fixture.root, report, 'L0-L2', output))
        self.assertIsNone(cached_check(fixture.root, report, 'L3', output))
        self.assertEqual(validate_artifact(SPEC, path)['local_result'], 'error')
        with self.assertRaises(RecordError): rebuild_projection(fixture.root)

    def test_content_commit_requires_companion_bytes(self):
        fixture, path = self.route('scoped_specification')
        report = read(fixture.folder / 'report.yaml')
        # Stage a new approval revision; its native reference resolves to the same
        # immutable file in canonical storage, not to an invented copy in deltas.
        original = report['outputs'][-1]
        document = read(path); document['header'].update(revision='2', status='approved', approver='human-po')
        path = fixture.folder / 'deltas/approval-art-0001-r2.yaml'
        save(path, document)
        report['approval_candidates'] = [{**original, 'revision':'2', 'location':path.relative_to(fixture.root).as_posix(), 'digest':digest(path.read_bytes())}]
        self.assertEqual(validate_artifact(SPEC,path)['local_result'],'pass')
        save(fixture.folder / 'report.yaml', report, 'report')
        def git(*args):
            return subprocess.check_output(['git','-C',str(fixture.root),*args],stderr=subprocess.STDOUT,text=True).strip()
        git('init','-q');git('config','user.name','Synthetic');git('config','user.email','fixture@example.invalid');git('config','core.autocrlf','false')
        git('add','--',path.relative_to(fixture.root).as_posix());git('commit','-qm','Synthetic owner only')
        with self.assertRaises(RecordError): register_content_commit(fixture.root, fixtures.WI, fixture.root, git('rev-parse','HEAD'))
        native=next((fixture.root/'workspace/artifacts/scoped-specification').glob('*.dmn'));git('add','--',native.relative_to(fixture.root).as_posix());git('commit','-qm','Synthetic companion')
        content=register_content_commit(fixture.root, fixtures.WI, fixture.root, git('rev-parse','HEAD'))
        self.assertEqual(len(content['files']),2)


if __name__ == '__main__':
    unittest.main()
