"""URL discovery: sitemap, nav parsing, recursive crawl."""

import asyncio
import gzip
import logging
import os
import random
import defusedxml.ElementTree as ET  # XXE-safe replacement — closes CONS-010 / issue #64
from xml.etree.ElementTree import ParseError as XMLParseError
from typing import TYPE_CHECKING, cast
from urllib.parse import urljoin, urlparse, urlunparse

if TYPE_CHECKING:
    from src.scraper.cache import PageCache

import httpx
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

from src.utils.security import validate_url_not_ssrf

logger = logging.getLogger(__name__)


def normalize_url(url: str) -> str:
    """
    Normalize URL for deduplication with safety checks.

    Normalization rules:
    - Remove fragment (#section)
    - Remove trailing slash (except for root path)
    - Lowercase scheme and domain
    - Preserve query params
    - Handle unicode and special characters
    - Enforce max URL length (2000 chars)

    Examples:
        https://example.com/path/ -> https://example.com/path
        https://example.com/path#section -> https://example.com/path
        https://EXAMPLE.com/Path -> https://example.com/Path (domain lowercase, path preserved)

    Raises:
        ValueError: If URL is invalid or exceeds max length
    """
    MAX_URL_LENGTH = 2000  # Reasonable limit to prevent DoS

    # Safety check: URL length
    if len(url) > MAX_URL_LENGTH:
        logger.warning(f"URL exceeds max length ({MAX_URL_LENGTH}): {url[:100]}...")
        url = url[:MAX_URL_LENGTH]

    try:
        parsed = urlparse(url)

        # Validate scheme
        if parsed.scheme not in ["http", "https", ""]:
            logger.debug(f"Skipping non-HTTP URL: {url}")
            return url  # Return as-is for caller to filter

        # Normalize path: remove trailing slash except for root
        path = parsed.path.rstrip("/") if parsed.path != "/" else "/"

        # Lowercase scheme and domain, preserve path case
        return urlunparse(
            (
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                path,
                parsed.params,
                parsed.query,
                "",  # Remove fragment
            )
        )
    except Exception as e:
        logger.warning(f"Failed to normalize URL: {url} - {e}")
        return url  # Return as-is, let caller handle


async def _extract_links(
    url: str,
    base_domain: str,
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    jitter: bool = True,
) -> list[str]:
    """Fetch a URL and return same-domain links found in it.

    Used by parallel recursive_crawl per-depth-level gather.
    Jitter 0.1–0.3s between requests mitigates rate limiting.
    """
    async with sem:
        if jitter:
            await asyncio.sleep(random.uniform(0.1, 0.3))
        try:
            response = await client.get(url)
            if response.status_code == 404:
                logger.debug(f"Skipping 404: {url}")
                return []
            if response.status_code != 200:
                logger.debug(f"Non-200 {response.status_code} for {url}")
                return []
            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type:
                return []

            soup = BeautifulSoup(response.text, "html.parser")
            links: list[str] = []
            for link in soup.find_all("a", href=True):
                href = cast(str, link["href"])
                if any(
                    skip in href.lower()
                    for skip in ["#", "javascript:", "mailto:", "tel:"]
                ):
                    continue
                absolute_url = urljoin(url, href)
                parsed = urlparse(absolute_url)
                if parsed.netloc == base_domain and parsed.scheme in ["http", "https"]:
                    clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
                    if parsed.query:
                        clean_url += f"?{parsed.query}"
                    links.append(clean_url)
            return links
        except httpx.TimeoutException:
            logger.debug(f"Timeout crawling {url}")
            return []
        except Exception as e:
            logger.debug(f"Failed to crawl {url}: {e}")
            return []


