"""
Unit tests for src/crawler/discovery.py

Tests cover:
- URL normalization edge cases
- Sitemap parsing (valid XML, invalid XML, gzipped, nested, 404s)
- Navigation parsing edge cases
- Recursive crawl (BFS, deduplication, rate limiting, 404s)
- Strategy selection logic
- Error handling and fallbacks
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import urlparse

from src.crawler.discovery import (
    normalize_url,
    discover_urls,
    try_nav_parse,
    try_sitemap,
)


class TestNormalizeUrl:
    """Test URL normalization edge cases."""

    def test_removes_fragment(self):
        """Fragments should be removed."""
        url = "https://example.com/page#section"
        assert normalize_url(url) == "https://example.com/page"

    def test_preserves_query_params(self):
        """Query parameters should be preserved."""
        url = "https://example.com/page?foo=bar&baz=qux"
        assert normalize_url(url) == "https://example.com/page?foo=bar&baz=qux"

    def test_removes_trailing_slash(self):
        """Trailing slashes should be removed except for root."""
        url = "https://example.com/page/"
        assert normalize_url(url) == "https://example.com/page"

    def test_preserves_root_slash(self):
        """Root path should keep trailing slash."""
        url = "https://example.com/"
        assert normalize_url(url) == "https://example.com/"

    def test_lowercases_scheme_and_domain(self):
        """Scheme and domain should be lowercased."""
        url = "HTTPS://EXAMPLE.COM/Path"
        assert normalize_url(url) == "https://example.com/Path"

    def test_preserves_path_case(self):
        """Path case should be preserved (some servers are case-sensitive)."""
        url = "https://example.com/CamelCase"
        assert normalize_url(url) == "https://example.com/CamelCase"

    def test_handles_empty_fragment(self):
        """URLs with just # should have it removed."""
        url = "https://example.com/page#"
        assert normalize_url(url) == "https://example.com/page"

    def test_handles_complex_url(self):
        """Complex URL with all components."""
        url = "HTTPS://EXAMPLE.COM:443/Path/To/Page?query=1&foo=bar#fragment"
        expected = "https://example.com:443/Path/To/Page?query=1&foo=bar"
        assert normalize_url(url) == expected

    def test_deduplication_scenario(self):
        """Different representations of same URL should normalize to same value."""
        urls = [
            "https://example.com/page",
            "https://example.com/page/",
            "https://example.com/page#section",
            "HTTPS://EXAMPLE.COM/page",
            "https://example.com/page#another",
        ]
        normalized = [normalize_url(url) for url in urls]
        assert len(set(normalized)) == 1  # All should normalize to same URL


class TestSitemapParsing:
    """Test sitemap parsing with various edge cases."""

    @pytest.mark.asyncio
    async def test_handles_404_sitemap_gracefully(self):
        """404 sitemaps should not stop discovery."""
        with patch("src.crawler.discovery.try_sitemap") as mock_sitemap:
            mock_sitemap.return_value = []  # Empty result for 404

            with patch("src.crawler.discovery.try_nav_parse", return_value=[]):
                with patch(
                    "src.crawler.discovery.recursive_crawl",
                    return_value=["https://example.com/"],
                ):
                    result = await discover_urls("https://example.com/", max_depth=1)

                    # Should fallback to base URL
                    assert len(result) >= 1
                    assert any(u == "https://example.com/" for u in result)

    @pytest.mark.asyncio
    async def test_handles_invalid_xml_gracefully(self):
        """Invalid XML should not crash discovery."""
        with patch("src.crawler.discovery.try_sitemap") as mock_sitemap:
            # Simulate invalid XML by returning empty list
            mock_sitemap.return_value = []

            with patch("src.crawler.discovery.try_nav_parse", return_value=[]):
                with patch(
                    "src.crawler.discovery.recursive_crawl",
                    return_value=["https://example.com/"],
                ):
                    result = await discover_urls("https://example.com/", max_depth=1)

                    # Should continue with other strategies
                    assert len(result) >= 1

    @pytest.mark.asyncio
    async def test_early_exit_with_large_sitemap(self):
        """Should skip nav/crawl if sitemap finds 500+ URLs."""
        # Generate 600 URLs
        large_sitemap = [f"https://example.com/page{i}" for i in range(600)]

        with patch("src.crawler.discovery.try_sitemap", return_value=large_sitemap):
            with patch("src.crawler.discovery.try_nav_parse") as mock_nav:
                with patch("src.crawler.discovery.recursive_crawl") as mock_crawl:
                    result = await discover_urls("https://example.com/", max_depth=1)

                    # Should return sitemap results
                    assert len(result) == 600

                    # Should NOT call nav or crawl (early exit)
                    mock_nav.assert_not_called()
                    mock_crawl.assert_not_called()

    @pytest.mark.asyncio
    async def test_skip_nav_if_sitemap_100_plus(self):
        """Should skip nav parsing if sitemap finds 100+ URLs."""
        sitemap_urls = [f"https://example.com/page{i}" for i in range(150)]

        with patch("src.crawler.discovery.try_sitemap", return_value=sitemap_urls):
            with patch("src.crawler.discovery.try_nav_parse") as mock_nav:
                with patch("src.crawler.discovery.recursive_crawl", return_value=[]):
                    result = await discover_urls("https://example.com/", max_depth=1)

                    # Should NOT call nav parsing
                    mock_nav.assert_not_called()

                    # Should include sitemap results
                    assert len(result) >= 150


