# Docrawl Dockerfile
#
# 🤖 Generated with AI assistance by DocCrawler 🕷️ (model: qwen3-coder:free) and human review.

# Pinned to SHA256 digest for reproducible builds (Scorecard PinnedDependencies).
# To update digest: docker buildx imagetools inspect python:3.12.9-slim-bookworm --format '{{json .Manifest}}' | python3 -c "import sys,json; print(json.load(sys.stdin)['digest'])"
FROM python:3.12.9-slim-bookworm@sha256:48a11b7ba705fd53bf15248d1f94d36c39549903c5d59edcfa2f3f84126e7b44

WORKDIR /app

# Install system dependencies for Playwright (consolidated layer, no curl)
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget \
    gnupg \
    libatomic1 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd -r docrawl && useradd -r -g docrawl -m -d /home/docrawl docrawl

# Copy requirements first for better caching
COPY requirements.txt requirements.lock.txt ./
# Hash-pinned install (Scorecard Pinned-Dependencies): every wheel/sdist is verified
# against the digests in requirements.lock.txt. Regenerate with:
#   uv pip compile requirements.txt --universal --generate-hashes -o requirements.lock.txt
RUN pip install --no-cache-dir --require-hashes -r requirements.lock.txt

# Install Playwright system dependencies
RUN playwright install-deps chromium

# Copy application code
COPY src/ ./src/

# Create data directory and set permissions
RUN mkdir -p /data && chown -R docrawl:docrawl /data

# Switch to non-root user
USER docrawl

# Install Playwright browsers as docrawl user (installs to ~/.cache/ms-playwright)
RUN playwright install chromium

EXPOSE 8002

# Health check - verifies the API is responding (python urllib replaces curl dependency)
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8002/api/health/ready')" || exit 1

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8002", "--timeout-graceful-shutdown", "5"]
