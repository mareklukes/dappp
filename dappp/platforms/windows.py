"""Windows implementations (placeholders for later outputs).

Activity tracking can use GetForegroundWindow + GetWindowThreadProcessId (ctypes)
and the process executable name as the app id.
"""

from dappp.platforms.activity_monitor import NullActivityMonitor
from dappp.platforms.app_blocker import NullAppBlocker


class WindowsActivityMonitor(NullActivityMonitor):
    """TODO: real tracking via the Win32 API."""


class WindowsAppBlocker(NullAppBlocker):
    """TODO: block apps by closing their processes."""
