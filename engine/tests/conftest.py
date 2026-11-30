"""Opt-in fixtures for the link-check tests (nothing here is autouse, so test_core.py runs as before)."""
import pytest

import linkcheck_world


@pytest.fixture
def sim_world(monkeypatch):
    """The simulated link-check world for one test (undone afterwards). See tests/linkcheck_world.py."""
    linkcheck_world.install(monkeypatch.setattr)


@pytest.fixture
def sim_vocab(monkeypatch):
    """Only the fixture market's link shapes, for pure parsing tests."""
    linkcheck_world.install_vocab(monkeypatch.setattr)