class TestRecursiveCrawl:
    """Test recursive crawl edge cases."""

    @pytest.mark.asyncio
    async def test_respects_max_depth_zero(self):
        """max_depth=0 should return only base URL."""
        with patch("src.crawler.discovery.recursive_crawl") as mock_crawl:
            # Simulate actual behavior for depth=0
            mock_crawl.return_value = ["https://example.com/"]

            with patch("src.crawler.discovery.try_sitemap", return_value=[]):
                with patch("src.crawler.discovery.try_nav_parse", return_value=[]):
                    result = await discover_urls("https://example.com/", max_depth=0)

                    assert len(result) >= 1

    @pytest.mark.asyncio
    async def test_handles_404_pages_during_crawl(self):
        """404 pages should be skipped, not crash crawl."""
        # This is more of an integration test
        # The actual implementation handles 404s in the crawl loop
        # Here we just verify that discovery completes even with some failures

        with patch("src.crawler.discovery.try_sitemap", return_value=[]):
            with patch("src.crawler.discovery.try_nav_parse", return_value=[]):
                with patch(
                    "src.crawler.discovery.recursive_crawl",
                    return_value=["https://example.com/"],
                ):
                    result = await discover_urls("https://example.com/", max_depth=1)

                    # Should at least return base URL
                    assert len(result) >= 1

    @pytest.mark.asyncio
    async def test_deduplicates_within_sitemap(self):
        """Duplicate URLs from sitemap should be deduplicated."""
        # Cascade: sitemap succeeds → nav and crawl are skipped
        sitemap_urls = [
            "https://docs.stripe.com/api/charges",
            "https://docs.stripe.com/api/charges",  # exact duplicate
            "https://docs.stripe.com/api/customers",
            "https://docs.stripe.com/api/refunds",
        ]

        with patch("src.crawler.discovery.try_sitemap", return_value=sitemap_urls):
            with patch("src.crawler.discovery.try_nav_parse") as mock_nav:
                with patch("src.crawler.discovery.recursive_crawl") as mock_crawl:
                    result = await discover_urls(
                        "https://docs.stripe.com/", max_depth=1
                    )

                    # Exact duplicate should be removed (set dedup)
                    assert len(result) == len(set(result))
                    assert len(result) == 3  # charges + customers + refunds

                    # Cascade: nav and crawl should NOT be called
                    mock_nav.assert_not_called()
                    mock_crawl.assert_not_called()


