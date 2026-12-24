import json, yaml
from jsonschema import Draft202012Validator
import xml.etree.ElementTree as ET

base = r'd:\Projects\ai-pdlc\templates\work-item-state'

# 1. JSON files parse
schema = json.load(open(base + r'\schema.json', encoding='utf-8'))
checks_schema = json.load(open(base + r'\checks-schema.json', encoding='utf-8'))
print('JSON parse: OK')

# 2. YAML files parse
template = yaml.safe_load(open(base + r'\template.yaml', encoding='utf-8'))
checks = yaml.safe_load(open(base + r'\checks.yaml', encoding='utf-8'))
print('YAML parse: OK')

# 3. checks.yaml validates against checks-schema.json
Draft202012Validator(checks_schema).validate(checks)
print('checks.yaml vs checks-schema.json: OK')

# 4. valid.yaml validates against schema.json
valid = yaml.safe_load(open(base + r'\examples\valid.yaml', encoding='utf-8'))
Draft202012Validator(schema).validate(valid)
print('valid.yaml vs schema.json: OK')

# 5. each invalid specimen must fail
raw = open(base + r'\examples\invalid.yaml', encoding='utf-8').read()
docs = [d for d in yaml.safe_load_all(raw) if d is not None]
print('invalid specimens found:', len(docs))
for i, doc in enumerate(docs, 1):
    errors = sorted(Draft202012Validator(schema).iter_errors(doc), key=lambda e: list(e.path))
    if not errors:
        print('  INVALID-%d: UNEXPECTEDLY VALID' % i)
        continue
    locs = ['/'.join(map(str, list(e.path))) for e in errors]
    print('  INVALID-%d: fails at %s' % (i, locs[:3]))

# 7. L2 simulation: unique checks over declared collections
def select(doc, path):
    # supports only $.field and [*] segments
    assert path.startswith('$.'), path
    segs = path[2:].replace('[*]', '.[*]').split('.')

    def walk(cur, rest):
        if not rest:
            return cur
        seg = rest[0]
        if seg == '[*]':
            return [walk(c, rest[1:]) for c in cur]
        return walk(cur[seg], rest[1:])

    return walk(doc, segs)

def flatten(vals):
    out = []
    for v in vals:
        if isinstance(v, list):
            out.extend(flatten(v))
        else:
            out.append(v)
    return out

def l2_unique(doc, collection_path):
    vals = flatten(select(doc, collection_path))
    non_null = [v for v in vals if v is not None]
    return len(non_null) == len(set(non_null))

collections = {
    'transition_ids': '$.transitions[*].id',
    'gate_ids': '$.gates[*].gate',
    'pin_names': '$.pins[*].name',
    'escalation_ids': '$.escalations[*].id',
    'blocker_ids': '$.blockers[*].id',
}

print('L2 unique checks:')
print('  valid.yaml:', all(l2_unique(valid, p) for p in collections.values()))
for i, doc in enumerate(docs, 1):
    fails = [name for name, p in collections.items() if not l2_unique(doc, p)]
    print('  INVALID-%d: unique violations in %s' % (i, fails or 'none'))

# 8. drawio XML well-formed
ET.parse(r'd:\Projects\ai-pdlc\governance\architecture.drawio')
print('architecture.drawio XML: OK')