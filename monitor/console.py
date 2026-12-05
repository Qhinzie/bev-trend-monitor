"""Best-effort diagnostic output, separate from durable capture status/events."""

import sys


def configure_output():
    """Use UTF-8 for CLI and redirected worker streams when supported."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='backslashreplace')
        except (AttributeError, OSError, ValueError):
            pass  # Tests/embedded callers may supply a non-reconfigurable stream.


def diagnostic_print(message):
    """A closed pipe, full log disk or legacy codec must not fail a capture."""
    try:
        print(message, flush=True)
    except UnicodeError:
        try:
            print(str(message).encode('ascii', 'backslashreplace').decode('ascii'),
                  flush=True)
        except (OSError, ValueError):
            pass
    except (OSError, ValueError):
        pass