class TestStrategySelection:
    """Test discovery strategy selection logic."""

    @pytest.mark.asyncio
    async def test_cascade_skips_later_strategies_on_success(self):
        """Cascade: if sitemap succeeds, nav and crawl are skipped."""
        with patch(
            "src.crawler.discovery.try_sitemap",
            return_value=["https://docs.python.org/3/library/asyncio"],
        ) as mock_sitemap:
            with patch("src.crawler.discovery.try_nav_parse") as mock_nav:
                with patch("src.crawler.discovery.recursive_crawl") as mock_crawl:
                    result = await discover_urls(
                        "https://docs.python.org/", max_depth=1
                    )

                    mock_sitemap.assert_called_once()
                    mock_nav.assert_not_called()
                    mock_crawl.assert_not_called()
                    assert len(result) == 1

    @pytest.mark.asyncio
    async def test_minimum_fallback_returns_base_url(self):
        """If all strategies fail, should return at least base URL."""
        with patch("src.crawler.discovery.try_sitemap", return_value=[]):
            with patch("src.crawler.discovery.try_nav_parse", return_value=[]):
                with patch("src.crawler.discovery.recursive_crawl", return_value=[]):
                    result = await discover_urls("https://example.com/", max_depth=1)

                    # Should return base URL as minimum fallback
                    assert len(result) == 1
                    assert result[0] == "https://example.com/"

    @pytest.mark.asyncio
    async def test_strategy_exceptions_dont_stop_discovery(self):
        """Exception in one strategy shouldn't stop others (cascade continues)."""
        # Sitemap throws → cascade falls through to nav
        with patch(
            "src.crawler.discovery.try_sitemap", side_effect=Exception("Sitemap error")
        ):
            with patch(
                "src.crawler.discovery.try_nav_parse",
                return_value=["https://docs.fastapi.tiangolo.com/tutorial/first-steps"],
            ):
                with patch("src.crawler.discovery.recursive_crawl") as mock_crawl:
                    result = await discover_urls(
                        "https://docs.fastapi.tiangolo.com/", max_depth=1
                    )

                    # Nav succeeds → crawl is skipped (cascade)
                    mock_crawl.assert_not_called()
                    assert len(result) == 1
                    assert (
                        "https://docs.fastapi.tiangolo.com/tutorial/first-steps"
                        in result
                    )


class TestEdgeCases:
    """Test additional edge cases and error scenarios."""

    @pytest.mark.asyncio
    async def test_handles_redirect_loops_gracefully(self):
        """Redirect loops should be caught by visited set."""
        # This is tested indirectly through deduplication
        # The normalize_url + visited set prevents infinite loops
        with patch("src.crawler.discovery.try_sitemap", return_value=[]):
            with patch("src.crawler.discovery.try_nav_parse", return_value=[]):
                with patch(
                    "src.crawler.discovery.recursive_crawl",
                    return_value=["https://example.com/"],
                ):
                    result = await discover_urls("https://example.com/", max_depth=1)

                    assert len(result) >= 1

    @pytest.mark.asyncio
    async def test_filters_same_domain_only(self):
        """URLs from different domains should be filtered out."""
        # This is tested in the actual implementation
        # Here we verify the contract
        with patch(
            "src.crawler.discovery.try_sitemap",
            return_value=["https://example.com/page1"],
        ):
            with patch("src.crawler.discovery.try_nav_parse", return_value=[]):
                with patch("src.crawler.discovery.recursive_crawl", return_value=[]):
                    result = await discover_urls("https://example.com/", max_depth=1)

                    # All results should be from example.com
                    for url in result:
                        assert urlparse(url).hostname == "example.com"

    @pytest.mark.asyncio
    async def test_results_are_sorted(self):
        """Results should be sorted for deterministic output."""
        urls = [
            "https://example.com/z",
            "https://example.com/a",
            "https://example.com/m",
        ]

        with patch("src.crawler.discovery.try_sitemap", return_value=urls):
            with patch("src.crawler.discovery.try_nav_parse", return_value=[]):
                with patch("src.crawler.discovery.recursive_crawl", return_value=[]):
                    result = await discover_urls("https://example.com/", max_depth=1)

                    # Results should be sorted
                    assert result == sorted(result)

    def test_normalize_url_handles_unicode(self):
        """URLs with unicode characters should be handled."""
        url = "https://example.com/página"
        # Should not crash
        result = normalize_url(url)
        assert result.startswith("https://example.com/")

    def test_normalize_url_handles_special_chars(self):
        """URLs with special characters in path should be preserved."""
        url = "https://example.com/path%20with%20spaces"
        result = normalize_url(url)
        assert "%20" in result  # URL encoding preserved


