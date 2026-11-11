"""Bounded supervision for a process group created by the current fixture."""
import os, signal, subprocess

def install_cancellation():
    def cancel(signum, _frame):
        for item in [signal.SIGTERM, signal.SIGINT]: signal.signal(item, signal.SIG_IGN)
        raise RuntimeError('Owned fixture cancelled by signal '+str(signum))
    for item in [signal.SIGTERM, signal.SIGINT]: signal.signal(item, cancel)

def run(argv, *, cwd, timeout, env=None, stdout=subprocess.PIPE, stderr=subprocess.PIPE, grace=30, input=None):
    child = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE if input is not None else None, stdout=stdout, stderr=stderr, text=True, start_new_session=True)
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
