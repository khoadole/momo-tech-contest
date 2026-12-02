"""Opt-in fixtures for the link-check tests, plus one autouse fixture: no test reads the real saved retailer link
lists (dataset/retail_catalog/), so an off-list product never reaches a real retailer page by accident."""
from datetime import datetime

import pytest

import linkcheck_world
from momo_agent import finance
from momo_agent.retail import catalog, websearch


class _Dec1(datetime):
    """finance's clock on the day the chat tests were written (01/12/2026, 10:00): days to payday, and so every wallet
    verdict, no longer change with the day the suite runs (02/12: three chat tests failed overnight)."""
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 12, 1, 10, 0, tzinfo=tz)


@pytest.fixture(autouse=True)
def fixed_wallet_day(monkeypatch):
    monkeypatch.setattr(finance, "datetime", _Dec1)


@pytest.fixture(autouse=True)
def isolated_memory(monkeypatch, tmp_path_factory):
    """Each test gets its own session store: before 02/12 chat tests wrote fixed session ids ("cmp", "np") into the
    real engine/data/memory.db, so a rerun could load the previous run's product into a multi-turn test."""
    from momo_agent import api, memory
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path_factory.mktemp("memory") / "memory.db"))
    api.SESSIONS.clear()
    yield
    api.SESSIONS.clear()


@pytest.fixture(autouse=True)
def empty_retail_catalog(monkeypatch, tmp_path_factory):
    """Tests that need saved link lists write their own (tests/test_retail_catalog.py). The Claude web search is off
    and forgets its cache, so no test calls the API (tests/test_retail_websearch.py stubs it)."""
    monkeypatch.setattr(catalog, "CATALOG_DIR", tmp_path_factory.mktemp("retail_catalog"))
    # each test saves searches and page reads in its own database (retail/store.py), never in ~/.momo-engine
    monkeypatch.setenv("RETAIL_DB_PATH", str(tmp_path_factory.mktemp("retail_db") / "retail.db"))
    monkeypatch.delenv("ENABLE_WEB_SEARCH", raising=False)
    catalog._load.cache_clear()
    websearch.reset()
    yield
    catalog._load.cache_clear()
    websearch.reset()


@pytest.fixture
def sim_world(monkeypatch):
    """The simulated link-check world for one test (undone afterwards). See tests/linkcheck_world.py."""
    linkcheck_world.install(monkeypatch.setattr)


@pytest.fixture
def sim_vocab(monkeypatch):
    """Only the fixture market's link shapes, for pure parsing tests."""
    linkcheck_world.install_vocab(monkeypatch.setattr)
