"""Pick the right implementation for the current operating system."""

from __future__ import annotations

import sys

from dappp.platforms.activity_monitor import ActivityMonitor
from dappp.platforms.app_blocker import AppBlocker


def current_platform() -> str:
    """'macos', 'windows' or 'other' (same values as in the app_category_rules table)."""
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("win"):
        return "windows"
    return "other"


def create_activity_monitor() -> ActivityMonitor:
    platform = current_platform()
    if platform == "macos":
        from dappp.platforms.macos import MacActivityMonitor

        return MacActivityMonitor()
    if platform == "windows":
        from dappp.platforms.windows import WindowsActivityMonitor

        return WindowsActivityMonitor()
    from dappp.platforms.activity_monitor import NullActivityMonitor

    return NullActivityMonitor()


def create_app_blocker() -> AppBlocker:
    platform = current_platform()
    if platform == "macos":
        from dappp.platforms.macos import MacAppBlocker

        return MacAppBlocker()
    if platform == "windows":
        from dappp.platforms.windows import WindowsAppBlocker

        return WindowsAppBlocker()
    from dappp.platforms.app_blocker import NullAppBlocker

    return NullAppBlocker()
