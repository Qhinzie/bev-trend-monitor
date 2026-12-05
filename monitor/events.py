"""Durable, context-local audit logging; never retain a caller's connection."""

import contextlib
import contextvars
import sqlite3
from monitor import config as cfg
from monitor.console import diagnostic_print
from monitor.store import utcnow

_path = contextvars.ContextVar("event_path", default=None)
_pinned = contextvars.ContextVar("event_path_pinned", default=False)


def bind(store):
    if not _pinned.get():
        _path.set(str(store.path) if store is not None else None)


@contextlib.contextmanager
def destination(path):
    """Keep live events in the main store while collection uses a work copy."""
    p = _path.set(str(path))
    pin = _pinned.set(True)
    try:
        yield
    finally:
        _pinned.reset(pin)
        _path.reset(p)


def log(tag, source, level, message, detail=""):
    path = _path.get()
    if path is None:
        diagnostic_print(f"[events unbound] {level} {source}: {message} {detail}".strip())
        return
    with contextlib.closing(sqlite3.connect(path, timeout=30)) as db, db:
        db.execute(
            "INSERT INTO events (tag,source,level,message,detail,created_at) "
            "VALUES (?,?,?,?,?,?)",
            (tag, source, level, message, detail, utcnow()),
        )


def info(tag, source, message, detail=""):
    log(tag, source, "info", message, detail)


def warn(tag, source, message, detail=""):
    log(tag, source, "warn", message, detail)


def error(tag, source, message, detail=""):
    log(tag, source, "error", message, detail)