async def recursive_crawl(
    base_url: str, max_depth: int, concurrency: int | None = None
) -> list[str]:
    """
    Recursively crawl internal links up to max_depth using parallel BFS per depth level.

    Args:
        base_url: Starting URL
        max_depth: Maximum depth to crawl (1 = only direct links from base_url)
        concurrency: Max concurrent requests per level. Defaults to DISCOVERY_CONCURRENCY env var (10).
                     Set to 1 for sequential behaviour identical to the previous implementation.

    Returns:
        List of discovered URLs (deduplicated, normalized)

    Edge cases handled:
    - Deduplication via normalized URLs
    - Same-domain filtering
    - Fragment removal
    - Trailing slash normalization
    - Jitter 0.1–0.3s between requests (rate limiting mitigation)
    - Total URL cap (1000 URLs max to prevent explosion)
    - Timeout handling (10s per request)
    - Heartbeat logging every 10 URLs
    - Per-URL error handling (failures don't stop crawl)
    """
    if concurrency is None:
        concurrency = int(os.environ.get("DISCOVERY_CONCURRENCY", "10"))

    if max_depth < 1:
        return [base_url]

    visited: set[str] = set()
    discovered_urls: list[str] = []
    base_domain = urlparse(base_url).netloc

    MAX_URLS = 1000  # Safety cap
    HEARTBEAT_INTERVAL = 10  # Log every N URLs

    sem = asyncio.Semaphore(concurrency)

    async with httpx.AsyncClient(
        timeout=10.0,
        follow_redirects=True,
        headers={"User-Agent": "DocRawl/1.0 (Documentation Crawler)"},
    ) as client:
        # BFS level by level
        current_level: list[str] = [base_url]

        for depth in range(max_depth + 1):
            if not current_level or len(discovered_urls) >= MAX_URLS:
                break

            # Deduplicate and cap at current level
            to_fetch: list[str] = []
            for url in current_level:
                normalized = normalize_url(url)
                if normalized not in visited and len(discovered_urls) < MAX_URLS:
                    visited.add(normalized)
                    discovered_urls.append(normalized)
                    to_fetch.append(url)

                    if len(discovered_urls) % HEARTBEAT_INTERVAL == 0:
                        logger.info(
                            f"Crawl progress: {len(discovered_urls)} URLs discovered"
                        )

            if depth >= max_depth:
                break

            logger.debug(
                f"Crawling depth {depth}/{max_depth}: {len(to_fetch)} URLs in parallel"
            )

            # Gather links from all URLs at this depth in parallel
            results = await asyncio.gather(
                *[
                    _extract_links(
                        url, base_domain, client, sem, jitter=(concurrency > 1)
                    )
                    for url in to_fetch
                ],
                return_exceptions=False,
            )

            # Flatten and deduplicate next level
            next_level_set: set[str] = set()
            for link_list in results:
                for link in link_list:
                    norm = normalize_url(link)
                    if norm not in visited and norm not in next_level_set:
                        next_level_set.add(norm)

            current_level = list(next_level_set)

    if len(discovered_urls) >= MAX_URLS:
        logger.warning(f"Hit URL cap ({MAX_URLS}). Crawl may be incomplete.")

    logger.info(f"Recursive crawl complete: {len(discovered_urls)} URLs found")
    return discovered_urls


