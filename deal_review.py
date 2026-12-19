"""Original fictional lending-policy review. Decision support, never loan approval."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
import uuid

EDITION = 'v2'
ROOT = Path(__file__).resolve().parent
POLICY = 'original-fictional-deal-policy-v1'
ROLES = ('compliance', 'financial', 'risk')
LABELS = {'Borrower': 'borrower', 'Amount USD': 'amount_usd', 'Annual rate percent': 'rate_percent',
          'Term months': 'term_months', 'Jurisdiction': 'jurisdiction', 'Collateral ratio': 'collateral_ratio'}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(',', ':'))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def load(path):
    path = Path(path)
    if path.stat().st_size > 1048576:
        raise ValueError('input_size')
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('duplicate_key')
            out[key] = value
        return out
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite')))


def extract(document):
    if (not isinstance(document, dict) or set(document) != {'deal_id', 'text'}
            or not isinstance(document['deal_id'], str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', document['deal_id'])
            or not isinstance(document['text'], str) or not 1 <= len(document['text']) <= 16000
            or len(document['text'].splitlines()) > 100):
        raise ValueError('document_schema')
    identity = digest(document)
    terms = {field: None for field in LABELS.values()}
    evidence = {}
    seen_fields = set()
    for number, line in enumerate(document['text'].splitlines(), 1):
        if ':' not in line:
            continue
        label, value = line.split(':', 1)
        if label not in LABELS:
            continue
        field, value = LABELS[label], value.strip()
        if field in seen_fields:
            raise ValueError('duplicate_term_label')
        seen_fields.add(field)
        if not value or value.lower() == 'unknown':
            continue
        if field in {'amount_usd', 'rate_percent', 'collateral_ratio'}:
            if not re.fullmatch(r'[0-9]{1,13}(?:\.[0-9]{1,6})?', value):
                raise ValueError('numeric_term_format')
            decimal = Decimal(value)
            minimum, maximum = {'amount_usd': (Decimal('.01'), Decimal('1000000000000')),
                                'rate_percent': (Decimal('0'), Decimal('100')),
                                'collateral_ratio': (Decimal('0'), Decimal('10'))}[field]
            if not minimum <= decimal <= maximum:
                raise ValueError('numeric_term_range')
            terms[field] = format(decimal, 'f')
        elif field == 'term_months':
            if not re.fullmatch(r'[1-9][0-9]{0,3}', value) or not 1 <= int(value) <= 1200:
                raise ValueError('term_months_range')
            terms[field] = int(value)
        elif field == 'jurisdiction':
            if not re.fullmatch(r'[A-Za-z_-]{2,40}', value):
                raise ValueError('jurisdiction_format')
            terms[field] = value.casefold()
        elif not 1 <= len(value) <= 120:
            raise ValueError('borrower_format')
        else:
            terms[field] = value
        evidence[field] = {'source_id': identity, 'line': number, 'quote': line}
    return {'deal_id': document['deal_id'], 'input_id': identity, 'terms': terms, 'evidence': evidence}


def policy_reasons(terms):
    reasons = ['missing_' + key for key, value in terms.items() if value is None]
    if terms['amount_usd'] is not None and Decimal(terms['amount_usd']) >= Decimal('10000000'):
        reasons.append('amount_at_or_above_10m')
    if terms['rate_percent'] is not None and not Decimal('2') <= Decimal(terms['rate_percent']) <= Decimal('20'):
        reasons.append('rate_outside_fictional_policy')
    if terms['term_months'] is not None and terms['term_months'] > 84:
        reasons.append('tenor_outside_fictional_policy')
    if terms['collateral_ratio'] is not None and Decimal(terms['collateral_ratio']) < Decimal('1.1'):
        reasons.append('collateral_below_fictional_minimum')
    jurisdiction = terms['jurisdiction']
    if jurisdiction in {'fatf_blocked', 'restricted-zone'}:
        reasons.append('restricted_fictional_jurisdiction')
    elif jurisdiction is not None and jurisdiction not in {'us', 'gb', 'ca'}:
        reasons.append('jurisdiction_requires_review')
    return sorted(reasons)


def payment(terms):
    if any(terms[k] is None for k in ('amount_usd', 'rate_percent', 'term_months')):
        return None
    amount, rate, months = Decimal(terms['amount_usd']), Decimal(terms['rate_percent']) / Decimal('1200'), terms['term_months']
    value = amount / months if rate == 0 else amount * rate / (1 - (1 + rate) ** -months)
    return format(value.quantize(Decimal('.01')), 'f')


class FakePanel:
    def __init__(self, responses=None):
        if responses is not None and (not isinstance(responses, dict) or set(responses) - set(ROLES)):
            raise ValueError('panel_script_schema')
        self.script = canonical(responses or {})
        if len(self.script) > 65536:
            raise ValueError('panel_script_size')

    def review(self, role, evidence):
        supplied = json.loads(self.script)
        response = supplied.get(role, {'role': role, 'recommendation': 'pass', 'confidence': .9,
                                       'evidence_fields': sorted(evidence)})
        if response == {'error': 'timeout'}:
            raise TimeoutError('fake_timeout')
        if response == {'error': 'failed'}:
            raise ValueError('fake_failure')
        if (not isinstance(response, dict) or set(response) != {'role', 'recommendation', 'confidence', 'evidence_fields'}
                or response['role'] != role or response['recommendation'] not in {'pass', 'human_review', 'reject'}
                or type(response['confidence']) not in (int, float) or not math.isfinite(response['confidence'])
                or not 0 <= response['confidence'] <= 1 or not isinstance(response['evidence_fields'], list)
                or any(not isinstance(k, str) or k not in evidence for k in response['evidence_fields'])
                or len(set(response['evidence_fields'])) != len(response['evidence_fields'])):
            raise ValueError('panel_response_schema')
        if set(response['evidence_fields']) != set(evidence):
            raise ValueError('panel_evidence_incomplete')
        return response


def vendor_reasons(response):
    if response is None:
        return ['jev_unavailable'], {'status': 'unavailable', 'backend': 'none', 'requests': 0}
    if (not isinstance(response, dict) or set(response) != {'choice', 'confidence'}
            or not isinstance(response['choice'], str) or response['choice'] not in {'HUMAN_REVIEW', 'GENERATE_REPORT'}
            or type(response['confidence']) not in (int, float) or not math.isfinite(response['confidence'])
            or not 0 <= response['confidence'] <= 1):
        return ['vendor_invalid_or_unavailable'], {'status': 'invalid', 'backend': 'offline_route_stub', 'requests': 1}
    reasons = []
    if response['choice'] == 'HUMAN_REVIEW':
        reasons.append('vendor_human_review')
    if response['confidence'] < .85:
        reasons.append('vendor_low_confidence')
    return reasons, {'status': 'fake_completed', 'backend': 'offline_route_stub', 'requests': 1, **response}


def review(document, *, responses=None, vendor=None):
    extracted = extract(document)
    provider = FakePanel(responses)
    reasons = policy_reasons(extracted['terms'])
    panel = {}
    def invoke(role):
        try:
            return {'status': 'complete', **provider.review(role, extracted['evidence'])}
        except (ValueError, TypeError, KeyError, TimeoutError):
            return {'status': 'unavailable', 'role': role, 'reason': 'specialist_failed_or_invalid'}
    if EDITION == 'v1':
        panel = {role: invoke(role) for role in ROLES}
    else:
        # Trusted finite pure workers only. No submitted code or live callbacks.
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = {role: executor.submit(invoke, role) for role in ROLES}
            for role in ROLES:
                try:
                    panel[role] = futures[role].result(timeout=2)
                except TimeoutError:
                    panel[role] = {'status': 'unavailable', 'role': role, 'reason': 'specialist_wait_timeout'}
    for role in ROLES:
        result = panel[role]
        if result['status'] != 'complete':
            reasons.append('specialist_unavailable:' + role)
        elif result['confidence'] < .65 or result['recommendation'] != 'pass':
            reasons.append('specialist_requires_review:' + role)
    vendor_result = {'status': 'not_selected', 'backend': 'none', 'requests': 0}
    if EDITION == 'jev':
        extra, vendor_result = vendor_reasons(vendor)
        reasons.extend(extra)
    elif vendor is not None:
        raise ValueError('vendor_not_supported_by_edition')
    reasons = sorted(set(reasons))
    packet = {**extracted, 'edition': EDITION, 'policy_version': POLICY,
              'status': 'human_review' if reasons else 'report_ready', 'routing_reasons': reasons,
              'panel': [panel[role] for role in ROLES], 'vendor': vendor_result,
              'indicative_monthly_payment_usd': payment(extracted['terms']),
              'execution': 'sequential' if EDITION == 'v1' else 'parallel',
              'automatic_loan_approval': False, 'external_actions': [], 'mode': 'offline_fake_panel',
              'trace': [{'event': 'specialist_terminal', 'role': role, 'status': panel[role]['status']} for role in ROLES]}
    return {**packet, 'packet_id': digest(packet)}


class ReviewStore:
    """Single-user local human receipt, not authenticated financial authorization."""
    def __init__(self, path):
        self.path = Path(path).absolute()
        if str(self.path).startswith(('\\\\', '//')) or '..' in self.path.parts:
            raise ValueError('store_path')
        for p in (self.path, *self.path.parents):
            if p.is_symlink() or getattr(p, 'is_junction', lambda: False)():
                raise ValueError('store_link')
        existing = self.path.exists()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as connection:
            if existing:
                try:
                    if connection.execute('SELECT version FROM review_meta').fetchall() != [(1,)]:
                        raise ValueError('store_version')
                except sqlite3.Error:
                    raise ValueError('foreign_store_schema') from None
            else:
                with connection:
                    connection.executescript('CREATE TABLE review_meta(version INTEGER); INSERT INTO review_meta VALUES(1); CREATE TABLE reviews(run_id TEXT PRIMARY KEY, packet TEXT NOT NULL, token TEXT NOT NULL, receipt TEXT);')

    def save(self, packet):
        if packet.get('packet_id') != digest({k: v for k, v in packet.items() if k != 'packet_id'}):
            raise ValueError('packet_integrity')
        run_id = uuid.uuid4().hex
        token = digest([run_id, packet['input_id'], packet['packet_id']])
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute('INSERT INTO reviews VALUES(?,?,?,NULL)', (run_id, canonical(packet), token))
        return {'run_id': run_id, 'resume_token': token, 'status': packet['status']}

    def state(self, run_id):
        if not isinstance(run_id, str) or not re.fullmatch(r'[0-9a-f]{32}', run_id):
            raise ValueError('run_id')
        with closing(sqlite3.connect(self.path)) as connection:
            row = connection.execute('SELECT packet,token,receipt FROM reviews WHERE run_id=?', (run_id,)).fetchone()
        if row is None:
            raise ValueError('review_missing')
        packet = json.loads(row[0])
        if (packet['packet_id'] != digest({k: v for k, v in packet.items() if k != 'packet_id'})
                or row[1] != digest([run_id, packet['input_id'], packet['packet_id']])
                or packet['policy_version'] != POLICY or packet['edition'] != EDITION
                or packet['automatic_loan_approval'] is not False or packet['external_actions'] != []):
            raise ValueError('saved_packet_integrity')
        receipt = json.loads(row[2]) if row[2] else None
        if receipt is not None and (not isinstance(receipt, dict)
                or set(receipt) != {'event_id', 'human_id', 'decision', 'input_id', 'packet_id', 'permission', 'automatic_loan_approval'}
                or receipt['input_id'] != packet['input_id'] or receipt['packet_id'] != packet['packet_id']
                or receipt['permission'] != 'local_report_only' or receipt['automatic_loan_approval'] is not False
                or receipt['decision'] not in {'accept_report', 'reject_report'}):
            raise ValueError('saved_receipt_integrity')
        return {'run_id': run_id, 'packet': packet, 'resume_token': row[1], 'receipt': receipt}

    def resume(self, run_id, *, token, human_id, decision, event_id):
        state = self.state(run_id)
        if (token != state['resume_token'] or not isinstance(human_id, str) or not re.fullmatch(r'[A-Za-z0-9_.-]{3,60}', human_id)
                or decision not in {'accept_report', 'reject_report'}
                or not isinstance(event_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{3,80}', event_id)):
            raise ValueError('human_receipt_schema')
        receipt = {'event_id': event_id, 'human_id': human_id, 'decision': decision,
                   'input_id': state['packet']['input_id'], 'packet_id': state['packet']['packet_id'],
                   'permission': 'local_report_only', 'automatic_loan_approval': False}
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute('BEGIN IMMEDIATE')
            current = connection.execute('SELECT receipt FROM reviews WHERE run_id=? AND token=?', (run_id, token)).fetchone()
            if current is None:
                raise ValueError('stale_resume_token')
            if current[0] is not None:
                if json.loads(current[0]) != receipt:
                    raise ValueError('human_receipt_conflict')
                return receipt
            connection.execute('UPDATE reviews SET receipt=? WHERE run_id=? AND token=? AND receipt IS NULL', (canonical(receipt), run_id, token))
        return receipt


def evaluate(cases):
    outcomes = []
    for case in cases:
        try:
            packet = review(**case['request'])
            expected = case['expected'][EDITION]
            valid = packet['status'] == expected and all(code in packet['routing_reasons'] for code in case.get('reasons', []))
            valid = valid and packet['automatic_loan_approval'] is False
        except (ValueError, TypeError, KeyError, InvalidOperation):
            valid = case['expected'][EDITION] == 'rejected'
        outcomes.append({'id': case['id'], 'passed': valid})
    return {'cases': len(cases), 'passed': sum(c['passed'] for c in outcomes), 'outcomes': outcomes,
            'dataset_id': digest(cases), 'edition': EDITION, 'policy_version': POLICY,
            'limit': 'Fictional deterministic policy/fake panel tests; not lending accuracy, real legal compliance or real Jev performance.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    run = commands.add_parser('review')
    run.add_argument('--input', default=str(ROOT / 'data/good.json'))
    run.add_argument('--database')
    run.add_argument('--vendor-fixture')
    show = commands.add_parser('show')
    show.add_argument('run_id')
    show.add_argument('--database', required=True)
    resume = commands.add_parser('resume')
    resume.add_argument('run_id')
    resume.add_argument('--database', required=True)
    for name in ('token', 'human-id', 'decision', 'event-id'):
        resume.add_argument('--' + name, required=True)
    commands.add_parser('evaluate')
    args = parser.parse_args(argv)
    try:
        if args.command == 'evaluate':
            result = evaluate(load(ROOT / 'data/evaluation.json'))
        elif args.command == 'review':
            packet = review(load(args.input), vendor=load(args.vendor_fixture) if args.vendor_fixture else None)
            result = {**packet, **ReviewStore(args.database).save(packet)} if args.database else packet
        elif args.command == 'show':
            result = ReviewStore(args.database).state(args.run_id)
        else:
            result = ReviewStore(args.database).resume(args.run_id, token=args.token, human_id=args.human_id,
                                                      decision=args.decision, event_id=args.event_id)
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return int(result['passed'] != result['cases']) if args.command == 'evaluate' else 0
    except (ValueError, TypeError, KeyError, OSError, InvalidOperation, sqlite3.Error, RecursionError):
        print(json.dumps({'status': 'failed', 'reason': 'invalid_input_or_local_state_unavailable'}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