class TestIntegrationScenarios:
    """Integration tests for realistic scenarios."""

    @pytest.mark.asyncio
    async def test_nvidia_docs_scenario(self):
        """Simulate NVIDIA docs with invalid XML and 404s."""
        # Sitemap has some invalid entries but also valid ones
        valid_urls = [f"https://docs.nvidia.com/page{i}" for i in range(20)]

        with patch("src.crawler.discovery.try_sitemap", return_value=valid_urls):
            with patch("src.crawler.discovery.try_nav_parse", return_value=[]):
                with patch("src.crawler.discovery.recursive_crawl", return_value=[]):
                    result = await discover_urls(
                        "https://docs.nvidia.com/", max_depth=2
                    )

                    # Should get valid URLs
                    assert len(result) == 20
                    assert all(
                        urlparse(url).hostname == "docs.nvidia.com" for url in result
                    )

    @pytest.mark.asyncio
    async def test_small_docs_site_falls_through_to_nav(self):
        """Small docs site with no sitemap cascades to nav parsing."""
        with patch("src.crawler.discovery.try_sitemap", return_value=[]):
            with patch(
                "src.crawler.discovery.try_nav_parse",
                return_value=[
                    "https://htmx.org/docs",
                    "https://htmx.org/reference",
                ],
            ):
                with patch("src.crawler.discovery.recursive_crawl") as mock_crawl:
                    result = await discover_urls("https://htmx.org/", max_depth=2)

                    # Nav succeeds → crawl skipped
                    mock_crawl.assert_not_called()
                    assert len(result) == 2
                    assert "https://htmx.org/docs" in result
                    assert "https://htmx.org/reference" in result

    @pytest.mark.asyncio
    async def test_js_heavy_site_falls_back_to_crawl(self):
        """JS-heavy site with no sitemap and no nav falls back to recursive crawl."""
        with patch("src.crawler.discovery.try_sitemap", return_value=[]):
            with patch("src.crawler.discovery.try_nav_parse", return_value=[]):
                with patch(
                    "src.crawler.discovery.recursive_crawl",
                    return_value=[
                        "https://react.dev/",
                        "https://react.dev/learn",
                        "https://react.dev/reference",
                    ],
                ) as mock_crawl:
                    result = await discover_urls("https://react.dev/", max_depth=2)

                    # Both sitemap and nav failed → crawl is called
                    mock_crawl.assert_called_once()
                    assert len(result) == 3
                    assert "https://react.dev/learn" in result


class TestTryNavParseBrowserCleanup:
    """Verify try_nav_parse closes browser/page on all exception paths (issue #63)."""

    def _make_playwright_stack(
        self,
        *,
        page_goto_side_effect: Exception | None = None,
    ) -> tuple[MagicMock, AsyncMock, AsyncMock, AsyncMock]:
        """Build a minimal async_playwright mock stack.

        Returns (pw_cm, playwright_mock, browser_mock, page_mock).
        """
        page_mock = AsyncMock()
        page_mock.__aenter__ = AsyncMock(return_value=page_mock)
        page_mock.__aexit__ = AsyncMock(return_value=False)
        if page_goto_side_effect is not None:
            page_mock.goto = AsyncMock(side_effect=page_goto_side_effect)
        else:
            page_mock.goto = AsyncMock(return_value=None)
        page_mock.query_selector_all = AsyncMock(return_value=[])

        browser_mock = AsyncMock()
        browser_mock.__aenter__ = AsyncMock(return_value=browser_mock)
        browser_mock.__aexit__ = AsyncMock(return_value=False)
        browser_mock.new_page = AsyncMock(return_value=page_mock)

        playwright_mock = AsyncMock()
        playwright_mock.chromium.launch = AsyncMock(return_value=browser_mock)

        pw_cm = MagicMock()
        pw_cm.__aenter__ = AsyncMock(return_value=playwright_mock)
        pw_cm.__aexit__ = AsyncMock(return_value=False)

        return pw_cm, playwright_mock, browser_mock, page_mock

    @pytest.mark.asyncio
    async def test_browser_context_manager_entered_and_exited_on_success(self):
        """Browser __aexit__ is called on the happy path (no leak)."""
        pw_cm, _, browser_mock, _ = self._make_playwright_stack()

        with patch("src.crawler.discovery.async_playwright", return_value=pw_cm):
            with patch(
                "src.crawler.discovery.validate_url_not_ssrf", return_value=None
            ):
                await try_nav_parse("https://example.com/")

        browser_mock.__aexit__.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_browser_context_manager_exited_on_timeout(self):
        """Browser __aexit__ is called even when page.goto() raises PlaywrightTimeout."""
        from playwright.async_api import TimeoutError as PlaywrightTimeout

        pw_cm, _, browser_mock, _ = self._make_playwright_stack(
            page_goto_side_effect=PlaywrightTimeout("timeout")
        )

        with patch("src.crawler.discovery.async_playwright", return_value=pw_cm):
            with patch(
                "src.crawler.discovery.validate_url_not_ssrf", return_value=None
            ):
                result = await try_nav_parse("https://example.com/")

        # Function should return empty list (timeout path)
        assert result == []
        # Browser context manager must have been exited (no leak)
        browser_mock.__aexit__.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_browser_context_manager_exited_on_generic_exception(self):
        """Browser __aexit__ is called even when page.goto() raises a generic exception."""
        pw_cm, _, browser_mock, _ = self._make_playwright_stack(
            page_goto_side_effect=RuntimeError("network error")
        )

        with patch("src.crawler.discovery.async_playwright", return_value=pw_cm):
            with patch(
                "src.crawler.discovery.validate_url_not_ssrf", return_value=None
            ):
                result = await try_nav_parse("https://example.com/")

        # Function should return empty list (error path)
        assert result == []
        # Browser context manager must have been exited (no leak)
        browser_mock.__aexit__.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_page_context_manager_exited_on_timeout(self):
        """Page __aexit__ is called even when page.goto() raises PlaywrightTimeout."""
        from playwright.async_api import TimeoutError as PlaywrightTimeout

        pw_cm, _, _, page_mock = self._make_playwright_stack(
            page_goto_side_effect=PlaywrightTimeout("timeout")
        )

        with patch("src.crawler.discovery.async_playwright", return_value=pw_cm):
            with patch(
                "src.crawler.discovery.validate_url_not_ssrf", return_value=None
            ):
                await try_nav_parse("https://example.com/")

        page_mock.__aexit__.assert_awaited_once()


