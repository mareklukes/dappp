"""Interface for blocking distracting applications during Trestaci mode (output 3)."""

from __future__ import annotations

from abc import ABC, abstractmethod


class AppBlocker(ABC):
    """Keeps selected applications closed or hidden while active."""

    @abstractmethod
    def is_supported(self) -> bool:
        """Can blocking work on the current computer?"""

    @abstractmethod
    def block(self, app_ids: set[str]) -> None:
        """Start blocking these applications (bundle ids / exe names)."""

    @abstractmethod
    def unblock_all(self) -> None:
        """Stop blocking everything."""


class NullAppBlocker(AppBlocker):
    """Does nothing. Used until a platform implementation exists."""

    def is_supported(self) -> bool:
        return False

    def block(self, app_ids: set[str]) -> None:
        pass

    def unblock_all(self) -> None:
        pass