async def try_nav_parse(base_url: str) -> list[str]:
    """
    Parse navigation/sidebar links from the page using Playwright.

    Useful for JS-rendered navigation that httpx can't see.

    Args:
        base_url: URL to parse navigation from

    Returns:
        List of URLs found in navigation elements

    Edge cases handled:
    - Multiple nav selectors (nav, aside, sidebar, etc.)
    - External link filtering
    - Deduplication
    - Timeout (10s page load, reduced from 15s)
    - Max 100 URLs cap
    """
    discovered_urls: set[str] = set()
    base_domain = urlparse(base_url).netloc
    MAX_NAV_URLS = 100

    # Common navigation selectors
    NAV_SELECTORS = [
        "nav a",
        "aside a",
        ".sidebar a",
        ".navigation a",
        '[role="navigation"] a',
        ".toc a",  # Table of contents
        ".menu a",
    ]

    msg = f"Trying nav parsing on {base_url}"
    logger.info(msg)

    try:
        validate_url_not_ssrf(base_url)  # SSRF check — closes CONS-002 / issue #51
    except ValueError as e:
        logger.warning(f"Nav parsing blocked: {e}")
        return []

    try:
        async with async_playwright() as p:
            async with await p.chromium.launch(headless=True) as browser:
                async with await browser.new_page() as page:
                    logger.debug("Loading page for nav parsing...")
                    await page.goto(
                        base_url, wait_until="domcontentloaded", timeout=10000
                    )

                    # Try each selector with limit
                    for selector in NAV_SELECTORS:
                        if len(discovered_urls) >= MAX_NAV_URLS:
                            logger.info(f"Hit nav URL cap ({MAX_NAV_URLS}), stopping")
                            break

                        try:
                            links = await page.query_selector_all(selector)
                            logger.debug(
                                f"Selector '{selector}' found {len(links)} links"
                            )

                            for link in links:
                                if len(discovered_urls) >= MAX_NAV_URLS:
                                    break

                                href = await link.get_attribute("href")
                                if not href:
                                    continue

                                # Skip anchors and non-http links
                                if href.startswith("#") or href.startswith(
                                    "javascript:"
                                ):
                                    continue

                                absolute_url = urljoin(base_url, href)
                                parsed = urlparse(absolute_url)

                                # Same domain only
                                if parsed.netloc == base_domain and parsed.scheme in [
                                    "http",
                                    "https",
                                ]:
                                    clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
                                    if parsed.query:
                                        clean_url += f"?{parsed.query}"
                                    discovered_urls.add(normalize_url(clean_url))

                        except Exception as e:
                            logger.debug(f"Selector '{selector}' failed: {e}")
                            continue

    except PlaywrightTimeout:
        msg = f"Nav parsing timeout after 10s on {base_url}"
        logger.warning(msg)
        return []
    except Exception as e:
        msg = f"Nav parsing failed for {base_url}: {e}"
        logger.error(msg)
        return []

    result = list(discovered_urls)[:MAX_NAV_URLS]
    msg = f"Nav parsing found {len(result)} URLs"
    logger.info(msg)
    return result