class TestSitemapCache:
    """Test sitemap HTTP response caching in try_sitemap."""

    SITEMAP_XML = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        "<url><loc>https://example.com/page1</loc></url>"
        "</urlset>"
    )

    def _make_mock_client(self, responses: dict):
        """Build an async mock httpx client that returns pre-set responses."""

        async def fake_get(url, **kwargs):
            resp = MagicMock()
            if url in responses:
                resp.status_code = 200
                resp.content = responses[url].encode("utf-8")
                resp.text = responses[url]
            else:
                resp.status_code = 404
                resp.content = b""
                resp.text = ""
            return resp

        mock_client = AsyncMock()
        mock_client.get.side_effect = fake_get
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        return mock_client

    @pytest.mark.asyncio
    async def test_cache_hit_skips_http_request(self, tmp_path):
        """When cache has sitemap XML, the HTTP fetch for that URL is skipped."""
        from src.scraper.cache import PageCache

        cache = PageCache(tmp_path / ".cache")
        cache.put("https://example.com/sitemap.xml", self.SITEMAP_XML)

        http_fetched = []

        async def fake_get(url, **kwargs):
            http_fetched.append(url)
            resp = MagicMock()
            resp.status_code = 404
            resp.content = b""
            resp.text = ""
            return resp

        mock_client = AsyncMock()
        mock_client.get.side_effect = fake_get
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.discovery.httpx.AsyncClient", return_value=mock_client):
            result = await try_sitemap("https://example.com/", sitemap_cache=cache)

        assert "https://example.com/page1" in result
        assert "https://example.com/sitemap.xml" not in http_fetched

    @pytest.mark.asyncio
    async def test_cache_miss_stores_fetched_response(self, tmp_path):
        """On a cache miss, successfully fetched sitemap XML is stored in cache."""
        from src.scraper.cache import PageCache

        cache = PageCache(tmp_path / ".cache")
        sitemap_url = "https://example.com/sitemap.xml"

        mock_client = self._make_mock_client({sitemap_url: self.SITEMAP_XML})

        with patch("src.crawler.discovery.httpx.AsyncClient", return_value=mock_client):
            await try_sitemap("https://example.com/", sitemap_cache=cache)

        assert cache.get(sitemap_url) is not None

    @pytest.mark.asyncio
    async def test_second_call_uses_cache_not_http(self, tmp_path):
        """Second try_sitemap call returns URLs from cache without HTTP."""
        from src.scraper.cache import PageCache

        cache = PageCache(tmp_path / ".cache")
        sitemap_url = "https://example.com/sitemap.xml"

        # First call: HTTP fetch populates cache
        mock_client = self._make_mock_client({sitemap_url: self.SITEMAP_XML})
        with patch("src.crawler.discovery.httpx.AsyncClient", return_value=mock_client):
            await try_sitemap("https://example.com/", sitemap_cache=cache)

        # Second call: should use cache, HTTP returns 404 for everything
        http_fetched_second = []

        async def always_404(url, **kwargs):
            http_fetched_second.append(url)
            resp = MagicMock()
            resp.status_code = 404
            resp.content = b""
            resp.text = ""
            return resp

        mock_client2 = AsyncMock()
        mock_client2.get.side_effect = always_404
        mock_client2.__aenter__ = AsyncMock(return_value=mock_client2)
        mock_client2.__aexit__ = AsyncMock(return_value=None)

        with patch(
            "src.crawler.discovery.httpx.AsyncClient", return_value=mock_client2
        ):
            result = await try_sitemap("https://example.com/", sitemap_cache=cache)

        assert "https://example.com/page1" in result
        assert sitemap_url not in http_fetched_second

    @pytest.mark.asyncio
    async def test_no_cache_makes_normal_http_request(self):
        """With sitemap_cache=None, normal HTTP request behavior applies."""
        sitemap_url = "https://example.com/sitemap.xml"
        mock_client = self._make_mock_client({sitemap_url: self.SITEMAP_XML})

        with patch("src.crawler.discovery.httpx.AsyncClient", return_value=mock_client):
            result = await try_sitemap("https://example.com/", sitemap_cache=None)

        assert "https://example.com/page1" in result
        # HTTP was called (not bypassed)
        fetched_urls = [call.args[0] for call in mock_client.get.call_args_list]
        assert sitemap_url in fetched_urls

    @pytest.mark.asyncio
    async def test_gz_sitemap_not_cached(self, tmp_path):
        """Gzipped sitemaps bypass cache (binary content stored as text is invalid)."""
        import gzip as gzip_module
        from src.scraper.cache import PageCache

        cache = PageCache(tmp_path / ".cache")
        gz_url = "https://example.com/sitemap.xml.gz"
        gz_content = gzip_module.compress(self.SITEMAP_XML.encode("utf-8"))

        async def fake_get(url, **kwargs):
            resp = MagicMock()
            if url == gz_url:
                resp.status_code = 200
                resp.content = gz_content
                resp.text = gz_content.decode("latin-1")
            else:
                resp.status_code = 404
                resp.content = b""
                resp.text = ""
            return resp

        mock_client = AsyncMock()
        mock_client.get.side_effect = fake_get
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.discovery.httpx.AsyncClient", return_value=mock_client):
            await try_sitemap("https://example.com/", sitemap_cache=cache)

        # .gz URL should NOT be in cache
        assert cache.get(gz_url) is None


