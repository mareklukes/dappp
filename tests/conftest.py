"""Shared pytest fixtures."""

import pytest

from dappp.data.database import Database


@pytest.fixture
def db():
    """Fresh in-memory database with the full schema."""
    database = Database(":memory:")
    yield database
    database.close()