async def try_sitemap(
    base_url: str,
    filter_by_path: bool = True,
    sitemap_cache: "PageCache | None" = None,
) -> list[str]:
    """
    Try to parse sitemap.xml and robots.txt.

    Discovery order:
    1. /sitemap.xml
    2. /sitemap_index.xml
    3. Parse robots.txt for Sitemap: directive

    Args:
        base_url: Base URL of the site
        filter_by_path: If True, filter URLs to only include those under the base URL's path
        sitemap_cache: Optional PageCache for sitemap HTTP responses. When provided,
                       sitemap XML is cached on first fetch and reused on repeat crawls,
                       avoiding redundant HTTP requests. Gzipped sitemaps (.gz) are not cached.

    Returns:
        List of URLs found in sitemaps

    Edge cases handled:
    - Gzipped sitemaps (.xml.gz)
    - Sitemap index files (nested sitemaps)
    - Multiple sitemaps in robots.txt
    - Invalid XML handling
    - 404s and network errors
    """
    discovered_urls = set()
    base_domain = urlparse(base_url).netloc
    base_path = urlparse(base_url).path.rstrip("/") if urlparse(base_url).path else ""
    if base_path == "":
        base_path = "/"

    msg = f"Trying sitemap on {base_url}"
    logger.info(msg)

    async def parse_sitemap_xml(url: str, client: httpx.AsyncClient) -> set[str]:
        """Parse a sitemap XML file with robust error handling."""
        urls: set[str] = set()
        # Sitemap URLs are site-controlled, not ours: robots.txt can advertise
        # "Sitemap: http://169.254.169.254/latest/meta-data/" and sitemap indexes
        # can nest arbitrary children. Without this check the crawler fetches
        # them, which is a server-side request forgery (CWE-918).
        try:
            validate_url_not_ssrf(url)
        except ValueError as exc:
            logger.warning(f"Sitemap URL blocked by SSRF policy: {exc}")
            return urls
        is_gz = url.endswith(".gz")

        try:
            content: bytes | None = None

            # Check cache first (non-gzipped only — binary .gz can't round-trip through str)
            if sitemap_cache and not is_gz:
                cached = sitemap_cache.get(url)
                if cached is not None:
                    logger.debug(f"Sitemap cache HIT: {url}")
                    content = cached.encode("utf-8")

            if content is None:
                response = await client.get(url, timeout=10.0)

                # Skip 404s gracefully
                if response.status_code == 404:
                    logger.debug(f"Sitemap not found (404): {url}")
                    return urls
                elif response.status_code != 200:
                    logger.debug(
                        f"Non-200 status {response.status_code} for sitemap: {url}"
                    )
                    return urls

                content = response.content

                # Cache successful non-gzipped responses
                if sitemap_cache and not is_gz:
                    logger.debug(f"Sitemap cache MISS, storing: {url}")
                    sitemap_cache.put(url, response.text)

            # Handle gzipped sitemaps
            if url.endswith(".gz"):
                try:
                    content = gzip.decompress(content)
                except Exception as e:
                    logger.warning(
                        f"✗ Failed to decompress gzipped sitemap: {url} - {e}"
                    )
                    return urls

            # Parse XML with defensive error handling
            try:
                root = ET.fromstring(content)
            except XMLParseError as e:
                logger.warning(f"✗ Invalid XML in sitemap: {url} - {e}")
                return urls

            # Handle sitemap index (nested sitemaps)
            namespace = {"ns": "http://www.sitemaps.org/schemas/sitemap/0.9"}

            # Check if this is a sitemap index
            for sitemap_elem in root.findall(".//ns:sitemap/ns:loc", namespace):
                nested_url = sitemap_elem.text
                if nested_url:
                    # Recursively parse nested sitemaps (failures don't stop entire discovery)
                    try:
                        nested_urls = await parse_sitemap_xml(nested_url, client)
                        urls.update(nested_urls)
                    except Exception as e:
                        logger.debug(
                            f"Failed to parse nested sitemap {nested_url}: {e}"
                        )
                        continue

            # Extract URLs from regular sitemap
            for url_elem in root.findall(".//ns:url/ns:loc", namespace):
                url_text = url_elem.text
                if url_text:
                    parsed = urlparse(url_text)
                    # Filter same domain
                    if parsed.netloc == base_domain:
                        # Filter by base path if enabled
                        url_path = parsed.path.rstrip("/") if parsed.path else "/"
                        if filter_by_path and base_path != "/":
                            if not url_path.startswith(base_path):
                                logger.debug(
                                    f"Skipping URL not under base path {base_path}: {url_text}"
                                )
                                continue
                        urls.add(normalize_url(url_text))

        except httpx.TimeoutException:
            logger.debug(f"Timeout fetching sitemap: {url}")
        except Exception as e:
            logger.warning(f"✗ Failed to parse sitemap {url}: {e}")

        return urls

    async with httpx.AsyncClient(
        timeout=10.0,
        follow_redirects=True,
        headers={"User-Agent": "DocRawl/1.0 (Documentation Crawler)"},
    ) as client:
        # Try standard sitemap locations
        sitemap_urls = [
            urljoin(base_url, "/sitemap.xml"),
            urljoin(base_url, "/sitemap_index.xml"),
        ]

        # Try to get sitemap URLs from robots.txt
        try:
            robots_url = urljoin(base_url, "/robots.txt")
            response = await client.get(robots_url, timeout=5.0)
            if response.status_code == 200:
                for line in response.text.split("\n"):
                    if line.lower().startswith("sitemap:"):
                        sitemap_url = line.split(":", 1)[1].strip()
                        sitemap_urls.append(sitemap_url)
        except Exception:
            pass  # robots.txt is optional

        # Parse all discovered sitemaps
        for sitemap_url in sitemap_urls:
            logger.debug(f"Parsing sitemap: {sitemap_url}")
            urls = await parse_sitemap_xml(sitemap_url, client)
            if urls:
                logger.debug(f"Sitemap {sitemap_url} contributed {len(urls)} URLs")
                discovered_urls.update(urls)

    result = list(discovered_urls)
    if result:
        msg = f"Sitemap parsing found {len(result)} URLs"
        logger.info(msg)
    else:
        msg = "Sitemap parsing found no URLs"
        logger.info(msg)
    return result


