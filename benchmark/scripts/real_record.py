#!/usr/bin/env python3
"""Offline real-mode run-record validator (R26, #990; design docs/research/0238-r26-run-record-design.md).

Checks the FORM of a `mode: real` record against manifest bytes and a plan derived from them. No
runner, model, provider or LabVIEW is run; every fixture is generated in code from toy values.
Accepting a real record under R26 stays BLOCKED on G1-G3 (owner material, restricted store, provider
facts): this validator does not show that any real runner produces such records, and a record it
accepts is still capped at `unverified` by score_record.py. Nothing here asserts LabVIEW behaviour.

run_record.py and runner_contract.py are protected pinned inputs and are imported, not edited:
require/exact/parse/is_hash/bind_manifest/score_answer from run_record, plan_runs/validate_manifest
from runner_contract (a real manifest is relabelled for validate_manifest after synthetic provenance
is refused, so its shape check is reused). run_record.validate and runner_contract.audit cannot be
called on real records (they require synthetic provenance), hence validate_real and audit_real.

Decisions (#1049; #1045 findings F3, F4, F5):
F3 over-budget record marked exhausted: validate_real accepts it only if consistently marked
   (exceeded budget listed in exhausted_budgets, outcome != complete), so the observation can be
   preserved; audit_real refuses any over-budget record outright, the stricter rule that
   runner_contract.audit applies (runner_contract.py:191-201). The design gave no reason to relax it.
F4 provider usage mapping: used only by tests, passed as an argument, never stored in a record. Format
   {'format': 'test-local-v1', 'total_tokens': 'input_plus_output'}. Without a mapping every real record
   is refused (provider-provenance fields need one). The record field provider_usage_mapping stays null.
F5 schema: top-level {'mode': 'real', 'fields': {...}}. Fields = run_record populated names minus
   raw_request, plus raw_requests (ordered list, one entry per model turn; effective_prompt_sha256 is the
   sha256 of the first), attempt_order (int >= 1, part of record_id) and chain_head. Raw bytes are
   {'encoding': 'utf-8'|'base64', 'data': str, 'sha256': hex of the decoded bytes}; base64 must be
   canonical. record_id = sha256 of manifest_sha256:plan_sha256:pair_id:arm:repetition_id:attempt_order.
   chain: h0 = sha256('real-record-chain-v1:' + record_id); h = sha256(h + sha256(canonical event
   JSON)) over the requests in order, the tool calls in order, then the response; chain_head = final h
   (tamper evidence only, G4). Timestamps are UTC with exactly 3 fractional digits
   (YYYY-MM-DDTHH:MM:SS.mmmZ). elapsed_ms (runner monotonic clock) may differ from finished - started
   by at most 50 ms; the same tolerance applies per tool call. Tool calls are sequential and may not
   overlap (G8): each has started_at/finished_at inside the record window, in order, and their
   elapsed_ms sum to tool_time_ms exactly. Provenance is one fixed kind per field (PROV); mixed or
   synthetic provenance and ids starting 'synthetic:' are refused.
Duplicate record ids cannot occur without a duplicate repetition id (record_id includes the slot), so
audit_real checks only repetition-id duplicates, which also refuses a second attempt for a slot.
"""
import argparse
import base64
import binascii
from copy import deepcopy
from datetime import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'benchmark/scripts' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RR = load('run_record')
RC = load('runner_contract')
require, exact = RR.require, RR.exact

MODE = 'real'
UNDECIDED = RR.UNDECIDED
FIELDS = (RR.POPULATED - {'raw_request'}) | {'raw_requests', 'attempt_order', 'chain_head'}
PROV = {}
for _names, _kind in (
        ('schema_version attempt_order session_id started_at finished_at elapsed_ms tool_time_ms '
         'tool_call_count tool_calls reader_context_tokens truncated exhausted_budgets outcome '
         'raw_requests errors', 'runner'),
        ('model_identity queue_time_ms retry_count cached_input_tokens input_tokens output_tokens '
         'raw_response', 'provider'),
        ('case_id pair_id repetition_id arm common_prompt_sha256 input_evidence', 'manifest'),
        ('record_id manifest_sha256 effective_prompt_sha256 total_tokens answer_claims answer_status '
         'answer_limitations reader_fidelity chain_head', 'derived')):
    PROV.update(dict.fromkeys(_names.split(), _kind))
require(set(PROV) == FIELDS, 'provenance table does not cover the real field set')

TEST_USAGE_MAPPING = {'format': 'test-local-v1', 'total_tokens': 'input_plus_output'}
ELAPSED_TOLERANCE_MS = 50
TIMESTAMP = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z')
BUDGETS = ('total_tokens', 'context', 'output', 'wall_time', 'tool_calls', 'quota')
OUTCOMES = ('complete', 'unsupported', 'error', 'interrupted')
STATUSES = ('complete', 'unsupported', 'error')
BASE_REQUIRED = ('exact_model_snapshot', 'common_prompt_and_hash', 'question_input_hashes',
                 'original_artifact_set_and_hashes', 'arm_specific_tool_instructions',
                 'matched_total_token_budget', 'matched_context_budget', 'matched_output_budget',
                 'matched_wall_time_budget', 'tool_call_limits_and_accounting',
                 'independent_repetitions_per_case_arm', 'paired_arm_randomization', 'sampling_order')
TOOL_REQUIRED = ('tool_schema', 'reader_commit', 'reader_configuration')
COUNTERS = ('elapsed_ms', 'tool_time_ms', 'queue_time_ms', 'input_tokens', 'output_tokens',
            'total_tokens', 'reader_context_tokens', 'cached_input_tokens', 'retry_count',
            'tool_call_count')
CALL_KEYS = ('call_id', 'started_at', 'finished_at', 'request', 'response', 'elapsed_ms', 'error')


