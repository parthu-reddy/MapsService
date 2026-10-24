"""Bounded, credential-free fixture stage and provider-readiness diagnostics."""
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.request


def stage_event(folder, run_id, stage, event, **fields):
    # Callers supply code-owned stage names and numeric/result fields, never
    # command output, URLs, credentials, response bodies or exception strings.
    value = dict(time=dt.datetime.now(dt.timezone.utc).isoformat(),
                 run_id=run_id, stage=stage, event=event, **fields)
    line = json.dumps(value, sort_keys=True) + '\n'
    failed = []
    try:
        with (folder / 'progress.jsonl').open('a') as output:
            output.write(line)
    except OSError:
        failed.append('file')
        value['diagnostic_sink_failures'] = list(failed)
        line = json.dumps(value, sort_keys=True) + '\n'
    try:
        print(line.rstrip(), file=sys.stderr, flush=True)
    except OSError:
        failed.append('stderr')
    # A diagnostic write must not prevent command execution or owned cleanup.
    # The runner records these bounded sink names and fails its evidence gate.
    return failed


class ProviderStartupError(RuntimeError):
    def __init__(self, diagnostic):
        super().__init__('provider startup deadline')
        self.diagnostic = diagnostic


def wait_for_discovery(issuer, budget_seconds, emit):
    started = time.monotonic()
    diagnostic = dict(budget_seconds=budget_seconds, attempts=0,
                      last_error_kind='not_attempted', last_http_status=None)
    emit('started', **diagnostic)
    while time.monotonic() - started < budget_seconds:
        diagnostic['attempts'] += 1
        try:
            remaining = budget_seconds - (time.monotonic() - started)
            if remaining <= 0:
                break
            with urllib.request.urlopen(issuer + '/.well-known/openid-configuration',
                                        timeout=min(1, remaining)) as response:
                diagnostic['last_http_status'] = response.status
                if response.status == 200:
                    raw = response.read()
                    diagnostic.update(elapsed_seconds=time.monotonic() - started,
                                      last_error_kind='none')
                    emit('ready', **diagnostic)
                    return raw, diagnostic
                diagnostic['last_error_kind'] = 'http_status'
        except OSError as error:
            if isinstance(error, urllib.error.HTTPError):
                diagnostic['last_error_kind'] = 'http_status'
                diagnostic['last_http_status'] = error.code if 100 <= error.code <= 599 else None
                error.close()
            else:
                diagnostic['last_http_status'] = None
                diagnostic['last_error_kind'] = ('timeout' if isinstance(error, TimeoutError)
                                                 else 'url_error' if isinstance(error, urllib.error.URLError)
                                                 else 'connection_error' if isinstance(error, ConnectionError)
                                                 else 'os_error')
            time.sleep(min(.3, max(0, budget_seconds - (time.monotonic() - started))))
    diagnostic['elapsed_seconds'] = time.monotonic() - started
    emit('deadline_exceeded', **diagnostic)
    raise ProviderStartupError(diagnostic)
