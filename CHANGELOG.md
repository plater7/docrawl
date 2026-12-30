# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

## [v1.0.1] - 2026-12-07

### Added
- **ci: scope docker-publish permissions for reusable call** ([#294](https://github.com/plater7/docrawl/pull/294))
- **ci: keep the README badge colour when bumping the version** ([#295](https://github.com/plater7/docrawl/pull/295))
- **fix(security): reject private sitemap URLs before fetching them** ([#300](https://github.com/plater7/docrawl/pull/300))
- **test(security): assert on parsed URL components instead of substrings** ([#299](https://github.com/plater7/docrawl/pull/299))
- **fix(security): collapse line breaks in logs and stop using mktemp** ([#298](https://github.com/plater7/docrawl/pull/298))
- **test(markers): apply unit/integration markers during collection** ([#297](https://github.com/plater7/docrawl/pull/297))
- **ci(deps): hash-pin pip installs with generated lock files** ([#296](https://github.com/plater7/docrawl/pull/296))
- **docs: add the missing CHANGELOG bullets for #297 and #298** ([#301](https://github.com/plater7/docrawl/pull/301))
- **deps: bump bandit from 1.8.3 to 1.9.4** ([#304](https://github.com/plater7/docrawl/pull/304))
- **ci: bump softprops/action-gh-release from 3.0.4 to 3.0.5** ([#305](https://github.com/plater7/docrawl/pull/305))
- **deps: bump pip from 26.2.1 to 26.3** ([#306](https://github.com/plater7/docrawl/pull/306))
- **deps: bump pip-audit from 2.9.0 to 2.10.1** ([#303](https://github.com/plater7/docrawl/pull/303))
- **ci: bump the codeql-action group with 4 updates** ([#309](https://github.com/plater7/docrawl/pull/309))
- **deps: bump pip from 26.3 to 26.3.1** ([#311](https://github.com/plater7/docrawl/pull/311))
- **deps: bump uvicorn from 0.55.0 to 0.56.0** ([#308](https://github.com/plater7/docrawl/pull/308))
- **deps: bump uvloop from 0.23.0 to 0.24.0** ([#310](https://github.com/plater7/docrawl/pull/310))
- **ci: bump the codeql-action group with 4 updates** ([#313](https://github.com/plater7/docrawl/pull/313))
- **ci: bump softprops/action-gh-release from 3.0.5 to 3.0.6** ([#315](https://github.com/plater7/docrawl/pull/315))
- **deps: bump platformdirs from 4.14.9 to 4.16.0** ([#312](https://github.com/plater7/docrawl/pull/312))
- **deps: bump pyparsing from 3.3.3 to 3.3.4** ([#316](https://github.com/plater7/docrawl/pull/316))
- **deps: bump pyyaml from 6.0.4 to 6.0.5** ([#314](https://github.com/plater7/docrawl/pull/314))
- **deps: bump lxml-html-clean from 0.4.7 to 0.4.9** ([#317](https://github.com/plater7/docrawl/pull/317))
- **ci: bump softprops/action-gh-release from 3.0.6 to 3.1.1** ([#318](https://github.com/plater7/docrawl/pull/318))
- **deps: bump markdown-it-py from 4.3.0 to 4.4.0** ([#319](https://github.com/plater7/docrawl/pull/319))
- **ci: bump codecov/codecov-action from 7.1.1 to 7.2.0** ([#320](https://github.com/plater7/docrawl/pull/320))
- **deps: bump starlette from 1.10.0 to 1.11.2** ([#321](https://github.com/plater7/docrawl/pull/321))

### Changed
- **release: v1.0.1** ([#292](https://github.com/plater7/docrawl/pull/292)) — primera release que publica imagen a GHCR (`1.0.1`, `1.0`, `latest`)

### Fixed
- **fix(docker): install libatomic1 in base apt layer** ([#269](https://github.com/plater7/docrawl/pull/269)) — el build de la imagen moría en `playwright install-deps chromium` con playwright 1.65.x (`libatomic.so.1` ausente en `python:3.12.9-slim-bookworm`)
- **Publish Docker Image: pin real de `docker/metadata-action` + verificación de release notes por REST** ([#232](https://github.com/plater7/docrawl/issues/232)) — la tag `v1.0.0` apuntaba a un SHA inexistente (`c299e40…`; el de `v5.6.1` es `369eb59…`) y el step "Verify release notes present" usaba `gh release view`, que falla sin repo git

### Security
- Rutas de usuario (`output_path`, `state_file_path`) y la carga de `.job_state.json` ahora se canonicalizan con `os.path.realpath` y se valida la contención contra el data root vía `src.utils.safe_paths.resolve_under_root()` (CWE-22, CodeQL `py/path-injection`). Se rechazan paths hermanos con el mismo prefijo (`/data-backup`), traversal con `..` y symlinks que apuntan fuera del root. La comprobación se hace con `os.path.realpath(...)` + `startswith(root)` sobre el valor normalizado, que es la forma que CodeQL modela como `Path::SafeAccessCheck` (un wrapper como `os.path.normcase` rompe el modelo y la alerta persiste).
## [v1.0.0] - 2026-10-03

### Added
- GET /api/stats endpoint returning live job counters (requiere `X-Api-Key` cuando `API_KEY` está configurado)
- SSE event schema documentation (docs/SSE-EVENTS.md)
- RELEASING.md — 7-step release process
- Doc freshness CI check (scripts/check_doc_freshness.py + lint.yml step)
- OpenSSF Scorecard compliance: workflow permissions scoped to job level with concurrency groups

### Changed
- pytest coverage threshold raised from 60% to 70%
- PROJECT_STATUS.md updated to v0.10.0 with accurate workflow list and feature table
- runner.py: _process_page closure extracted to module-level standalone function

### Fixed
- /api/health/ready no longer echoes provider URLs (Ollama/LM Studio/llama.cpp) or raw exception messages; internal endpoint details stay out of the unauthenticated response
- CVE PYSEC-2024-38 (fastapi) and GHSA-7mpr-5m44-h73r (markdownify) resolved
- **fix(playwright): use async context managers to prevent browser resource leaks — v1.0.0** ([#150](https://github.com/plater7/docrawl/pull/150))
- **fix(runner): _generate_index uses / separator for correct relative links — v1.0.0** ([#148](https://github.com/plater7/docrawl/pull/148))
- **fix(cleanup): raise RuntimeError after max retries so pages_partial counter works — v1.0.0** ([#149](https://github.com/plater7/docrawl/pull/149))
- **v1.0.0 - Production Ready: Docs, DX, release automation** ([#86](https://github.com/plater7/docrawl/pull/86))

### Security
- /docs, /redoc, /openapi.json and /api/stats stay behind API key auth; the exempt set remains `/` and `/api/health/ready` only
- pip-audit runs with `--strict` and no CVE suppressions (CVE-2026-4539 no longer applies: pygments >= 2.20.0)

---

## [v0.11.0] - unreleased

### Fixed
- **fix(security): sanitize CSS selectors and warn on skip_llm_cleanup misuse** ([#181](https://github.com/plater7/docrawl/pull/181))

---

## [v0.10.0] - 2026-03-14

### Added
- **feat(api,runner): document HTTP fallback chain and log fetch method summary** ([#157](https://github.com/plater7/docrawl/pull/157))
- **feat(scraper): ReaderLM converter — single-pass HTML→Markdown without LLM cleanup** ([#171](https://github.com/plater7/docrawl/pull/171))
- **feat(llm): add llama.cpp server support as new LLM provider** ([#172](https://github.com/plater7/docrawl/pull/172))

---
- **test(robots): add Disallow: / + Allow: /subpath/ coverage** ([#182](https://github.com/plater7/docrawl/pull/182))
- **docs: add GitHub advisory URL to SECURITY.md and OpenSSF badge (Scorecard)** ([#191](https://github.com/plater7/docrawl/pull/191))
- **fix(docker): pin base image to SHA256 digest (PinnedDependencies)** ([#189](https://github.com/plater7/docrawl/pull/189))
- **feat(fuzz): add atheris fuzzing for URL validator, filter, and CSS selectors** ([#193](https://github.com/plater7/docrawl/pull/193))
- **test(exceptions): add coverage for LLMProviderError hierarchy** ([#194](https://github.com/plater7/docrawl/pull/194))
- **test(main): add coverage for middleware, handlers, and serve_ui** ([#195](https://github.com/plater7/docrawl/pull/195))
- **tests: Expanded testing coverage to support Python 3.13 in addition to existing versions** ([#200](https://github.com/plater7/docrawl/pull/200))
- **feat(ui): UI improvements v2 — theme system refactor + Glassmorphism theme** ([#199](https://github.com/plater7/docrawl/pull/199))
- **ci: bump ossf/scorecard-action from 2.4.1 to 2.4.3** ([#196](https://github.com/plater7/docrawl/pull/196))
- **ci: bump softprops/action-gh-release from 2.5.0 to 2.6.1** ([#197](https://github.com/plater7/docrawl/pull/197))
- **ci: bump github/codeql-action from 3.32.5 to 4.33.0** ([#198](https://github.com/plater7/docrawl/pull/198))
- **feat(ui): redesign — single industrial theme, full API coverage, no scroll** ([#202](https://github.com/plater7/docrawl/pull/202))
- **test: E2E sanity cycle (branch→PR→CI→squash merge)** ([#231](https://github.com/plater7/docrawl/pull/231))
- **ci: bump docker/login-action from 3.7.0 to 4.6.0** ([#223](https://github.com/plater7/docrawl/pull/223))
- **ci: bump actions/setup-python from 6.2.0 to 7.0.0** ([#224](https://github.com/plater7/docrawl/pull/224))
- **ci: bump github/codeql-action/analyze from 4.33.0 to 4.37.8** ([#225](https://github.com/plater7/docrawl/pull/225))
- **deps: update pytest-cov requirement from >=4.1.0 to >=7.1.0** ([#226](https://github.com/plater7/docrawl/pull/226))
- **deps: update fastapi requirement from >=0.109.0 to >=0.141.1** ([#227](https://github.com/plater7/docrawl/pull/227))
- **deps: update playwright requirement from >=1.41.0 to >=1.63.0** ([#229](https://github.com/plater7/docrawl/pull/229))
- **deps: update pydantic requirement from >=2.5.0 to >=2.13.5** ([#230](https://github.com/plater7/docrawl/pull/230))
- **deps: Update uvicorn requirement from >=0.27.0 to >=0.54.0** ([#228](https://github.com/plater7/docrawl/pull/228))
- **ci: bump docker/metadata-action from 5.6.1 to 6.2.0** ([#233](https://github.com/plater7/docrawl/pull/233))
- **ci: bump ossf/scorecard-action from 2.4.3 to 2.4.4** ([#234](https://github.com/plater7/docrawl/pull/234))
- **ci: bump github/codeql-action/upload-sarif from 4.33.0 to 4.38.2** ([#240](https://github.com/plater7/docrawl/pull/240))
- **deps: update slowapi requirement from >=0.1.9 to >=0.1.10** ([#235](https://github.com/plater7/docrawl/pull/235))
- **deps: update fastapi requirement from >=0.141.1 to >=0.142.2** ([#236](https://github.com/plater7/docrawl/pull/236))
- **deps: update pytest requirement from >=7.4.0 to >=9.1.1** ([#237](https://github.com/plater7/docrawl/pull/237))
- **deps: update sse-starlette requirement from >=1.8.0 to >=3.5.0** ([#238](https://github.com/plater7/docrawl/pull/238))
- **deps: update readability-lxml requirement from >=0.8.1 to >=0.9** ([#239](https://github.com/plater7/docrawl/pull/239))
- **deps: update beautifulsoup4 requirement from >=4.12.0 to >=4.15.0** ([#241](https://github.com/plater7/docrawl/pull/241))
- **deps: update pydantic requirement from >=2.13.5 to >=2.14.0** ([#242](https://github.com/plater7/docrawl/pull/242))
- **ci: bump docker/setup-buildx-action from 4.0.0 to 4.4.1** ([#243](https://github.com/plater7/docrawl/pull/243))
- **ci: bump actions/stale from 9.1.0 to 11.0.0** ([#244](https://github.com/plater7/docrawl/pull/244))
- **deps: update fastapi requirement from >=0.142.2 to >=0.143.0** ([#245](https://github.com/plater7/docrawl/pull/245))
- **ci: bump github/codeql-action/autobuild from 4.37.8 to 4.38.3** ([#246](https://github.com/plater7/docrawl/pull/246))
- **ci: bump codecov/codecov-action from 5.5.2 to 7.1.1** ([#247](https://github.com/plater7/docrawl/pull/247))
- **deps: update pydantic requirement from >=2.14.0 to >=2.14.1** ([#248](https://github.com/plater7/docrawl/pull/248))
- **deps: update playwright requirement from >=1.63.0 to >=1.64.0** ([#249](https://github.com/plater7/docrawl/pull/249))
- **ci: bump softprops/action-gh-release from 2.6.1 to 3.0.3** ([#250](https://github.com/plater7/docrawl/pull/250))
- **deps: update fastapi requirement from >=0.143.0 to >=0.143.3** ([#251](https://github.com/plater7/docrawl/pull/251))
- **ci: bump ossf/scorecard-action from 2.4.4 to 2.5.0** ([#252](https://github.com/plater7/docrawl/pull/252))
- **ci: bump docker/build-push-action from 7.0.0 to 7.4.0** ([#253](https://github.com/plater7/docrawl/pull/253))
- **ci: bump actions/cache from 5.0.3 to 6.1.0** ([#255](https://github.com/plater7/docrawl/pull/255))
- **deps: update fastapi requirement from >=0.143.3 to >=0.162.0** ([#254](https://github.com/plater7/docrawl/pull/254))
- **deps: update playwright requirement from >=1.64.0 to >=1.64.1** ([#256](https://github.com/plater7/docrawl/pull/256))
- **ci: bump github/codeql-action/init from 4.38.3 to 4.39.1** ([#257](https://github.com/plater7/docrawl/pull/257))
- **fix(security): enforce data-root containment for user-supplied paths** ([#258](https://github.com/plater7/docrawl/pull/258))
- **fix(security): shape the containment guard the way CodeQL models it** ([#259](https://github.com/plater7/docrawl/pull/259))
- **deps: update pytest requirement from >=9.1.1 to >=9.2.0** ([#260](https://github.com/plater7/docrawl/pull/260))
- **deps: update sse-starlette requirement from >=3.5.0 to >=3.6.0** ([#261](https://github.com/plater7/docrawl/pull/261))
- **ci: bump actions/setup-python from 7.0.0 to 7.1.0** ([#265](https://github.com/plater7/docrawl/pull/265))
- **ci: bump actions/upload-artifact from 4.6.1 to 7.0.2** ([#266](https://github.com/plater7/docrawl/pull/266))
- **fix(docker): install libatomic1 in base apt layer** ([#269](https://github.com/plater7/docrawl/pull/269))
- **ci: bump github/codeql-action/upload-sarif from 4.38.2 to 4.39.1** ([#264](https://github.com/plater7/docrawl/pull/264))
- **deps: update pytest-asyncio requirement from >=0.21.0 to >=1.4.1.post1** ([#267](https://github.com/plater7/docrawl/pull/267))
- **deps: update pydantic requirement from >=2.14.1 to >=2.14.3** ([#268](https://github.com/plater7/docrawl/pull/268))
- **ci: bump docker/login-action from 4.6.0 to 4.8.0** ([#270](https://github.com/plater7/docrawl/pull/270))
- **ci: bump softprops/action-gh-release from 3.0.3 to 3.0.4** ([#271](https://github.com/plater7/docrawl/pull/271))
- **deps: update fastapi requirement from >=0.162.0 to >=0.162.7** ([#272](https://github.com/plater7/docrawl/pull/272))
- **deps: update sse-starlette requirement from >=3.6.0 to >=3.7.0** ([#273](https://github.com/plater7/docrawl/pull/273))
- **deps: update pytest-asyncio requirement from >=1.4.1.post1 to >=1.5.0** ([#275](https://github.com/plater7/docrawl/pull/275))
- **deps: update playwright requirement from >=1.64.1 to >=1.65.1** ([#276](https://github.com/plater7/docrawl/pull/276))
- **ci: bump github/codeql-action/autobuild from 4.39.1 to 4.39.3** ([#274](https://github.com/plater7/docrawl/pull/274))
- **ci: fix duplicate env key in docker-publish gate (workflow invalid since 2026-10-03)** ([#277](https://github.com/plater7/docrawl/pull/277))
- **ci(deps): group github/codeql-action subactions in one Dependabot PR** ([#278](https://github.com/plater7/docrawl/pull/278))
- **ci: bump github/codeql-action/upload-sarif from 4.39.1 to 4.39.3 in the codeql-action group** ([#280](https://github.com/plater7/docrawl/pull/280))
- **deps: update playwright requirement from >=1.65.1 to >=1.65.2** ([#279](https://github.com/plater7/docrawl/pull/279))
- **ci: bump actions/checkout from 4.2.2 to 7.0.1** ([#281](https://github.com/plater7/docrawl/pull/281))
- **deps: update markdownify requirement from >=0.11.6 to >=1.2.4** ([#282](https://github.com/plater7/docrawl/pull/282))
- **ci: bump the codeql-action group with 4 updates** ([#283](https://github.com/plater7/docrawl/pull/283))
- **deps: update pydantic requirement from >=2.14.3 to >=2.14.4** ([#284](https://github.com/plater7/docrawl/pull/284))
- **ci: bump ossf/scorecard-action from 2.5.0 to 2.6.0** ([#285](https://github.com/plater7/docrawl/pull/285))
- **deps: update fastapi requirement from >=0.162.7 to >=0.165.0** ([#286](https://github.com/plater7/docrawl/pull/286))
- **fix(ci): pin scorecard-action back to v2.5.0 (v2.6.0 image is broken in GHCR)** ([#287](https://github.com/plater7/docrawl/pull/287))
- **fix(deps): ignore scorecard-action 2.6.0 in Dependabot** ([#288](https://github.com/plater7/docrawl/pull/288))
- **deps: update httpx requirement from >=0.26.0 to >=0.29.0** ([#289](https://github.com/plater7/docrawl/pull/289))
- **deps: update sse-starlette requirement from >=3.7.0 to >=3.7.1** ([#290](https://github.com/plater7/docrawl/pull/290))
- **ci: bump the codeql-action group with 4 updates** ([#291](https://github.com/plater7/docrawl/pull/291))

## [v0.9.99] - 2026-03-14

### Added
- **refactor(routes): replace __import__('os') anti-pattern with top-level import — v0.9.99** ([#147](https://github.com/plater7/docrawl/pull/147))

---

## [v0.9.50] - 2026-03-14

### Added
- **fix(ui): 1920x1080 layout — wider container, 65/35 grid, sticky panel, button reorder** ([#156](https://github.com/plater7/docrawl/pull/156))

---

## [v0.9.11] - 2026-03-14

### Added
- **test(runner): increase coverage from 26% to ≥70%** ([#155](https://github.com/plater7/docrawl/pull/155))

---

## [v0.9.10] - 2026-03-04
### Added
- **fix(ui): send phase_change before scraping loop** ([#151](https://github.com/plater7/docrawl/pull/151))
- **feat(ui): two-column layout - job history panel** ([#153](https://github.com/plater7/docrawl/pull/153))
- **Pause/Resume** — `POST /jobs/{id}/pause` pausa el job después de la página actual; `POST /jobs/{id}/resume` lo reanuda en el mismo proceso; `asyncio.Event` interno (set=running, clear=paused) — PR 3.1 ([#131](https://github.com/plater7/docrawl/pull/131))
- **State Checkpoint** — al pausar se escribe `{output_path}/.job_state.json` (atomic write) con URLs completadas/fallidas/pendientes + `JobRequest` serializado — PR 3.1
- **Resume from State** — `POST /api/jobs/resume-from-state` crea un nuevo job procesando solo las URLs pendientes del checkpoint; protección path traversal (solo bajo `/data`) — PR 3.1
- **Structured Output** — `output_format: "json"` devuelve `StructuredPage` con 7 tipos de `ContentBlock` (heading, paragraph, code, table, list, blockquote, image) — PR 3.2 ([#133](https://github.com/plater7/docrawl/pull/133))
- **Pipeline Mode** — `use_pipeline_mode: true` activa productor/consumidor con `asyncio.Queue(maxsize=20)` y backpressure; dedup + LLM cleanup en paralelo al scraping — PR 3.3 ([#134](https://github.com/plater7/docrawl/pull/134))
- **Converter Plugins** — `MarkdownConverter` Protocol + registro estático; `GET /api/converters`; campo `converter` en `JobRequest`; `MarkdownifyConverter` como default — PR 3.4 ([#135](https://github.com/plater7/docrawl/pull/135))
- **feat(discovery): add sitemap_cache param to enable future sitemap caching** ([#152](https://github.com/plater7/docrawl/pull/152))
- **feat(scraper): add readability-lxml fallback extraction** ([#158](https://github.com/plater7/docrawl/pull/158))
- **feat(runner): add scrape-level retries for Playwright fallback** ([#159](https://github.com/plater7/docrawl/pull/159))
- **feat(api,scraper): add per-job custom CSS selectors for extraction** ([#160](https://github.com/plater7/docrawl/pull/160))
- **feat(jobs): track and expose scrape retry count in SSE and status API** ([#161](https://github.com/plater7/docrawl/pull/161))
- **ci: Bumps actions/setup-python from 5 to 6** ([#169](https://github.com/plater7/docrawl/pull/169))
- **fix(ci): add git pull --rebase before push in auto-commit workflows** ([#173](https://github.com/plater7/docrawl/pull/173))
- **fix: close #162 (Allow: directive), #165 (LLM error hierarchy), #164 (runner coverage +17pp)** ([#174](https://github.com/plater7/docrawl/pull/174))
- **test: increase coverage for manager, runner, and discovery** ([#175](https://github.com/plater7/docrawl/pull/175))
- **fix: harden docker-publish against silent failures and bad tags** ([#176](https://github.com/plater7/docrawl/pull/176))

## [v0.9.9] - 2026-03-03

### Added
- **Semantic Chunking** — `chunk_markdown()` divide por headings H1-H3 con `_mask_code_blocks()` para no partir bloques de código — PR 2.1
- **Cleanup Heuristics** — `classify_chunk()` introduce `CleanupLevel` (skip/cleanup/heavy); detecta tablas rotas y LaTeX — PR 2.2
- **Dedup + Block Detection** — `content_hash()` para deduplicar páginas repetidas; `is_blocked_response()` detecta bot-checks (Cloudflare, CAPTCHA); contadores `pages_skipped` y `pages_blocked` — PR 2.3
- **Page Cache** — `PageCache` con TTL 24h y escritura atómica; opt-in via `use_cache: false`; campo `cache_dir` configurable — PR 2.4
- **Token Estimation** — `_estimate_tokens()` con ratios distintos para código (3.0), tablas (3.5) y prosa (4.0) — PR 2.5
- **API Version** — `X-API-Version: 0.9.9` — PR 2.5
- **feat(lmstudio): LM Studio local provider — model listing, generation, health check, UI integration** ([#154](https://github.com/plater7/docrawl/pull/154))

## [v0.9.8] - 2026-03-03

### Added
- **Docker Hardening** — imagen base `python:3.12.9-slim-bookworm` fijada; sin curl en runtime; healthcheck via `python -c urllib.request` — PR 1.1
- **PagePool** — pool de páginas Playwright reutilizables (`asyncio.Queue`); env var `PAGE_POOL_SIZE`; opt-out via `use_page_pool: false`; inicializado en el lifespan de FastAPI — PR 1.2
- **HTTP Fast-Path** — `fetch_html_fast()` intenta HTTP plano antes de Playwright para páginas estáticas; opt-out via `use_http_fast_path: false`; `filter_sitemap_by_path` filtra URLs del sitemap al subpath base — PR 1.3
- **Parallel Discovery** — BFS paralelo con `asyncio.gather` por nivel de profundidad; env var `DISCOVERY_CONCURRENCY` — PR 1.4
- **Job TTL** — cleanup background de jobs completados; `JOB_TTL_SECONDS` env var; `asyncio.Lock` en `JobManager` para thread safety; campo `completed_at` en `Job` — PR 1.5

---

## [v0.9.7] - 2026-02-27

### Added
- **Structured Logging** — logs emitidos como JSON (`timestamp`, `level`, `logger`, `message` + campos extra) — closes #109
- **Token Tracking** — cada llamada a Ollama loguea `prompt_tokens` y `completion_tokens` del response — closes #105
- **API Versioning** — middleware `X-API-Version: 0.9.7` header en todas las respuestas — closes #103
- **Docker Publish Workflow** — nuevo `.github/workflows/docker-publish.yml` que publica imagen a GHCR al hacer push de un tag `v*` — closes #108
- **Pre-commit Hooks** — `.pre-commit-config.yaml` con `ruff` (lint + format) — closes #106
- **Multi-provider docs** — sección en README con instrucciones de configuración para Ollama, OpenRouter y OpenCode — closes #111
- **Conventional Commits** — documentado en CONTRIBUTING.md con tipos, ejemplos y reglas — closes #107

### Fixed
- **Health Check** — `/api/health/ready` retorna HTTP 503 cuando el provider LLM no está disponible (antes retornaba 200 con `ready: false`) — closes #104
- **Error Sanitization** — handler global de excepciones retorna `{"error": "Internal server error"}` sin exponer stack traces — closes #113
- **CI optimization** — eliminada instalación innecesaria de Playwright en `test.yml` (browsers no requeridos para unit tests) — closes #112

### Changed
- CONTRIBUTING.md estandarizado en español con sección de Conventional Commits — closes #110

---
- **fix(ci): move permissions to job level (TokenPermissions)** ([#188](https://github.com/plater7/docrawl/pull/188))
- **fix(ci): pin inline pip installs to exact versions (PinnedDependencies)** ([#190](https://github.com/plater7/docrawl/pull/190))
- **release: prepare v1.0.0-public** ([#207](https://github.com/plater7/docrawl/pull/207))

## [v0.9.6b] - 2026-02-26

### Fixed
- **Footer siempre visible** ([#121](https://github.com/plater7/docrawl/pull/121)) — `position: relative` ocultaba el footer bajo el fold (después del `.summary` con `display:none`); cambiado a `position: fixed; bottom: 0` para que sea permanentemente visible en los 3 temas; fondo semi-transparente + `backdrop-filter: blur` para legibilidad; `padding-bottom: 3rem` en `body` para que el contenido no quede tapado

---

## [v0.9.6a] - 2026-02-26

### Added
- **Footer de identidad en UI** ([feat](https://github.com/plater7/docrawl)) — leyenda inferior con nombre del proyecto, versión dinámica (desde `/api/info`), URL del repo, autor, y modelos usados durante el desarrollo; se actualiza automáticamente al cargar la UI
- **Endpoint `GET /api/info`** — expone metadata del build: `name`, `version`, `repo`, `author`, `models_used`; la UI lo consume para mostrar siempre la versión que está corriendo en el container
- **`APP_VERSION` constante** en `main.py` — fuente canónica única de versión, usada tanto en FastAPI metadata como en `/api/info`

### Changed
- `main.py`: `version="0.9.0"` → `version=APP_VERSION` ("0.9.6a") — sincroniza FastAPI OpenAPI con el tag del release
- `README.md`: roadmap P0/P1/P2 actualizado con estado real de fixes (10/14 P0 resueltos), métricas del repo (113+ issues, 119+ PRs), API docs incluyen nuevo endpoint

---

## [v0.9.6] - 2026-02-26

### Fixed
- **Escrituras atómicas en runner.py** ([#99](https://github.com/plater7/docrawl/issues/99)) — `file_path.write_text()` reemplazado por escritura a `.tmp` + `Path.rename()` para prevenir archivos corruptos en caso de crash durante el guardado
- **`print()` eliminados de discovery.py** ([#89](https://github.com/plater7/docrawl/issues/89)) — ~27 llamadas `print(f"[DISCOVERY] ...", flush=True)` removidas; logging ya existía via `logger.info/warning/error` duplicado

---

## [v0.9.5] - 2026-02-26

### Fixed
- **Cache de listas de modelos** ([#92](https://github.com/plater7/docrawl/issues/92)) — `get_available_models()` ahora cachea resultados 60s por provider (`_model_cache` + `time.monotonic()`); evita HTTP repetidos a Ollama/OpenRouter en cada job
- **Retry con backoff exponencial en filter_urls_with_llm** ([#94](https://github.com/plater7/docrawl/issues/94)) — agregado `FILTER_MAX_RETRIES = 3` y `asyncio.sleep(2**attempt)` (1s, 2s, 4s); antes fallaba silenciosamente en el primer error
- **Backoff exponencial en cleanup_markdown** ([#100](https://github.com/plater7/docrawl/issues/100)) — `MAX_RETRIES` 2→3, lista hardcodeada `[1, 3]` reemplazada por `2**attempt` para consistencia

---

## [v0.9.4] - 2026-02-26

### Added
- **Suite de tests unitarios** ([#55](https://github.com/plater7/docrawl/issues/55)) — 200 tests nuevos (295 total), cobertura del código unit-testable de ~20% a 57%
  - `tests/api/test_models.py` (29) — validación de `JobRequest`, `OllamaModel`, `JobStatus`
  - `tests/api/test_routes.py` (19) — endpoints FastAPI vía TestClient
  - `tests/jobs/test_manager.py` (21) — ciclo de vida de `Job`, CRUD de `JobManager`
  - `tests/crawler/test_url_filter.py` (38) — `filter_urls()`, `_matches_language()` todos los branches
  - `tests/llm/test_client.py` (26) — routing de providers, fetching de modelos, `generate()`
  - `tests/llm/test_filter.py` (13) — `filter_urls_with_llm()` incluyendo fallbacks
  - `tests/llm/test_cleanup.py` (25) — `needs_llm_cleanup()`, `cleanup_markdown()` con reintentos
  - `tests/scraper/test_markdown.py` (29) — `html_to_markdown()`, `chunk_markdown()`
- **`.coveragerc`** — excluye `runner.py` y `page.py` (requieren Playwright, pertenecen a tests de integración)

---

## [v0.9.2] - 2026-02-26

### Fixed
- **Security CI gates habilitados** ([#54](https://github.com/plater7/docrawl/issues/54)) — eliminado `|| true` de bandit y pip-audit en `security.yml`; bandit corre con `-ll` (solo HIGH severity), fallos ahora bloquean el build
- **`.dockerignore` añadido** ([#77](https://github.com/plater7/docrawl/issues/77)) — excluye `.git/`, `data/`, `tests/`, `worker/node_modules`, `audit-reports/`, `.env.*`; reduce build context y previene leakage accidental de secretos
- **Test deps separados de imagen de producción** ([#78](https://github.com/plater7/docrawl/issues/78)) — `requirements.txt` solo contiene deps runtime; creado `requirements-dev.txt` con `-r requirements.txt` + pytest stack; workflows actualizados
- **`cloudflared` pinneado a versión específica** ([#79](https://github.com/plater7/docrawl/issues/79)) — `cloudflare/cloudflared:latest` → `cloudflare/cloudflared:2024.12.2`
- **Coverage threshold añadido** ([#81](https://github.com/plater7/docrawl/issues/81)) — `--cov-fail-under=50` en `pytest.ini`; tests fallan si coverage cae por debajo del 50%

### Changed
- Workflows `lint.yml` y `test.yml` usan `requirements-dev.txt` para cache key y dependencias

---

## [v0.9.1] - 2026-02-26

### Fixed
- **`max_concurrent` ahora funciona** — semaphore-based concurrency con `asyncio.Semaphore` + `asyncio.Lock` para contadores compartidos; el parámetro ya no se ignora silenciosamente (#56)
- **Truncamiento silencioso del LLM eliminado** — `num_ctx` ahora se calcula dinámicamente (`max(2048, tokens_estimados + 1024)`) en vez del valor hardcodeado `8192`; chunk size reducido de 16KB a 6KB (#57)
- **Blocking sync HTTP en async context** — `_get_openrouter_models()` convertido a `async def` con `httpx.AsyncClient`; ya no bloquea el event loop (#59)
- **`asyncio.create_task` fire-and-forget** — añadido `done_callback` para loguear errores/cancelaciones; `JobManager.shutdown()` cancela y awaita todas las tareas activas vía FastAPI lifespan (#60)

### Changed
- `DEFAULT_CHUNK_SIZE` reducido de 16000 a 6000 caracteres para evitar context overflow en modelos pequeños
- Versión de la app: `0.1.0` → `0.9.1`

---

## [v0.9.0] - 2026-02-26

### Security (15 vulnerabilities fixed)
- **Path Traversal (CONS-001 / #47)** — `output_path` validated against `/data` boundary via `Path.resolve()`
- **Auth on all endpoints (CONS-002 / #48)** — `X-Api-Key` middleware; dev-local mode if `API_KEY` unset
- **Port 8002 bypass (CONS-003 / #49)** — API key middleware covers all non-exempt paths
- **Worker auth (CONS-004 / #50)** — Cloudflare Worker validates `X-Api-Key` before proxying
- **SSRF via Playwright (CONS-005 / #51)** — `validate_url_not_ssrf()` in `PageScraper.get_html()`, `fetch_markdown_native()`, `fetch_markdown_proxy()`
- **XSS via innerHTML (CONS-006 / #52)** — Replaced all untrusted `innerHTML` assignments with safe DOM API (`textContent`, `createElement`, `appendChild`)
- **Rate limiting (CONS-007 / #53)** — `slowapi` limiter: 10 req/min on `POST /api/jobs`; concurrent job cap via `MAX_CONCURRENT_JOBS`
- **Prompt injection (CONS-012 / #58)** — LLM prompts sanitized
- **XXE in sitemap parser (CONS-018 / #64)** — `defusedxml` replacing stdlib `xml.etree`
- **SSRF via markdown proxy (CONS-019 / #65)** — `validate_proxy_url` validator blocks non-HTTPS and private IPs
- **Parameter limits (CONS-020 / #66)** — Pydantic `Field` bounds on `delay_ms`, `max_concurrent`, `max_depth`, model name pattern
- **Data exfiltration (CONS-021 / #67)** — Warning banner when external provider selected
- **Security headers (CONS-022 / #68)** — `SecurityHeadersMiddleware`: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Content-Security-Policy`
- **CORS (CONS-034 / #80)** — `CORSMiddleware` with `CORS_ORIGINS` env var; default deny

### Added
- `src/utils/security.py` — shared `validate_url_not_ssrf()` utility
- Concurrent job limit (`MAX_CONCURRENT_JOBS` env, default 5)
- Rate limiter error handler (429 JSON response)

### Tests
- 41 new tests covering security validators, SSRF utility, job manager, and routes
- Patch coverage raised from 11.57% to >70% on new code

---

## [v0.8.5] - 2026-02-20

### Added
- **UI Theme Selector** - Selector de tema con persistencia `localStorage`
  - 🌈 **SYNTHWAVE** (default) — neon magenta/cyan, Orbitron + VT323
  - 💚 **TERMINAL** — fósforo verde CRT, IBM Plex Mono, scanlines, viñeta
  - ⚪ **BASIC** — dark UI limpia y minimalista
- **Smart Sitemap Sampling** — sub-sitemaps genéricos se muestrean (5 primeros) antes de descargar todos; se saltan si <10% de URLs son relevantes
- **Regional Language Variants** — filtrado de idioma expandido con variantes regionales (`es-mx`, `en-au`, `fr-ca`, `de-at`, `zh-hk`, `pt-pt`, etc.)
- **Cloudflare Setup Docs** — `docs/SETUP.md` con instrucciones completas de Tunnel + Workers VPC
- **Global Sitemap Timeout** — descubrimiento limitado a 360s para evitar timeouts en sitemaps masivos
- **Language-aware URL filtering** — si la URL base tiene prefijo de idioma, excluye URLs sin prefijo (evita falsos positivos)

### Fixed
- **Path Prefix False Positive** — filtro `startswith` ahora requiere separador `/` para evitar matches parciales (p.ej. `/intune` no es prefijo de `/intune-for-education`)

---

## [v0.7.0-alpha] - 2026-02-19

### Added
- **Free Model Indicators** - Badges visuales para modelos gratuitos
  - 🏠 **Local** para Ollama (todos son locales/free)
  - 🆓 **Free** para OpenRouter/OpenCode modelos gratuitos
- **Priority Sorting** - Modelos free se muestran primero en selectores
- **Smart Hints** - Sugerencias priorizan modelos free disponibles
- **API Enhancement** - Nuevo campo `is_free` en `/api/models`

### Changed
- Selectores ordenan modelos: free → paid
- Hints dinámicos muestran badge de tipo (Local/Free)

---

## [v0.6.0-alpha] - 2026-02-19

### Added
- **Dynamic Model Suggestions** - Los hints muestran modelos disponibles del provider seleccionado
- **Language Filtering** - Filtrado de idioma para evitar docs multilingües (default: English)
  - Patrones: `/en/`, `/es/`, `/fr/`, `/de/`, `/ja/`, `/zh/`, `/pt/`
  - UI selector con opción "All languages"
- **Native Markdown Support** - `Accept: text/markdown` con fallback a proxy/Playwright
  - Track de fetch method: native, proxy, playwright
  - Stats en UI: `⚡ N via native markdown`

### Fixed
- **Syntax Error** - Corregido error en expresión ternaria de `routes.py:44`

### Tests
- Comprehensive tests for `filter.py` (language filtering, URL patterns)
- Comprehensive tests for `robots.py` (parsing, caching)

---

## [v0.5.10-alpha] - 2026-02-18

### Added
- **Multi-Provider Support** - Ollama, OpenRouter, OpenCode APIs
- **Model Filtering by Role** - UI muestra solo modelos apropiados por selector

### Fixed
- **Discovery Tests** - Alineados con estrategia cascade

---

## [v0.5.5-alpha] - 2026-02-14

### Fixed
- **ASGI Crash** - `GeneratorExit` handling en `event_stream()` 
- **SSE Stability** - Ping cada 15s, frontend reconnection logic
- **Discovery Cascade** - Se detiene en primera estrategia exitosa
- **Docker Logs** - Todos los eventos SSE logueados con timestamps

---

## [v0.5.0-alpha] - 2026-02-14

### Added
- **Ollama Inference Parameters** - `num_ctx`, `num_predict`, `temperature`, `num_batch`
- Dynamic timeouts basados en tamaño de chunk

---

## [v0.4.0-alpha] - 2026-02-14

### Added
- **DOM Pre-cleaning** - Remueve nav, footer, sidebar, cookie banners
- **Content Extraction** - Focus en `main`, `article`, `[role='main']`
- **Smart Skip** - Chunks limpios saltan LLM cleanup

### Changed
- Chunk size: 8KB → 16KB
- Timeouts: fijo 120s → dinámico 45-90s

---

## [v0.3.0-alpha] - 2026-02-14

### Added
- **Phase Banner** - Indicador visual de fase activa con colores
- **SSE Enriched Events** - `phase_change`, `log` con `active_model`, `progress`
- **Log Badges** - Colores por fase en cada entrada

---

## [v0.2.0-alpha] - 2026-02-14

### Added
- **Multi-Model Selectors** - 3 modelos por rol (crawl, pipeline, reasoning)
- **Smart Output Path** - Auto-generado desde URL

---

## [v0.1.0-alpha] - 2026-02-10

### Added
- **Cascade Discovery** - sitemap.xml → nav/sidebar → recursive crawl
- **Deterministic + LLM Filtering** - URL filtering pipeline
- **Playwright Scraping** - Headless Chromium rendering
- **LLM Cleanup** - Markdown cleanup por chunks con retry
- **SSE Progress** - Real-time updates
- **Job Cancellation** - Stop anytime, keep processed
- **robots.txt Support** - Respetar crawl-delay
- **Cloudflare Exposure** - Tunnel + Workers VPC

---

> 🤖 **Note**: This project uses AI-assisted development with human review.
> 
> **Bot**: OpenCode 🤖 (model: glm-5-free)
>
> _Co-authored-by: OpenCode 🤖 <opencode@anomaly.la>_
