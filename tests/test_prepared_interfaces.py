"""Small tests for interfaces prepared for later outputs."""

import random

from dappp.camera.check_policy import Reaction, next_check_delay_seconds, reaction_for
from dappp.camera.presence_checker import NullPresenceChecker, PresenceResult
from dappp.platforms.factory import create_activity_monitor, create_app_blocker


def test_check_delay_is_in_range():
    rng = random.Random(42)
    for _ in range(100):
        assert 5 * 60 <= next_check_delay_seconds(5, 20, rng) <= 20 * 60


def test_reactions():
    assert reaction_for(1) == Reaction.WARNING
    assert reaction_for(2) == Reaction.FLASH
    assert reaction_for(5) == Reaction.FLASH


def test_null_implementations_are_safe():
    assert NullPresenceChecker().check().result == PresenceResult.ERROR
    monitor = create_activity_monitor()
    monitor.start(lambda app: None)
    assert monitor.current_app() is None
    monitor.stop()
    create_app_blocker().unblock_all()
