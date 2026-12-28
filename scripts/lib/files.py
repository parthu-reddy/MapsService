"""Small helpers that the tools share. Standard library only, and no import of project code.

A script takes them after it has set ROOT:

  sys.path.insert(0, str(ROOT/'scripts/lib'))
  from files import sha256
"""
import datetime
import hashlib
import os
import socket


def sha256(path):
    """The SHA-256 of a file, read in pieces: a map archive is larger than the memory it may take."""
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def stamp():
    """The time in UTC as folders and receipts are named with it."""
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def now():
    """The time in UTC as receipts record it."""
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def free_port():
    """A local port that nothing listens on at this moment. Another program can still take it first."""
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        return listener.getsockname()[1]


def alive(pid):
    """Whether a process with this number exists, also one of another user."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def facts(text):
    """{key: value} of the lines `key=value`; other lines are left out."""
    return {key: value for key, sep, value in (line.partition('=') for line in text.splitlines()) if sep}
