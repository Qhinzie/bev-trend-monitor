"""Non-destructive process liveness checks for capture recovery and UI polling."""

import os
import sys


def _windows_alive(pid):
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.restype = wintypes.BOOL

    # SYNCHRONIZE only: never request termination or modification rights.
    handle = kernel.OpenProcess(0x00100000, False, pid)
    if not handle:
        # A nonexistent PID returns ERROR_INVALID_PARAMETER. Access denied or
        # other uncertainty must not trigger recovery/deletion of a live run.
        return ctypes.get_last_error() != 87
    try:
        # A process handle becomes signaled on exit. A zero timeout only polls.
        # WAIT_TIMEOUT or WAIT_FAILED is not affirmative evidence of death.
        return kernel.WaitForSingleObject(handle, 0) != 0
    finally:
        kernel.CloseHandle(handle)


def pid_alive(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError, OverflowError):
        return False
    if pid <= 0 or pid > 0xFFFFFFFF:
        return False
    if sys.platform == 'win32':
        return _windows_alive(pid)
    try:
        os.kill(pid, 0)  # POSIX existence probe only; never used on Windows.
        return True
    except (ProcessLookupError, OverflowError):
        return False
    except OSError:
        return True  # Permission/other uncertainty: do not recover a live run.
