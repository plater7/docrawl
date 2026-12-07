"""
Shared pytest fixtures and configuration for all tests.
"""

import fnmatch
from pathlib import Path

import pytest
import asyncio
from typing import Generator


# ── unit/integration markers ─────────────────────────────────────────────────
# Every test gets exactly one marker so `pytest -m unit` and
# `pytest -m integration` both select a non-empty set (release checklist #208 §1.3).
# Integration = tests that assemble the FastAPI app, drive a real browser, or run a
# whole job end to end. Everything else is a unit test. A marker declared on the
# test itself wins over this table.
INTEGRATION_PATTERNS = (
    "tests/api/*.py",  # TestClient over the real app + middleware
    "tests/test_main*.py",  # app assembly, middleware, security headers
    "tests/jobs/test_runner_e2e.py",  # run_job() end to end
    "tests/jobs/test_pipeline.py",  # producer/consumer pipeline
    "tests/scraper/test_page*.py",  # Playwright navigation
)


def _is_integration(path: Path) -> bool:
    """Return True if the test module at *path* exercises more than one unit."""
    rel = path.as_posix()
    # pytest hands us an absolute path (backslashes on Windows); keep only the
    # part that starts at "tests/" so the patterns below stay platform-neutral.
    if "tests/" in rel:
        rel = rel[rel.index("tests/") :]
    return any(fnmatch.fnmatch(rel, pattern) for pattern in INTEGRATION_PATTERNS)


def pytest_collection_modifyitems(config, items):
    """Apply the unit/integration marker that matches each test's module."""
    for item in items:
        existing = {mark.name for mark in item.iter_markers()}
        if "unit" in existing or "integration" in existing:
            continue
        marker = (
            pytest.mark.integration
            if _is_integration(Path(str(item.fspath)))
            else pytest.mark.unit
        )
        item.add_marker(marker)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_urls():
    """Sample URLs for testing."""
    return [
        "https://example.com/",
        "https://example.com/page1",
        "https://example.com/page2",
        "https://example.com/guide/install",
        "https://example.com/api/reference",
    ]


@pytest.fixture
def sample_sitemap_xml():
    """Valid sitemap XML for testing."""
    return """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://example.com/</loc>
    <lastmod>2024-01-01</lastmod>
  </url>
  <url>
    <loc>https://example.com/page1</loc>
    <lastmod>2024-01-02</lastmod>
  </url>
  <url>
    <loc>https://example.com/page2</loc>
    <lastmod>2024-01-03</lastmod>
  </url>
</urlset>"""


@pytest.fixture
def invalid_sitemap_xml():
    """Invalid sitemap XML for testing error handling."""
    return """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://example.com/</loc>
    <lastmod>2024-01-01</lastmod>
  <!-- Missing closing tags -->
"""


@pytest.fixture
def nested_sitemap_index_xml():
    """Sitemap index XML for testing nested sitemaps."""
    return """<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap>
    <loc>https://example.com/sitemap1.xml</loc>
    <lastmod>2024-01-01</lastmod>
  </sitemap>
  <sitemap>
    <loc>https://example.com/sitemap2.xml</loc>
    <lastmod>2024-01-02</lastmod>
  </sitemap>
</sitemapindex>"""
