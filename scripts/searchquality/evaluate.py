#!/usr/bin/env python3
"""Offline search-quality measurement. A fixture pass never admits a source/corpus."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import re
import unicodedata

TARGETS = dict(exact_accuracy=1.0, mrr_at_5=.85, recall_at_5=.95, typo_recall_at_5=.80, negative_accuracy=1.0)
FEATURE = re.compile(r'osm:(node|way|relation):[1-9][0-9]{0,18}\Z')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def normalized(s):
    return ' '.join(unicodedata.normalize('NFC', s).casefold().split())


def distance(a, b):
    # Independent full dynamic-programming oracle; application uses bounded ASCII edits.
    a, b = normalized(a), normalized(b)
    previous = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            row.append(min(row[-1]+1, previous[j]+1, previous[j-1]+(x != y)))
        previous = row
    return previous[-1]


def validate(corpus):
    if corpus.get('schema_version') != 1 or corpus.get('languages') != ['en']:
        raise ValueError('version 1 is scoped to English; other languages are parked')
    if corpus.get('targets') != TARGETS or not re.fullmatch('[0-9a-f]{64}', corpus.get('source_sha256', '')):
        raise ValueError('frozen targets/source identity required')
    strata = corpus.get('required_strata')
    if not isinstance(strata, list) or not strata or len(strata) > 64 or len({(s['geography'], s['language']) for s in strata}) != len(strata):
        raise ValueError('unique declared strata required')
    if any(s['language'] != 'en' or not s['geography'] for s in strata):
        raise ValueError('unsupported stratum')
    cases = corpus.get('cases')
    if not isinstance(cases, list) or not cases or len(cases) > 10000:
        raise ValueError('corpus must have 1..10000 cases')
    ids, queries = set(), set()
    for c in cases:
        if c['id'] in ids or not re.fullmatch('[a-z0-9-]{1,80}', c['id']):
            raise ValueError('duplicate/invalid case identity')
        ids.add(c['id'])
        q = c['query']
        if not isinstance(q, str) or not q.strip() or len(q.encode()) > 128 or any(ord(x) < 32 for x in q):
            raise ValueError('invalid bounded query')
        key = (c['language'], c['geography'], normalized(q))
        if key in queries:
            raise ValueError('duplicate query across splits cannot pad corpus size')
        queries.add(key)
        if (c['geography'], c['language']) not in {(s['geography'], s['language']) for s in strata} or c['split'] not in ['development', 'acceptance']:
            raise ValueError('undeclared stratum/split')
        kind = c['kind']
        if kind not in ['name', 'address', 'typo', 'pin', 'coordinate', 'negative']:
            raise ValueError('unknown query kind')
        if kind in ['name', 'address', 'typo']:
            relevant = c['expected']['relevant_ids']
            if not relevant or len(relevant) > 50 or len(set(relevant)) != len(relevant) or not all(FEATURE.fullmatch(x) for x in relevant):
                raise ValueError('independent relevant typed IDs required')
        if kind == 'typo' and distance(q.removeprefix('place:'), c['canonical_query']) != 1:
            raise ValueError('typo case must be exactly one independently checked edit')
        review = c.get('review', {})
        if review.get('status') not in ['self_authored_fixture', 'independently_judged']:
            raise ValueError('explicit review status required')
        if review['status'] == 'independently_judged' and (not review.get('reviewer') or review['reviewer'] == review.get('author') or not re.fullmatch('[0-9a-f]{64}', review.get('judgment_sha256', ''))):
            raise ValueError('independent reviewer and judgment artifact identity required')


def score(c, row):
    if row.get('id') != c['id'] or not isinstance(row.get('status'), int) or not isinstance(row.get('body'), dict):
        raise ValueError('invalid observation envelope')
    body, expected = row['body'], c['expected']
    status = row['status']
    # Operational failures stay visible; they never become successful empty matches.
    if status >= 500 or status == 429:
        return dict(id=c['id'], operational_failure=True, exact=None, reciprocal_rank=0.0, recall=0.0, negative=False)
    exact, negative, rr, recall = None, None, None, None
    if c['kind'] in ['pin', 'coordinate']:
        exact = status == 200 and body.get('kind') == c['kind']
        if c['kind'] == 'pin':
            exact = exact and body.get('postal', {}).get('postal_code') == expected['postal_code'] and body.get('postal', {}).get('state') == expected['state']
        else:
            exact = exact and body.get('location') == expected['location']
    elif c['kind'] == 'negative':
        negative = status == expected['status']
        if 'error' in expected:
            negative = negative and body.get('error', {}).get('code') == expected['error']
        elif 'forbidden_ids' in expected:
            negative = negative and isinstance(body.get('features'), list) and not any(f['id'] in expected['forbidden_ids'] for f in body['features'])
        else:
            negative = negative and body.get('features') == []
    else:
        features = body.get('features', [])
        if not isinstance(features, list) or len(features) > 50 or any(not isinstance(f, dict) or not FEATURE.fullmatch(f.get('id', '')) for f in features):
            raise ValueError('invalid bounded result identities')
        ids = [f['id'] for f in features]
        if len(set(ids)) != len(ids):
            raise ValueError('duplicate returned identities')
        relevant = set(expected['relevant_ids'])
        top = ids[:5] if status == 200 else []
        rr = next((1.0/i for i, x in enumerate(top, 1) if x in relevant), 0.0)
        recall = len(set(top) & relevant)/len(relevant)
    return dict(id=c['id'], operational_failure=False, exact=exact, reciprocal_rank=rr, recall=recall, negative=negative)


def metrics(cases, rows):
    values = {name: [] for name in TARGETS}
    for c in cases:
        r = rows[c['id']]
        if c['kind'] in ['pin', 'coordinate']:
            values['exact_accuracy'].append(float(bool(r['exact'])))
        elif c['kind'] == 'negative':
            values['negative_accuracy'].append(float(bool(r['negative'])))
        else:
            values['mrr_at_5'].append(r['reciprocal_rank'])
            values['recall_at_5'].append(r['recall'])
            if c['kind'] == 'typo':
                values['typo_recall_at_5'].append(r['recall'])
    result = {k: dict(n=len(v), value=math.fsum(v)/len(v) if v else None, target=TARGETS[k], status='blocked' if not v else 'passed' if math.fsum(v)/len(v) >= TARGETS[k] else 'failed') for k, v in values.items()}
    missing_kinds = sorted({'pin', 'coordinate', 'name', 'address', 'typo', 'negative'}-{c['kind'] for c in cases})
    failures = sum(rows[c['id']]['operational_failure'] for c in cases)
    status = 'failed' if failures or any(v['status'] == 'failed' for v in result.values()) else 'blocked' if missing_kinds or any(v['status'] == 'blocked' for v in result.values()) else 'passed'
    return dict(status=status, queries=len(cases), missing_kinds=missing_kinds, operational_failures=failures, metrics=result)


def evaluate(corpus_raw, observation_raw):
    corpus, observed = json.loads(corpus_raw), json.loads(observation_raw)
    validate(corpus)
    if observed.get('corpus_sha256') != digest(corpus_raw) or observed.get('source_sha256') != corpus['source_sha256'] or not re.fullmatch('sha256:[0-9a-f]{64}', observed.get('index_release', '')):
        raise ValueError('corpus/source/index observation context differs')
    cases = corpus['cases']
    result = dict(schema_version=1, execution_status='passed', corpus_sha256=digest(corpus_raw), source_sha256=corpus['source_sha256'], index_release=observed['index_release'], targets=TARGETS, variants={})
    for variant in ['native', 'english']:
        observations = observed['variants'][variant]
        if len(observations) != len(cases) or {r['id'] for r in observations} != {c['id'] for c in cases}:
            raise ValueError('missing, duplicated or foreign observations')
        by_id = {r['id']: r for r in observations}
        for row in observations:
            if 'release' in row['body']:
                release = row['body']['release']
                if release['source_sha256'] != observed['source_sha256'] or release['index_release'] != observed['index_release'] or release['production_admitted']:
                    raise ValueError('response source/index/admission drift')
        scores = {c['id']: score(c, by_id[c['id']]) for c in cases}
        splits = {}
        for split in ['development', 'acceptance']:
            subset = [c for c in cases if c['split'] == split]
            groups = {'aggregate': metrics(subset, scores)}
            for s in corpus['required_strata']:
                group = [c for c in subset if c['language'] == s['language'] and c['geography'] == s['geography']]
                groups[s['geography']+'/'+s['language']] = metrics(group, scores)
            for language in corpus['languages']:
                groups['language/'+language] = metrics([c for c in subset if c['language'] == language], scores)
            splits[split] = groups
        result['variants'][variant] = dict(splits=splits, cases=list(scores.values()))
    accepted = [c for c in cases if c['split'] == 'acceptance']
    reviewed = sum(c['review']['status'] == 'independently_judged' for c in accepted)
    blockers = []
    if corpus.get('data_status') != 'admitted': blockers.append('actual-source admission is missing; fixture geography is synthetic')
    if reviewed < 1000: blockers.append(f'only {reviewed} independently judged acceptance queries; at least 1000 required')
    if reviewed != len(accepted): blockers.append('acceptance judgments are not all independently reviewed')
    if any(v['status'] != 'passed' for v in result['variants']['english']['splits']['acceptance'].values()): blockers.append('one or more English acceptance strata fail or lack required coverage')
    # External source/reviewer admission always remains an owning human gate.
    result['quality_status'] = 'passed' if all(v['status'] == 'passed' for v in result['variants']['english']['splits']['acceptance'].values()) else 'failed'
    result['full_acceptance'] = dict(status='blocked' if blockers else 'review_required', blockers=blockers, independent_judgments_declared=reviewed, source_and_reviewer_admission_automatically_granted=False)
    result['parked_languages'] = 'All further non-English relevance work, by direct user instruction on 21 October 2026.'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--observations', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.corpus.stat().st_size > 8<<20 or args.observations.stat().st_size > 64<<20:
        raise ValueError('bounded corpus/observations exceeded')
    result = evaluate(args.corpus.read_bytes(), args.observations.read_bytes())
    with args.output.open('x') as f:
        f.write(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: result[k] for k in ['execution_status', 'quality_status', 'full_acceptance']}, indent=2))
    return result['quality_status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
