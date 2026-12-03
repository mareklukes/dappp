"""Rules for camera checks in Trestaci mode (prepared for output 3)."""

from __future__ import annotations

import random
from enum import StrEnum


class Reaction(StrEnum):
    """Same values as violations.reaction in the database."""

    WARNING = "warning"  # 1st violation in a session
    FLASH = "flash"  # 2nd and later: red flashing + penalty points


def next_check_delay_seconds(
    min_minutes: int = 5, max_minutes: int = 20, rng: random.Random | None = None
) -> int:
    """Random delay until the next camera check, so the user cannot predict it."""
    rng = rng or random.Random()
    return rng.randint(min_minutes * 60, max_minutes * 60)


def reaction_for(violation_number: int) -> Reaction:
    """1st violation = warning, every next one = stronger reaction."""
    return Reaction.WARNING if violation_number <= 1 else Reaction.FLASH
