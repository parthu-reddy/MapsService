#!/usr/bin/env python3
"""Refuse stale affected client/server/data context; never grant capacity approval."""
from pathlib import Path
import hashlib,json


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def evaluate(evidence,context):
    reasons=[]
    if not isinstance(evidence,dict) or not isinstance(context,dict):return dict(eligible=False,reasons=['missing_context'],capacity_rated=False)
    required={'server_sources','renderer','styles','data','browser','workload','measurements_sha256'}
    if set(context)!=required or any(not context[k] for k in required):reasons.append('incomplete_current_context')
    observed=evidence.get('context',{})
    for field in required:
        if observed.get(field)!=context.get(field):reasons.append('stale_'+field)
    if evidence.get('status')!='passed' or evidence.get('errors') or evidence.get('correctness') is not True:reasons.append('failed_or_missing_correctness')
    if not evidence.get('measurements'):reasons.append('missing_measurement')
    if digest(evidence.get('measurements'))!=context.get('measurements_sha256'):reasons.append('measurement_integrity')
    return dict(eligible=not reasons,reasons=sorted(set(reasons)),capacity_rated=False,scope='Affected client evidence identity only. Capacity approval still requires all original rated/soak/server/client/source/operator prerequisites.')
