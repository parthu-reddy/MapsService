"""Read only committed, hash-bound historical regression inputs, never live evidence."""
import hashlib
import json
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parents[1] / 'fixtures/recorded-witnesses'
PROVENANCE = json.loads((DIRECTORY / 'provenance.json').read_text())

def read(name):
    expected = PROVENANCE['files'][name]  # Allowlisted names only.
    data = (DIRECTORY / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('recorded_regression_fixture_changed:' + name)
    return data

def document(name):
    return json.loads(read(name))