def real_id(value, label):
    require(isinstance(value, str) and bool(value.strip()) and not value.startswith('synthetic:'),
            label + ': real identifier required')


def ts_ms(value, label):
    require(isinstance(value, str) and TIMESTAMP.fullmatch(value) is not None,
            label + ': millisecond UTC timestamp required')
    try:
        delta = datetime.strptime(value, '%Y-%m-%dT%H:%M:%S.%fZ') - datetime(1970, 1, 1)
    except ValueError:
        raise ValueError(label + ': millisecond UTC timestamp required')
    return (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000


def raw_bytes(item, label):
    exact(item, ('encoding', 'data', 'sha256'), label)
    require(isinstance(item['data'], str) and item['encoding'] in ('utf-8', 'base64'),
            label + ': encoding invalid')
    if item['encoding'] == 'utf-8':
        data = item['data'].encode('utf-8')
    else:
        try:
            data = base64.b64decode(item['data'], validate=True)
        except (binascii.Error, ValueError):
            raise ValueError(label + ': base64 invalid')
        require(base64.b64encode(data).decode('ascii') == item['data'], label + ': base64 not canonical')
    require(RR.is_hash(item['sha256']) and hashlib.sha256(data).hexdigest() == item['sha256'],
            label + ': raw hash mismatch')
    return data


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'))


def expected_record_id(f, plan_sha256):
    return RR.sha(':'.join((f['manifest_sha256'], plan_sha256, f['pair_id'], f['arm'],
                            f['repetition_id'], str(f['attempt_order']))))


def chain_head(f):
    head = RR.sha('real-record-chain-v1:' + f['record_id'])
    events = [{'kind': 'request', 'sha256': r['sha256']} for r in f['raw_requests']]
    events += [{'kind': 'tool_call', 'call_id': c['call_id'], 'started_at': c['started_at'],
                'finished_at': c['finished_at'], 'elapsed_ms': c['elapsed_ms'], 'error': c['error'],
                'request_sha256': c['request']['sha256'], 'response_sha256': c['response']['sha256']}
               for c in f['tool_calls']]
    events.append({'kind': 'response', 'sha256': f['raw_response']['sha256']})
    for event in events:
        head = RR.sha(head + RR.sha(canon(event)))
    return head


def load_manifest(manifest_bytes, arm=None):
    """Parse manifest bytes; refuse synthetic or unpopulated manifests; return {name: value}."""
    require(isinstance(manifest_bytes, bytes), 'manifest bytes required')
    manifest = RR.parse(manifest_bytes.decode('utf-8'))
    require(isinstance(manifest, dict) and isinstance(manifest.get('fields'), dict), 'manifest fields absent')
    items = manifest['fields']
    require(all(isinstance(i, dict) and i.get('provenance') != 'synthetic' for i in items.values()),
            'synthetic manifest refused in real mode')
    for name in BASE_REQUIRED + (TOOL_REQUIRED if arm == 'tool' else ()):
        require(isinstance(items.get(name), dict) and items[name].get('value') is not None,
                'manifest value required: ' + name)
    shape = deepcopy(manifest)
    for item in shape['fields'].values():
        if item.get('value') is not None:
            item['provenance'] = 'synthetic'  # validate_manifest checks shape only; real provenance was vetted above
    RC.validate_manifest(shape, RR.parse(RC.TEMPLATE.read_text()))
    return {k: v['value'] for k, v in items.items()}


def plan_real(manifest_bytes):
    """Deterministic plan of the manifest, via runner_contract.plan_runs, with non-synthetic ids."""
    val = load_manifest(manifest_bytes)
    manifest = RR.parse(manifest_bytes.decode('utf-8'))
    strip = lambda text: text.split(':', 1)[1]
    runs = [{'index': r['index'], 'case_id': r['case_id'], 'arm': r['arm'], 'repetition': r['repetition'],
             'pair_id': strip(r['pair_id']), 'repetition_id': strip(r['repetition_id'])}
            for r in RC.plan_runs(manifest, manifest_bytes)['runs']]
    return {'manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(), 'cases': sorted(val['question_input_hashes']),
            'runs': runs, 'plan_sha256': RR.sha(json.dumps(runs, sort_keys=True))}


def exceeded(f, val):
    limits = (('total_tokens', f['total_tokens'], val['matched_total_token_budget']['max_total_tokens']),
              ('output', f['output_tokens'], val['matched_output_budget']['max_output_tokens']),
              ('context', f['reader_context_tokens'], val['matched_context_budget']['max_context_tokens']),
              ('wall_time', f['elapsed_ms'], val['matched_wall_time_budget']['max_wall_ms']),
              ('tool_calls', f['tool_call_count'], val['tool_call_limits_and_accounting']['max_tool_calls']))
    require(all(type(cap) is int and cap >= 0 for _, _, cap in limits), 'manifest budget invalid')
    return [name for name, used, cap in limits if used > cap]


def validate_real(record, manifest_bytes, usage_mapping=None):
    """Accept a mode: real record only if its form, bindings and accounting hold (checks 1, 2, 4-9)."""
    require(isinstance(record, dict) and record.get('mode') == MODE, 'mode: real required')
    exact(record, ('mode', 'fields'), 'record')
    fields = record['fields']
    exact(fields, FIELDS | UNDECIDED, 'record field list')
    for key, item in fields.items():
        if key in UNDECIDED:
            exact(item, ('value', 'reason'), key)
            require(item['value'] is None and isinstance(item['reason'], str)
                    and bool(item['reason'].strip()), key + ': null with reason required')
        else:
            exact(item, ('value', 'provenance'), key)
            require(item['provenance'] != 'synthetic', key + ': synthetic provenance refused in real mode')
            require(item['provenance'] == PROV[key], key + ': provenance not allowed')
            require(item['value'] is not None, key + ': value required')
    require(isinstance(usage_mapping, dict), 'provider usage mapping required')
    exact(usage_mapping, ('format', 'total_tokens'), 'usage mapping')
    require(usage_mapping == TEST_USAGE_MAPPING, 'usage mapping: unsupported')
    f = {key: item['value'] for key, item in fields.items()}
    require(type(f['schema_version']) is int and f['schema_version'] == 1, 'schema version')
    for key in ('case_id', 'pair_id', 'repetition_id', 'model_identity', 'session_id'):
        real_id(f[key], key)
    require(f['arm'] in ('no-tool', 'tool'), 'unknown arm')
    require(type(f['attempt_order']) is int and f['attempt_order'] >= 1, 'attempt_order: positive integer required')
    for key in ('record_id', 'manifest_sha256', 'common_prompt_sha256', 'effective_prompt_sha256', 'chain_head'):
        require(RR.is_hash(f[key]), key + ': SHA256 required')
    # Check 2: manifest content binding, values copied by the record must equal the manifest's.
    RR.bind_manifest(record, manifest_bytes)
    val = load_manifest(manifest_bytes, f['arm'])
    require(f['model_identity'] == val['exact_model_snapshot'], 'model_identity does not match manifest')
    require(f['common_prompt_sha256'] == val['common_prompt_and_hash']['sha256'],
            'common_prompt_sha256 does not match manifest')
    require(f['case_id'] in val['question_input_hashes'], 'case_id not in manifest')
    require(isinstance(f['input_evidence'], list) and bool(f['input_evidence']), 'input evidence required')
    for item in f['input_evidence']:
        exact(item, ('kind', 'identity', 'sha256'), 'input evidence')
        require(all(isinstance(item[k], str) and bool(item[k]) and not item[k].startswith('synthetic:')
                    for k in ('kind', 'identity')) and RR.is_hash(item['sha256']), 'real input evidence required')
    evidence = {item['sha256'] for item in f['input_evidence']}
    require(val['original_artifact_set_and_hashes'][f['case_id']] in evidence,
            'input evidence does not match manifest')
    # Check 4: raw bytes, record id and hash chain.
    require(isinstance(f['raw_requests'], list) and bool(f['raw_requests']), 'raw_requests: ordered list required')
    for index, request in enumerate(f['raw_requests']):
        raw_bytes(request, 'raw_requests[%d]' % index)
    response = raw_bytes(f['raw_response'], 'raw_response')
    require(f['effective_prompt_sha256'] == f['raw_requests'][0]['sha256'], 'effective prompt hash mismatch')
    calls = f['tool_calls']
    require(isinstance(calls, list) and type(f['tool_call_count']) is int and len(calls) == f['tool_call_count'],
            'tool call count mismatch')
    for index, call in enumerate(calls):
        exact(call, CALL_KEYS, 'tool call')
        real_id(call['call_id'], 'call_id')
        raw_bytes(call['request'], 'tool_calls[%d].request' % index)
        raw_bytes(call['response'], 'tool_calls[%d].response' % index)
        require(type(call['elapsed_ms']) is int and call['elapsed_ms'] >= 0, 'tool time invalid')
        require(call['error'] is None or isinstance(call['error'], str), 'tool error invalid')
    require(f['record_id'] == expected_record_id(f, plan_real(manifest_bytes)['plan_sha256']), 'record_id mismatch')
    require(f['chain_head'] == chain_head(f), 'chain head mismatch')
    # Check 6: accounting, millisecond times, sequential tool calls.
    for key in COUNTERS:
        require(type(f[key]) is int and f[key] >= 0, key + ': nonnegative integer required')
    require(f['total_tokens'] == f['input_tokens'] + f['output_tokens'], 'token total mismatch')
    require(max(f['reader_context_tokens'], f['cached_input_tokens']) <= f['input_tokens'],
            'input token subsets exceed input')
    start, end = ts_ms(f['started_at'], 'started_at'), ts_ms(f['finished_at'], 'finished_at')
    require(end >= start, 'finished before started')
    require(abs(f['elapsed_ms'] - (end - start)) <= ELAPSED_TOLERANCE_MS, 'elapsed outside tolerance')
    require(f['tool_time_ms'] + f['queue_time_ms'] <= f['elapsed_ms'], 'time components exceed elapsed')
    previous = start
    for call in calls:
        a, b = ts_ms(call['started_at'], 'tool call started_at'), ts_ms(call['finished_at'], 'tool call finished_at')
        require(start <= a <= b <= end, 'tool call outside record window')
        require(a >= previous, 'overlapping tool calls refused')
        require(abs(call['elapsed_ms'] - (b - a)) <= ELAPSED_TOLERANCE_MS, 'tool call elapsed outside tolerance')
        previous = b
    require(sum(c['elapsed_ms'] for c in calls) == f['tool_time_ms'], 'tool time sum mismatch')
    require(type(f['truncated']) is bool, 'truncated flag invalid')
    require(isinstance(f['exhausted_budgets'], list) and all(x in BUDGETS for x in f['exhausted_budgets']),
            'unknown exhausted budget')
    require(f['outcome'] in OUTCOMES, 'unknown outcome')
    require(f['answer_status'] in STATUSES, 'unknown answer status')
    for key in ('answer_limitations', 'errors'):
        require(isinstance(f[key], list) and all(isinstance(x, str) for x in f[key]), key + ': string list required')
    # Check 9: fidelity is a constant by arm; keys and verdicts have no field (exact field list above).
    require(f['reader_fidelity'] == ('not_applicable' if f['arm'] == 'no-tool' else 'not_measured'),
            'reader fidelity applicability mismatch')
    if f['arm'] == 'no-tool':
        require(f['tool_call_count'] == f['tool_time_ms'] == f['reader_context_tokens'] == 0,
                'no-tool arm has reader usage')
    # Check 7: budgets and outcome must agree (audit_real refuses over-budget records outright, F3).
    over = exceeded(f, val)
    require(set(over) <= set(f['exhausted_budgets']), 'budget exceeded but not marked exhausted')
    require(not f['exhausted_budgets'] or f['outcome'] != 'complete', 'exhausted budget but outcome complete')
    # Check 8: answer fields are a parse of the raw response, never a repair of it.
    require(isinstance(f['answer_claims'], list), 'claims list required')
    for index, claim in enumerate(f['answer_claims']):
        exact(claim, ('claim_id', 'answer', 'conditions', 'citations', 'source_pointer'), 'claim')
        require(claim['source_pointer'] == '/claims/%d' % index, 'claim source pointer mismatch')
        real_id(claim['claim_id'], 'claim_id')
        require(isinstance(claim['answer'], str) and bool(claim['answer'].strip()), 'claim answer required')
        require(isinstance(claim['conditions'], list) and all(isinstance(x, str) for x in claim['conditions']),
                'claim conditions invalid')
        require(isinstance(claim['citations'], list) and bool(claim['citations']), 'claim citation missing')
        for citation in claim['citations']:
            exact(citation, ('artifact_sha256', 'locator'), 'citation')
            exact(citation['locator'], ('expression',), 'locator')
            require(RR.is_hash(citation['artifact_sha256']) and isinstance(citation['locator']['expression'], str)
                    and bool(citation['locator']['expression']), 'citation invalid')
            require(citation['artifact_sha256'] in evidence, 'citation artifact not in input evidence')
    converted = RR.score_answer(record)
    try:
        parsed = RR.parse(response.decode('utf-8'))
    except ValueError:
        parsed = None
    if isinstance(parsed, dict) and set(parsed) == {'status', 'claims', 'limitations'}:
        require(parsed == converted['answer_record'], 'answer fields disagree with raw response')
    else:
        require(f['answer_status'] == 'error' and not f['answer_claims'] and not f['answer_limitations'],
                'unparseable response requires answer_status error and no claims')


def score_answer_real(record):
    """score.py compute() inputs for a real record: run_record.score_answer with the response as text."""
    converted = RR.score_answer(record)
    text = raw_bytes(record['fields']['raw_response']['value'], 'raw_response').decode('utf-8')
    converted['raw_answer_record'] = {'text': text, 'sha256': RR.sha(text)}
    return converted


def audit_real(records, manifest_bytes, usage_mapping=None):
    """Accept a record set only if every record validates and the set matches the plan and budgets."""
    plan = plan_real(manifest_bytes)
    val = load_manifest(manifest_bytes)
    for record in records:
        validate_real(record, manifest_bytes, usage_mapping)
    flat = [{k: v['value'] for k, v in r['fields'].items()} for r in records]
    seen = set()
    for f in flat:
        require(f['repetition_id'] not in seen, 'duplicate repetition id: ' + f['repetition_id'])
        seen.add(f['repetition_id'])
    by_rep = {r['repetition_id']: r for r in plan['runs']}
    for f in flat:
        run = by_rep.get(f['repetition_id'])
        require(run is not None, 'unknown repetition id: ' + f['repetition_id'])
        require((run['case_id'], run['arm'], run['pair_id']) == (f['case_id'], f['arm'], f['pair_id']),
                'record disagrees with plan: ' + f['repetition_id'])
    arms = {}
    for f in flat:
        arms.setdefault(f['pair_id'], set()).add(f['arm'])
    for pair, present in sorted(arms.items()):
        require(present == {'no-tool', 'tool'}, 'pair missing an arm: ' + pair)
    missing = [r for r in plan['runs'] if r['repetition_id'] not in seen]
    require(not missing, 'missing planned run: %s (%s, %s)' %
            (missing[0]['repetition_id'], missing[0]['case_id'], missing[0]['arm']) if missing else '')
    for f in flat:
        over = exceeded(f, val)
        require(not over, 'budget exceeded: %s (%s)' % (','.join(over), f['repetition_id']))


# ---- toy fixtures, generated in code; values are not provider, case or LabVIEW facts ----

TOY_CASES = ('dev:alpha', 'dev:beta')
TOY_PROMPT = 'Toy common prompt; no model is called.'


def raw(data, encoding='utf-8'):
    if isinstance(data, str):
        data = data.encode('utf-8')
    text = data.decode('utf-8') if encoding == 'utf-8' else base64.b64encode(data).decode('ascii')
    return {'encoding': encoding, 'data': text, 'sha256': hashlib.sha256(data).hexdigest()}


def toy_manifest_bytes():
    template = RR.parse(RC.TEMPLATE.read_text())
    values = {
        'exact_model_snapshot': 'toy-model-0',
        'common_prompt_and_hash': {'text': TOY_PROMPT, 'sha256': RR.sha(TOY_PROMPT)},
        'question_input_hashes': {c: RR.sha('toy question ' + c) for c in TOY_CASES},
        'original_artifact_set_and_hashes': {c: RR.sha('toy artifact ' + c) for c in TOY_CASES},
        'arm_specific_tool_instructions': {'no-tool': 'toy none', 'tool': 'toy use reader'},
        'matched_total_token_budget': {'max_total_tokens': 1000},
        'matched_context_budget': {'max_context_tokens': 800},
        'matched_output_budget': {'max_output_tokens': 500},
        'matched_wall_time_budget': {'max_wall_ms': 60000},
        'tool_call_limits_and_accounting': {'max_tool_calls': 5},
        'independent_repetitions_per_case_arm': 1,
        'sampling_order': 'case-major, repetition, arm order by sha256(seed:pair_id:arm)',
        'paired_arm_randomization': {'arms': ['no-tool', 'tool'], 'seed': 7},
        'tool_schema': 'toy-tool-schema-0', 'reader_commit': 'toy-reader-commit-0',
        'reader_configuration': 'toy-reader-config-0',
    }
    require(set(values) <= set(template['fields']), 'toy value for unknown manifest field')
    fields = {name: ({'value': values[name], 'provenance': 'toy-fixture'} if name in values
                     else {'value': None, 'reason': item['reason']})
              for name, item in template['fields'].items()}
    return (json.dumps({'schema_version': 1, 'fields': fields}, indent=2) + '\n').encode('utf-8')


def reseal(record, manifest_bytes):
    """Recompute the derived record_id and chain_head after an edit."""
    f = {k: v['value'] for k, v in record['fields'].items()}
    record['fields']['record_id']['value'] = expected_record_id(f, plan_real(manifest_bytes)['plan_sha256'])
    f['record_id'] = record['fields']['record_id']['value']
    record['fields']['chain_head']['value'] = chain_head(f)
    return record


def build_record(run, manifest_bytes, claim=None, extra_evidence=()):
    val = load_manifest(manifest_bytes)
    case, arm = run['case_id'], run['arm']
    artifact = val['original_artifact_set_and_hashes'][case]
    claim = claim or {'claim_id': 'toy-claim-1', 'answer': 'Toy answer; asserts nothing about any artifact.',
                      'conditions': [], 'citations': [{'artifact_sha256': artifact,
                                                       'locator': {'expression': 'toy:locator'}}]}
    response = json.dumps({'status': 'complete', 'claims': [claim], 'limitations': []}, sort_keys=True)
    tool = arm == 'tool'
    calls = [
        {'call_id': 'call-1', 'started_at': '2026-01-01T00:00:00.100Z', 'finished_at': '2026-01-01T00:00:00.400Z',
         'request': raw('toy reader request 1'), 'response': raw(b'\x00\xffbinary reader output', 'base64'),
         'elapsed_ms': 300, 'error': None},
        {'call_id': 'call-2', 'started_at': '2026-01-01T00:00:00.500Z', 'finished_at': '2026-01-01T00:00:00.900Z',
         'request': raw('toy reader request 2'), 'response': raw(''), 'elapsed_ms': 400,
         'error': 'toy tool error'}] if tool else []
    requests = ['toy request 1; %s; %s' % (arm, run['repetition_id'])]
    if tool:
        requests.append('toy request 2 with reader output; ' + run['repetition_id'])
    values = {
        'schema_version': 1, 'attempt_order': 1, 'case_id': case, 'pair_id': run['pair_id'], 'arm': arm,
        'repetition_id': run['repetition_id'], 'manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
        'common_prompt_sha256': val['common_prompt_and_hash']['sha256'], 'effective_prompt_sha256': RR.sha(requests[0]),
        'model_identity': val['exact_model_snapshot'], 'session_id': 'toy-session-' + run['repetition_id'],
        'started_at': '2026-01-01T00:00:00.000Z', 'finished_at': '2026-01-01T00:00:02.007Z', 'elapsed_ms': 2000,
        'tool_time_ms': 700 if tool else 0, 'queue_time_ms': 20, 'input_tokens': 300, 'output_tokens': 100,
        'total_tokens': 400, 'reader_context_tokens': 120 if tool else 0, 'cached_input_tokens': 50,
        'retry_count': 0, 'tool_call_count': len(calls), 'tool_calls': calls, 'truncated': False,
        'exhausted_budgets': [], 'outcome': 'complete', 'raw_requests': [raw(t) for t in requests],
        'raw_response': raw(response), 'answer_claims': [dict(claim, source_pointer='/claims/0')],
        'answer_status': 'complete', 'answer_limitations': [],
        'input_evidence': [{'kind': 'original-artifact', 'identity': 'toy-artifact-' + case.split(':', 1)[1],
                            'sha256': artifact}] + list(extra_evidence),
        'errors': [], 'reader_fidelity': 'not_measured' if tool else 'not_applicable',
        'record_id': '0' * 64, 'chain_head': '0' * 64,
    }
    template = RR.parse(RR.TEMPLATE.read_text())['fields']
    fields = {name: {'value': value, 'provenance': PROV[name]} for name, value in values.items()}
    fields.update({name: {'value': None, 'reason': template[name]['reason']} for name in UNDECIDED})
    return reseal({'mode': MODE, 'fields': fields}, manifest_bytes)


def check():
    manifest_bytes = toy_manifest_bytes()
    plan = plan_real(manifest_bytes)
    require(plan == plan_real(manifest_bytes) and len(plan['runs']) == 4, 'plan is not deterministic')
    M = TEST_USAGE_MAPPING
    records = [build_record(run, manifest_bytes) for run in plan['runs']]
    tool_rec = next(r for r in records if r['fields']['arm']['value'] == 'tool')
    plain_rec = next(r for r in records if r['fields']['arm']['value'] == 'no-tool')
    accepted, refused = [], []

    def accept(checks, name, action):
        action()
        accepted.append({'checks': checks, 'case': name})

    def refuse(checks, name, reason, action):
        refused.append(dict(RC.expect_reject(name, reason, action), checks=checks))

    def edit(base, *changes, seal=False, mb=manifest_bytes):
        r = deepcopy(base)
        for change in changes:
            change(r['fields'])
        return reseal(r, mb) if seal else r

    def setv(name, value):
        return lambda fs: fs[name].update(value=value)

    def setp(name, prov):
        return lambda fs: fs[name].update(provenance=prov)

    def call(index, **kw):
        return lambda fs: fs['tool_calls']['value'][index].update(kw)

    def with_response(base, data, encoding='utf-8', **kw):
        changes = [setv('raw_response', raw(data, encoding))] + [setv(k, v) for k, v in kw.items()]
        return edit(base, *changes, seal=True)

    def valid(rec, mb=manifest_bytes, mapping=M):
        return lambda: validate_real(rec, mb, mapping)

    def manifest_variant(name):
        manifest = RR.parse(manifest_bytes.decode())
        manifest['fields'][name] = {'value': None, 'reason': RR.parse(RC.TEMPLATE.read_text())['fields'][name]['reason']}
        return (json.dumps(manifest, indent=2) + '\n').encode('utf-8')

    def rebound(base, mb, seal=True):
        r = edit(base, setv('manifest_sha256', hashlib.sha256(mb).hexdigest()))
        return reseal(r, mb) if seal else r

    ALL = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
    for r in records:
        accept(ALL, 'toy %s record %s' % (r['fields']['arm']['value'], r['fields']['repetition_id']['value']),
               valid(r))
    accept((3,), 'complete toy plan set (4 runs, 2 pairs)', lambda: audit_real(records, manifest_bytes, M))
    accept((6,), 'elapsed_ms 2000 vs timestamp difference 2007 ms (inside the 50 ms tolerance)', valid(tool_rec))
    accept((2, 10), 'no-tool record against a manifest without tool_schema',
           valid(rebound(plain_rec, mb := manifest_variant('tool_schema'), True), mb))
    accept((8,), 'base64-encoded response with the same bytes',
           valid(with_response(tool_rec, tool_rec['fields']['raw_response']['value']['data'], 'base64')))
    accept((8,), 'prose response with answer_status error and no claims',
           valid(with_response(tool_rec, 'Sorry, prose only.', answer_status='error', answer_claims=[],
                               answer_limitations=[])))
    over = edit(tool_rec, setv('input_tokens', 950), setv('total_tokens', 1050),
                setv('exhausted_budgets', ['total_tokens']), setv('outcome', 'error'))
    accept((7,), 'over-budget record consistently marked exhausted (outcome error)', valid(over))

    # Check 1: mode separation.
    synthetic = RR.parse(RR.TEMPLATE.read_text())
    refuse((1,), 'synthetic record to validate_real', 'mode: real required', valid(synthetic))
    refuse((1,), 'mode value other than real', 'mode: real required',
           valid(dict(deepcopy(tool_rec), mode='synthetic')))
    refuse((1,), 'real record to run_record.validate', 'record: fields',
           lambda: RR.validate(tool_rec, RR.parse(RC.SYNTHETIC.read_text())))
    bad_prov = deepcopy(synthetic)
    bad_prov['fields']['arm']['provenance'] = 'runner'
    refuse((1,), 'synthetic mode refuses non-synthetic provenance', 'arm: synthetic provenance required',
           lambda: RR.validate(bad_prov, RR.parse(RC.SYNTHETIC.read_text())))
    refuse((1, 10), 'mixed provenance (one synthetic field)', 'session_id: synthetic provenance refused in real mode',
           valid(edit(tool_rec, setp('session_id', 'synthetic'))))
    refuse((1, 10), 'synthetic: identifier in real mode', 'session_id: real identifier required',
           valid(edit(tool_rec, setv('session_id', 'synthetic:session'))))
    # Check 2: manifest binding by content.
    template_bytes = RR.MANIFEST.read_bytes()
    refuse((2, 10), 'all-null manifest template', 'manifest value required: exact_model_snapshot',
           valid(rebound(tool_rec, template_bytes, False), template_bytes))
    synthetic_bytes = RC.SYNTHETIC.read_bytes()
    refuse((2,), 'committed synthetic manifest', 'synthetic manifest refused in real mode',
           valid(rebound(tool_rec, synthetic_bytes, False), synthetic_bytes))
    refuse((2, 10), 'manifest bytes edited', RR.BINDING_REASON, valid(tool_rec, manifest_bytes + b' '))
    refuse((2,), 'manifest as text instead of bytes', 'manifest bytes required',
           valid(tool_rec, manifest_bytes.decode()))
    refuse((2, 10), 'tool arm without tool_schema', 'manifest value required: tool_schema',
           valid(rebound(tool_rec, mb := manifest_variant('tool_schema'), False), mb))
    refuse((2, 10), 'tool arm without reader_commit', 'manifest value required: reader_commit',
           valid(rebound(tool_rec, mb := manifest_variant('reader_commit'), False), mb))
    dup_text = manifest_bytes.decode().replace('{\n  "schema_version": 1,', '{\n  "schema_version": 1,\n  "schema_version": 1,', 1)
    refuse((2, 10), 'duplicate JSON key in manifest bytes', 'duplicate JSON key: schema_version',
           valid(rebound(tool_rec, dup_text.encode(), False), dup_text.encode()))
    refuse((2, 5), 'model_identity differs from manifest', 'model_identity does not match manifest',
           valid(edit(tool_rec, setv('model_identity', 'other-model'))))
    refuse((2, 5), 'common prompt hash differs from manifest', 'common_prompt_sha256 does not match manifest',
           valid(edit(tool_rec, setv('common_prompt_sha256', RR.sha('other prompt')))))
    refuse((2,), 'input evidence hash differs from manifest artifact', 'input evidence does not match manifest',
           valid(edit(tool_rec, lambda fs: fs['input_evidence']['value'][0].update(sha256=RR.sha('other')))))
    # Check 3: plan binding, duplicates, pairs.
    pair0 = plan['runs'][0]
    gone = [r for r in records if r['fields']['repetition_id']['value'] != pair0['repetition_id']]
    refuse((3, 10), 'one arm of a pair missing', 'pair missing an arm: ' + pair0['pair_id'],
           lambda: audit_real(gone, manifest_bytes, M))
    both = [r for r in records if r['fields']['pair_id']['value'] != pair0['pair_id']]
    first_missing = next(r for r in plan['runs'] if r['pair_id'] == pair0['pair_id'])
    refuse((3,), 'whole pair missing', 'missing planned run: %s (%s, %s)' %
           (first_missing['repetition_id'], first_missing['case_id'], first_missing['arm']),
           lambda: audit_real(both, manifest_bytes, M))
    rep = records[0]['fields']['repetition_id']['value']
    refuse((3,), 'duplicate repetition id', 'duplicate repetition id: ' + rep,
           lambda: audit_real(records + [deepcopy(records[0])], manifest_bytes, M))
    refuse((3,), 'second attempt for the same slot', 'duplicate repetition id: ' + rep,
           lambda: audit_real(records + [edit(records[0], setv('attempt_order', 2), seal=True)], manifest_bytes, M))
    refuse((3, 10), 'unknown repetition id', 'unknown repetition id: rep-zzz',
           lambda: audit_real([edit(records[0], setv('repetition_id', 'rep-zzz'), seal=True)] + records[1:],
                              manifest_bytes, M))
    refuse((3, 10), 'unknown plan slot (pair id changed)', 'record disagrees with plan: ' + rep,
           lambda: audit_real([edit(records[0], setv('pair_id', 'pair-zzz'), seal=True)] + records[1:],
                              manifest_bytes, M))
    refuse((3,), 'case id outside the manifest', 'case_id not in manifest',
           lambda: audit_real([edit(records[0], setv('case_id', 'dev:zzz'), seal=True)] + records[1:], manifest_bytes, M))
    refuse((3,), 'unknown arm', 'unknown arm', valid(edit(tool_rec, setv('arm', 'other'))))
    # Check 4: record id, raw bytes, hash chain.
    refuse((4,), 'record_id does not recompute', 'record_id mismatch', valid(edit(tool_rec, setv('record_id', '0' * 64))))
    refuse((4,), 'raw response hash wrong', 'raw_response: raw hash mismatch',
           valid(edit(tool_rec, lambda fs: fs['raw_response']['value'].update(sha256='0' * 64))))
    refuse((4,), 'base64 not valid', 'tool_calls[0].response: base64 invalid',
           valid(edit(tool_rec, lambda fs: fs['tool_calls']['value'][0]['response'].update(data='AP9\n'))))
    refuse((4,), 'base64 not canonical', 'tool_calls[0].response: base64 not canonical',
           valid(edit(tool_rec, lambda fs: fs['tool_calls']['value'][0]['response'].update(data='AP9iaW5hcnkgcmVhZGVyIG91dHB1dB=='))))
    refuse((4, 10), 'tool call deleted', 'chain head mismatch',
           valid(edit(tool_rec, lambda fs: fs['tool_calls']['value'].pop(), setv('tool_call_count', 1))))
    refuse((4, 10), 'tool calls reordered', 'chain head mismatch',
           valid(edit(tool_rec, lambda fs: fs['tool_calls']['value'].reverse())))
    new_request = raw('edited reader request 1')
    refuse((4, 10), 'tool call request edited with its own hash', 'chain head mismatch',
           valid(edit(tool_rec, call(0, request=new_request))))
    refuse((4,), 'tool call error text edited', 'chain head mismatch', valid(edit(tool_rec, call(1, error='other'))))
    refuse((4,), 'second request deleted', 'chain head mismatch',
           valid(edit(tool_rec, lambda fs: fs['raw_requests']['value'].pop())))
    refuse((4,), 'chain head not a hash', 'chain_head: SHA256 required', valid(edit(tool_rec, setv('chain_head', 'abc'))))
    # Check 5: provenance and provider accounting.
    refuse((5,), 'manifest-provenance field claims provider', 'arm: provenance not allowed',
           valid(edit(tool_rec, setp('arm', 'provider'))))
    refuse((5,), 'scorer provenance in a run record', 'input_tokens: provenance not allowed',
           valid(edit(tool_rec, setp('input_tokens', 'scorer'))))
    refuse((5,), 'derived total_tokens changed', 'token total mismatch', valid(edit(tool_rec, setv('total_tokens', 401))))
    refuse((5,), 'no usage mapping supplied', 'provider usage mapping required', valid(tool_rec, mapping=None))
    refuse((5,), 'usage mapping with another total rule', 'usage mapping: unsupported',
           valid(tool_rec, mapping=dict(M, total_tokens='input_plus_output_plus_reasoning')))
    refuse((5,), 'usage mapping with extra key', 'usage mapping: fields', valid(tool_rec, mapping=dict(M, extra=1)))
    refuse((5, 10), 'provider_usage_mapping populated in the record', 'provider_usage_mapping: null with reason required',
           valid(edit(tool_rec, setv('provider_usage_mapping', dict(M)))))
    refuse((5,), 'effective prompt hash changed', 'effective prompt hash mismatch',
           valid(edit(tool_rec, setv('effective_prompt_sha256', RR.sha('other')))))
    # Check 6: accounting.
    refuse((6, 10), 'null without reason', 'provider_cost: null with reason required',
           valid(edit(tool_rec, lambda fs: fs['provider_cost'].update(reason=' '))))
    refuse((6, 10), 'non-null value for a field that stays null', 'restricted_storage: null with reason required',
           valid(edit(tool_rec, setv('restricted_storage', 'somewhere'))))
    refuse((6, 10), 'uppercase hash', 'manifest_sha256: SHA256 required',
           valid(edit(tool_rec, setv('manifest_sha256', tool_rec['fields']['manifest_sha256']['value'].upper()))))
    refuse((6, 10), 'short hash', 'common_prompt_sha256: SHA256 required',
           valid(edit(tool_rec, setv('common_prompt_sha256', '12ab'))))
    refuse((6,), 'second-resolution timestamp', 'started_at: millisecond UTC timestamp required',
           valid(edit(tool_rec, setv('started_at', '2026-01-01T00:00:00Z'))))
    refuse((6,), 'elapsed_ms outside the tolerance', 'elapsed outside tolerance',
           valid(edit(tool_rec, setv('elapsed_ms', 2100))))
    refuse((6,), 'negative counter', 'input_tokens: nonnegative integer required',
           valid(edit(tool_rec, setv('input_tokens', -1))))
    refuse((6,), 'boolean counter', 'retry_count: nonnegative integer required',
           valid(edit(tool_rec, setv('retry_count', True))))
    refuse((6,), 'tool time sum differs', 'tool time sum mismatch', valid(edit(tool_rec, setv('tool_time_ms', 701))))
    refuse((6, 10), 'overlapping tool calls', 'overlapping tool calls refused',
           valid(edit(tool_rec, call(1, started_at='2026-01-01T00:00:00.350Z', elapsed_ms=550), seal=True)))
    refuse((6,), 'tool call outside the record window', 'tool call outside record window',
           valid(edit(tool_rec, call(1, finished_at='2026-01-01T00:00:03.000Z', elapsed_ms=2500), seal=True)))
    refuse((6,), 'reader context above input', 'input token subsets exceed input',
           valid(edit(tool_rec, setv('reader_context_tokens', 301))))
    refuse((6, 10), 'no-tool record with reader context', 'no-tool arm has reader usage',
           valid(edit(plain_rec, setv('reader_context_tokens', 5))))
    refuse((6, 10), 'no-tool record with tool calls', 'no-tool arm has reader usage',
           valid(edit(plain_rec, setv('tool_calls', deepcopy(tool_rec['fields']['tool_calls']['value'])),
                      setv('tool_call_count', 2), setv('tool_time_ms', 700), seal=True)))
    # Check 7: budgets.
    refuse((7, 10), 'budget exceeded, not marked, outcome complete', 'budget exceeded but not marked exhausted',
           valid(edit(tool_rec, setv('input_tokens', 950), setv('total_tokens', 1050))))
    refuse((7, 10), 'budget marked exhausted, outcome complete', 'exhausted budget but outcome complete',
           valid(edit(tool_rec, setv('input_tokens', 950), setv('total_tokens', 1050),
                      setv('exhausted_budgets', ['total_tokens']))))
    refuse((7,), 'unknown exhausted budget', 'unknown exhausted budget',
           valid(edit(tool_rec, setv('exhausted_budgets', ['money']))))
    swapped = [over] + [r for r in records if r is not tool_rec]
    refuse((7,), 'over-budget record in a set (F3: audit refuses)', 'budget exceeded: total_tokens (%s)' %
           tool_rec['fields']['repetition_id']['value'], lambda: audit_real(swapped, manifest_bytes, M))
    # Check 8: raw/derived consistency.
    unparseable = 'unparseable response requires answer_status error and no claims'
    refuse((8,), 'prose response with claims kept', unparseable, valid(with_response(tool_rec, 'Prose, not JSON.')))
    refuse((8, 10), 'duplicate JSON key in the response with claims kept', unparseable,
           valid(with_response(tool_rec, '{"status": "complete", "status": "complete", "claims": [], "limitations": []}')))
    refuse((8,), 'response bytes not UTF-8 with claims kept', unparseable,
           valid(with_response(tool_rec, b'\xff\xfe', 'base64')))
    refuse((8,), 'claim answer edited', 'answer fields disagree with raw response',
           valid(edit(tool_rec, lambda fs: fs['answer_claims']['value'][0].update(answer='Edited answer.'))))
    refuse((8,), 'claim source pointer wrong', 'claim source pointer mismatch',
           valid(edit(tool_rec, lambda fs: fs['answer_claims']['value'][0].update(source_pointer='/claims/1'))))
    refuse((8,), 'citation outside input evidence', 'citation artifact not in input evidence',
           valid(edit(tool_rec, lambda fs: fs['answer_claims']['value'][0]['citations'][0].update(
               artifact_sha256=RR.sha('elsewhere')))))
    # Check 9: fidelity separation, no verdict or key fields.
    refuse((9,), 'reader_fidelity measured inside a run record', 'reader fidelity applicability mismatch',
           valid(edit(tool_rec, setv('reader_fidelity', 'measured'))))
    refuse((9,), 'no-tool record with tool fidelity', 'reader fidelity applicability mismatch',
           valid(edit(plain_rec, setv('reader_fidelity', 'not_measured'))))
    for extra in ('correctness', 'expected_claims'):
        refuse((9, 10), 'extra field ' + extra, 'record field list: fields',
               valid(edit(tool_rec, lambda fs, e=extra: fs.update({e: {'value': 'x', 'provenance': 'derived'}}))))
    refuse((9,), 'chain_head field removed', 'record field list: fields',
           valid(edit(tool_rec, lambda fs: fs.pop('chain_head'))))
    refuse((9, 10), 'raw_request (synthetic field) instead of raw_requests', 'record field list: fields',
           valid(edit(tool_rec, lambda fs: fs.pop('raw_requests'), lambda fs: fs.update(
               raw_request={'value': raw('x'), 'provenance': 'runner'}))))

    for number in range(1, 11):
        require(any(number in c['checks'] for c in accepted), 'check %d has no accepted case' % number)
        require(any(number in c['checks'] for c in refused), 'check %d has no refused mutation' % number)
    print(json.dumps({
        'status': 'pass', 'design_only': True, 'runs': 0, 'model_calls': 0, 'benchmark_ready': False,
        'tool_quality': None,
        'real_record_acceptance': 'BLOCKED on G1-G3 (owner material, restricted store, provider facts); '
                                  'this validator does not show a real runner produces such records',
        'check_11_scorer_coupling': 'covered by score_record.py --check (stage 4)',
        'plan_sha256': plan['plan_sha256'], 'accepted_cases': len(accepted), 'refused_mutations': len(refused),
        'checks_covered': {str(n): {'accepted': sum(n in c['checks'] for c in accepted),
                                    'refused': sum(n in c['checks'] for c in refused)} for n in range(1, 11)},
        'accepted': accepted, 'refused': refused}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    try:
        check()
    except (ValueError, TypeError, KeyError, AttributeError, OSError, AssertionError) as exc:
        print('real-record check failed: %s: %s' % (type(exc).__name__, exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