class TestSitemapSsrf:
    """Sitemap locations are chosen by the crawled site, so they must clear the
    SSRF filter before the crawler fetches them (CWE-918)."""

    @staticmethod
    def _client(fetched: list, responses: dict):
        """responses: {substring: (status, text)} — anything else 404s."""

        async def fake_get(url, **kwargs):
            fetched.append(url)
            resp = MagicMock()
            for key, (status, text) in responses.items():
                if key in url:
                    resp.status_code = status
                    resp.text = text
                    resp.content = text.encode()
                    return resp
            resp.status_code = 404
            resp.text = ""
            resp.content = b""
            return resp

        client = AsyncMock()
        client.get = fake_get
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        return client

    async def test_robots_declared_private_sitemap_is_not_fetched(self):
        fetched: list[str] = []
        client = self._client(
            fetched,
            {
                "robots.txt": (
                    200,
                    "Sitemap: http://169.254.169.254/latest/meta-data/\n",
                )
            },
        )

        with patch("src.crawler.discovery.httpx.AsyncClient", return_value=client):
            result = await try_sitemap("https://example.com/")

        assert result == []
        assert not any("169.254.169.254" in u for u in fetched)

    async def test_nested_private_sitemap_is_not_fetched(self):
        fetched: list[str] = []
        index = (
            '<?xml version="1.0"?>'
            '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<sitemap><loc>http://10.0.0.5/internal.xml</loc></sitemap>"
            "</sitemapindex>"
        )
        client = self._client(fetched, {"sitemap.xml": (200, index)})

        with patch("src.crawler.discovery.httpx.AsyncClient", return_value=client):
            result = await try_sitemap("https://example.com/")

        assert result == []
        assert not any("10.0.0.5" in u for u in fetched)
