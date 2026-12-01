"""Opt-in fixtures for the link-check tests, plus one autouse fixture: no test reads the real saved retailer link
lists (dataset/retail_catalog/), so an off-list product never reaches a real retailer page by accident."""
import pytest

import linkcheck_world
from momo_agent.retail import catalog, websearch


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