async def discover_urls(
    base_url: str,
    max_depth: int = 5,
    filter_by_path: bool = True,
    sitemap_cache: "PageCache | None" = None,
) -> list[str]:
    """
    Discover URLs using cascade strategy — stops at first success:
    1. Try sitemap (fast, authoritative)
    2. Try nav parsing (only if sitemap failed)
    3. Try recursive crawl (only if both above failed)

    Args:
        base_url: Base URL to discover
        max_depth: Maximum depth for recursive crawl
        filter_by_path: If True, filter sitemap URLs to only include those under base URL's path
        sitemap_cache: Optional PageCache instance for sitemap HTTP responses (PR 2.4).

    Returns deduplicated, normalized URLs. Never returns empty list.
    """
    all_urls = set()

    # SSRF validation before any network activity — closes CONS-002 / issue #51
    validate_url_not_ssrf(base_url)

    msg = f"=== Starting URL discovery for {base_url} (max_depth={max_depth}) ==="
    logger.info(msg)

    # Strategy 1: Sitemap (fast, authoritative)
    msg = "Strategy 1/3: Trying sitemap discovery..."
    logger.info(msg)

    try:
        sitemap_urls = await try_sitemap(base_url, filter_by_path, sitemap_cache)
        if sitemap_urls:
            all_urls.update(sitemap_urls)
            msg = f"✓ Sitemap success: {len(sitemap_urls)} URLs found"
            logger.info(msg)
        else:
            msg = "✗ Sitemap: No URLs found"
            logger.info(msg)
    except Exception as e:
        msg = f"✗ Sitemap failed with exception: {e}"
        logger.error(msg)

    # Cascade: stop at first successful strategy
    if all_urls:
        msg = f"Strategy 2/3: Skipping nav parsing (sitemap found {len(all_urls)} URLs)"
        logger.info(msg)
        msg = "Strategy 3/3: Skipping recursive crawl (sitemap succeeded)"
        logger.info(msg)
    else:
        # Strategy 2: Nav parsing (only if sitemap failed)
        msg = "Strategy 2/3: Trying nav parsing..."
        logger.info(msg)

        try:
            nav_urls = await try_nav_parse(base_url)
            if nav_urls:
                all_urls.update(nav_urls)
                msg = f"✓ Nav parsing success: {len(nav_urls)} URLs found"
                logger.info(msg)
            else:
                msg = "✗ Nav parsing: No URLs found"
                logger.info(msg)
        except Exception as e:
            msg = f"✗ Nav parsing failed with exception: {e}"
            logger.error(msg)

        # Strategy 3: Recursive crawl (only if sitemap and nav both failed)
        if all_urls:
            msg = f"Strategy 3/3: Skipping recursive crawl (nav parsing found {len(all_urls)} URLs)"
            logger.info(msg)
        else:
            msg = "Strategy 3/3: Falling back to recursive crawl (comprehensive)"
            logger.info(msg)

            try:
                crawl_urls = await recursive_crawl(base_url, max_depth)
                if crawl_urls:
                    all_urls.update(crawl_urls)
                    msg = f"✓ Recursive crawl success: {len(crawl_urls)} URLs found"
                    logger.info(msg)
                else:
                    msg = "✗ Recursive crawl returned no URLs (unexpected)"
                    logger.warning(msg)
            except Exception as e:
                msg = f"✗ Recursive crawl failed with exception: {e}"
                logger.error(msg)

    # Deduplicate and sort
    final_urls = sorted(list(all_urls))

    # Absolute minimum fallback: return base URL if nothing else worked
    if not final_urls:
        msg = "⚠ All strategies failed! Returning base URL as minimum fallback"
        logger.warning(msg)
        final_urls = [normalize_url(base_url)]

    msg = f"=== Discovery complete: {len(final_urls)} total unique URLs ==="
    logger.info(msg)
    return final_urls
