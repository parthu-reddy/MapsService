"""Bounded supervision for a process group created by the current fixture."""
import os, signal, subprocess, threading

# Process groups started by run() from worker threads and not yet reaped (ci_scan.py scans images concurrently). A
# signal reaches only the main thread, whose own child is stopped by run()'s own handling; cancel() ends these.
LIVE = set()

def install_cancellation():
    def cancel(signum, _frame):
        for item in [signal.SIGTERM, signal.SIGINT]: signal.signal(item, signal.SIG_IGN)
        for pid in list(LIVE):
            try: os.killpg(pid, signal.SIGTERM)
            except ProcessLookupError: pass
        raise RuntimeError('Owned fixture cancelled by signal '+str(signum))
    for item in [signal.SIGTERM, signal.SIGINT]: signal.signal(item, cancel)

def run(argv, *, cwd, timeout, env=None, stdout=subprocess.PIPE, stderr=subprocess.PIPE, grace=30, input=None):
    child = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE if input is not None else None, stdout=stdout, stderr=stderr, text=True, start_new_session=True)
    worker = threading.current_thread() is not threading.main_thread()
    if worker:
        LIVE.add(child.pid)
    try:
        return _wait(child, argv, input, timeout, grace)
    finally:
        LIVE.discard(child.pid)

def _wait(child, argv, input, timeout, grace):
    try:
        out, err = child.communicate(input=input,timeout=timeout)
    except BaseException as failure:
        try: os.killpg(child.pid, signal.SIGTERM)
        except ProcessLookupError: pass
        try: out, err = child.communicate(timeout=grace)
        except subprocess.TimeoutExpired:
            try: os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError: pass
            out, err = child.communicate(timeout=5)
        # A parent can exit on TERM while a descendant ignores it.
        try: os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        if isinstance(failure, subprocess.TimeoutExpired):
            raise subprocess.TimeoutExpired(argv, timeout, output=out, stderr=err) from failure
        raise
    return subprocess.CompletedProcess(argv, child.returncode, out or '', err or '')
