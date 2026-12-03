"""macOS implementations (placeholders, filled in outputs 2 and 3).

Output 2: MacActivityMonitor will use pyobjc:
    from AppKit import NSWorkspace
    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    app.bundleIdentifier(), app.localizedName()
Output 3: MacAppBlocker will hide/terminate blocked apps via NSRunningApplication.
"""

from dappp.platforms.activity_monitor import NullActivityMonitor
from dappp.platforms.app_blocker import NullAppBlocker


class MacActivityMonitor(NullActivityMonitor):
    """TODO (output 2): real tracking via NSWorkspace."""


class MacAppBlocker(NullAppBlocker):
    """TODO (output 3): block apps via NSRunningApplication."""
