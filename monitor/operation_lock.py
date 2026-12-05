"""Short reservation / human-mutation exclusion across API workers and CLIs."""

import contextlib
import errno
import sys
from monitor import config as cfg


def _lock(handle, *, release=False):
    if sys.platform == 'win32':
        import msvcrt

        # Always lock byte zero, even in a pre-existing/empty lock file.
        # Windows permits locking beyond EOF; no initialization write is needed.
        handle.seek(0)
        msvcrt.locking(handle.fileno(),
                      msvcrt.LK_UNLCK if release else msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle, fcntl.LOCK_UN if release else
                    fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextlib.contextmanager
def exclusive():
    cfg.DATA_DIR.mkdir(parents=True, exist_ok=True)
    with (cfg.DATA_DIR / "operations.lock").open("a+b") as handle:
        try:
            _lock(handle)
        except OSError as exc:
            if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                raise
            raise RuntimeError(
                "Another operation is saving changes. Please retry shortly."
            ) from exc
        try:
            yield
        finally:
            _lock(handle, release=True)
