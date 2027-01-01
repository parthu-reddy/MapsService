#!/usr/bin/env python3
"""The alert for our own places on the map: exits 1 when they are hidden, or when an older copy is kept.

    python3 scripts/deploy/business_places_alert.py [--host maps.labouffe.in]

Maps keeps a copy of Food Delivery's published places (internal/businessplaces). Without news for a day it hides them; when a
whole list is suddenly less than half as long, it keeps the older copy. The edge logs both as an alarm, but nobody reads a log
every day, so the daily run of .github/workflows/certificate-alert.yml asks here. Maps is always
set up with a services door (config/deploy/oracle-staging.json), so an answer that knows no such path is a fault as well.
"""
import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATH = '/api/v1/marketplace/map-places?bbox=78.4,17.3,78.5,17.4&limit=1'


def read(host):
    request = urllib.request.Request(f'https://{host}{PATH}', headers={'User-Agent': 'maps-business-places-alert/1'})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, response.read(65536)
    except urllib.error.HTTPError as error:
        return error.code, error.read(65536)


def judge(status, body):
    if status == 404:
        return 'no_services_door', 'Maps does not know the path of our places'
    if status == 503:
        return 'hidden', 'our places are hidden, or Maps does not answer'
    try:
        answer = json.loads(body)
        state = answer['state'] if status == 200 and isinstance(answer['places'], list) else None
    except (ValueError, KeyError, TypeError):
        state = None
    return {'current': ('current', None), 'list_kept': ('list_kept', 'a whole list was suddenly short, an older copy is shown')}.get(
        state, ('unreadable', f'an answer nobody expects, status {status}'))


def main(argv=None, reader=read):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--host', default=json.loads((ROOT/'config/deploy/oracle-staging.json').read_text())['public_hostname'])
    args = parser.parse_args(argv)
    try:
        state, finding = judge(*reader(args.host))
    except OSError as error:
        state, finding = 'unreachable', type(error).__name__
    print(json.dumps(dict(operation='business_places_alert', host=args.host, state=state, finding=finding)))
    return 1 if finding else 0


if __name__ == '__main__':
    sys.exit(main())
