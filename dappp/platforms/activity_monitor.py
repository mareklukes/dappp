"""Interface for tracking the active (frontmost) application.

Output 2 will add real implementations:
- macOS: NSWorkspace.sharedWorkspace().frontmostApplication() via pyobjc
- Windows: GetForegroundWindow + process name via the Win32 API
Only applications are tracked, never websites.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class ActiveApp:
    """The application the user is looking at."""

    app_id: str  # bundle id on macOS (com.apple.Safari), exe name on Windows
    name: str  # display name, e.g. "Safari"


class ActivityMonitor(ABC):
    """Reports which application is in the foreground."""

    @abstractmethod
    def is_supported(self) -> bool:
        """Can this monitor work on the current computer?"""

    @abstractmethod
    def current_app(self) -> ActiveApp | None:
        """The frontmost application right now."""

    @abstractmethod
    def start(self, on_change: Callable[[ActiveApp | None], None]) -> None:
        """Start watching and call `on_change` whenever the frontmost app changes."""

    @abstractmethod
    def stop(self) -> None:
        """Stop watching."""


class NullActivityMonitor(ActivityMonitor):
    """Does nothing. Used until a platform implementation exists."""

    def is_supported(self) -> bool:
        return False

    def current_app(self) -> ActiveApp | None:
        return None

    def start(self, on_change: Callable[[ActiveApp | None], None]) -> None:
        pass

    def stop(self) -> None:
        pass
