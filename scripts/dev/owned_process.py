"""Bounded supervision for a process group created by the current fixture."""
import os, signal, subprocess, threading

# Process groups started by run() from worker threads and not yet reaped (ci_scan.py scans images concurrently). A
# signal reaches only the main thread, whose own child is stopped by run()'s own handling; cancel() ends these.
# A worker starts its child and records it under LOCK, so a signal never falls between the two and misses the child;
# after cancellation a worker starts nothing (foundation-checks run 49331861205). Only workers take LOCK, never the main
# thread the handler runs on, so the handler waits at most for one Popen.
LIVE = set()
LOCK = threading.Lock()
CANCELLED = threading.Event()

def install_cancellation():
    def cancel(signum, _frame):
        for item in [signal.SIGTERM, signal.SIGINT]: signal.signal(item, signal.SIG_IGN)
        with LOCK:
            CANCELLED.set()
            for pid in list(LIVE):
                try: os.killpg(pid, signal.SIGTERM)
                except ProcessLookupError: pass
        raise RuntimeError('Owned fixture cancelled by signal '+str(signum))
    for item in [signal.SIGTERM, signal.SIGINT]: signal.signal(item, cancel)

def run(argv, *, cwd, timeout, env=None, stdout=subprocess.PIPE, stderr=subprocess.PIPE, grace=30, input=None):
    def start():
        return subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE if input is not None else None, stdout=stdout, stderr=stderr, text=True, start_new_session=True)
    if threading.current_thread() is threading.main_thread():
        child = start()
    else:
        with LOCK:
            if CANCELLED.is_set(): raise RuntimeError('Owned fixture cancelled before start')
            child = start()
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
