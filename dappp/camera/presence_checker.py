"""Interface for checking that the user sits at the computer and looks at the screen.

Used ONLY in Trestaci mode, never in normal mode. Output 3 will implement
`OpenCvPresenceChecker` with OpenCV (camera frame) + MediaPipe (face / gaze).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum


class PresenceResult(StrEnum):
    """Same values as camera_checks.result in the database."""

    PRESENT = "present"  # user is there and looks at the screen
    ABSENT = "absent"  # nobody in front of the camera
    NOT_LOOKING = "not_looking"  # user is there but looks away
    ERROR = "error"  # camera not available etc.


@dataclass(frozen=True)
class PresenceCheck:
    result: PresenceResult
    confidence: float | None = None
    jpeg_frame: bytes | None = None  # saved only if the user enabled snapshots

    @property
    def is_violation(self) -> bool:
        return self.result in (PresenceResult.ABSENT, PresenceResult.NOT_LOOKING)


class PresenceChecker(ABC):
    @abstractmethod
    def is_available(self) -> bool:
        """Is there a camera we can use?"""

    @abstractmethod
    def check(self) -> PresenceCheck:
        """Take one frame and evaluate it."""


class NullPresenceChecker(PresenceChecker):
    """Placeholder until output 3: no camera is used."""

    def is_available(self) -> bool:
        return False

    def check(self) -> PresenceCheck:
        return PresenceCheck(PresenceResult.ERROR)
