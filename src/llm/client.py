"""LLM client supporting multiple providers: Ollama, OpenRouter, OpenCode."""

# 🤖 Generated with AI assistance by DocCrawler 🕷️ (model: qwen3-coder:free) and human review.

import os
import time
import logging
from typing import Any

import httpx

from src.exceptions import LLMConnectionError, LLMTimeoutError, LLMRateLimitError

logger = logging.getLogger(__name__)

# Model list cache: provider -> (models, timestamp)
_model_cache: dict[str, tuple[list[dict[str, Any]], float]] = {}
MODEL_CACHE_TTL = 60  # seconds

# Environment variables
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OPENCODE_API_KEY = os.environ.get("OPENCODE_API_KEY", "")
LMSTUDIO_URL = os.environ.get("LMSTUDIO_URL", "http://localhost:1234/v1")
LMSTUDIO_API_KEY = os.environ.get("LMSTUDIO_API_KEY", "")
LLAMACPP_URL = os.environ.get("LLAMACPP_URL", "http://localhost:8080/v1")
LLAMACPP_API_KEY = os.environ.get("LLAMACPP_API_KEY", "")

# Provider configurations
PROVIDERS = {
    "ollama": {
        "base_url": OLLAMA_URL,
        "requires_api_key": False,
        "model_format": "model",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "requires_api_key": True,
        "model_format": "model",
    },
    "opencode": {
        "base_url": "https://api.opencode.ai/v1",
        "requires_api_key": True,
        "model_format": "model",
    },
    "lmstudio": {
        "base_url": LMSTUDIO_URL,
        "requires_api_key": False,
        "model_format": "model",
    },
    "llamacpp": {
        "base_url": LLAMACPP_URL,
        "requires_api_key": False,
        "model_format": "model",
    },
}

# Known models by provider (for UI selectors)
# These are used to filter/populate the model selectors based on provider
PROVIDER_MODELS = {
    "ollama": [],  # Dynamic - fetched from Ollama API
    "openrouter": [],  # Dynamic - fetched from OpenRouter API
    "opencode": [
        "opencode/claude-sonnet-4-5",
        "opencode/claude-haiku-4-5",
        "opencode/gpt-5-nano",
        "opencode/minimax-m2.5-free",
        "opencode/kimi-k2.5-free",
        "opencode/glm-4.7-free",
    ],
    "llamacpp": [],  # Dynamic - fetched from llama.cpp API
}


async def get_available_models(provider: str = "ollama") -> list[dict[str, Any]]:
    """Get list of available models for a provider. Results cached for MODEL_CACHE_TTL seconds."""
    now = time.monotonic()
    cached = _model_cache.get(provider)
    if cached is not None:
        models, ts = cached
        if now - ts < MODEL_CACHE_TTL:
            # provider is a query parameter: collapse line breaks before logging
            # (CWE-117). Inline replace() keeps it visible to CodeQL's sanitizer.
            safe_provider = provider.replace("\r", " ").replace("\n", " ")
            logger.debug(f"Model cache hit for provider '{safe_provider}'")
            return models

    if provider == "ollama":
        models = await _get_ollama_models()
    elif provider == "openrouter":
        models = await _get_openrouter_models()
    elif provider == "opencode":
        models = _get_opencode_models()
    elif provider == "lmstudio":
        models = await _get_lmstudio_models()
    elif provider == "llamacpp":
        models = await _get_llamacpp_models()
    else:
        return []

    _model_cache[provider] = (models, now)
    return models


async def _get_ollama_models() -> list[dict[str, Any]]:
    """Get list of available Ollama models."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{OLLAMA_URL}/api/tags", timeout=10)
            response.raise_for_status()
            data = response.json()
            return [
                {
                    "name": m["name"],
                    "size": m.get("size"),
                    "provider": "ollama",
                    "is_free": True,
                }
                for m in data.get("models", [])
            ]
    except Exception as e:
        logger.error(f"Failed to get Ollama models: {e}")
        return []


async def _get_lmstudio_models() -> list[dict[str, Any]]:
    """Get list of available LM Studio models."""
    try:
        headers = {}
        if LMSTUDIO_API_KEY:
            headers["Authorization"] = f"Bearer {LMSTUDIO_API_KEY}"
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{LMSTUDIO_URL}/models", headers=headers, timeout=10
            )
            response.raise_for_status()
            data = response.json()
            return [
                {
                    "name": f"lmstudio/{m['id']}",
                    "size": None,
                    "provider": "lmstudio",
                    "is_free": True,
                }
                for m in data.get("data", [])
            ]
    except Exception as e:
        logger.error(f"Failed to get LM Studio models: {e}")
        return []


async def _get_llamacpp_models() -> list[dict[str, Any]]:
    """Get list of available llama.cpp server models."""
    try:
        headers = {}
        if LLAMACPP_API_KEY:
            headers["Authorization"] = f"Bearer {LLAMACPP_API_KEY}"
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{LLAMACPP_URL}/models", headers=headers, timeout=10
            )
            response.raise_for_status()
            data = response.json()
            return [
                {
                    "name": f"llamacpp/{m['id']}",
                    "size": None,
                    "provider": "llamacpp",
                    "is_free": True,
                }
                for m in data.get("data", [])
            ]
    except Exception as e:
        logger.error(f"Failed to get llama.cpp models: {e}")
        return []


def _is_free_model(model_name: str, provider: str) -> bool:
    """Determine if a model is free based on name patterns."""
    if provider == "ollama":
        return True
    if provider == "lmstudio":
        return True
    if provider == "llamacpp":
        return True
    if provider == "openrouter":
        return ":free" in model_name
    if provider == "opencode":
        return "-free" in model_name or "free" in model_name.lower()
    return False


async def _get_openrouter_models() -> list[dict[str, Any]]:
    """Get list of OpenRouter models from API — async to avoid blocking event loop (closes CONS-013 / issue #59)."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://openrouter.ai/api/v1/models",
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()
            models = []
            for m in data.get("data", []):
                model_id = m.get("id", "")
                pricing = m.get("pricing", {})
                name = m.get("name", "") or ""
                description = m.get("description", "") or ""

                prompt_price = float(pricing.get("prompt", "0") or 0)

                is_free = (
                    prompt_price == 0
                    or ":free" in model_id
                    or "free" in name.lower()
                    or "free" in description.lower()
                )

                models.append(
                    {
                        "name": model_id,
                        "size": None,
                        "provider": "openrouter",
                        "is_free": is_free,
                    }
                )
            return models
    except Exception as e:
        logger.error(f"Failed to get OpenRouter models: {e}")
        return []


def _get_opencode_models() -> list[dict[str, Any]]:
    """Get list of OpenCode models."""
    return [
        {
            "name": m,
            "size": None,
            "provider": "opencode",
            "is_free": _is_free_model(m, "opencode"),
        }
        for m in PROVIDER_MODELS["opencode"]
    ]


def get_provider_for_model(model: str) -> str:
    """Determine provider based on model name."""
    if "/" in model:
        # Models with namespace (e.g., openai/gpt-4, qwen/qwen3-14b)
        provider_prefix = model.split("/")[0]
        if provider_prefix in PROVIDERS:
            return provider_prefix
    # Default to ollama for bare model names
    return "ollama"


async def generate(
    model: str,
    prompt: str,
    system: str | None = None,
    timeout: int = 120,
    options: dict[str, Any] | None = None,
) -> str:
    """Generate text using the appropriate provider."""
    provider = get_provider_for_model(model)

    if provider == "ollama":
        return await _generate_ollama(model, prompt, system, timeout, options)
    elif provider == "openrouter":
        return await _generate_openrouter(model, prompt, system, timeout, options)
    elif provider == "opencode":
        return await _generate_opencode(model, prompt, system, timeout, options)
    elif provider == "lmstudio":
        return await _generate_lmstudio(model, prompt, system, timeout, options)
    elif provider == "llamacpp":
        return await _generate_llamacpp(model, prompt, system, timeout, options)
    else:
        raise ValueError(f"Unknown provider: {provider}")


async def _generate_ollama(
    model: str,
    prompt: str,
    system: str | None,
    timeout: int,
    options: dict[str, Any] | None,
) -> str:
    """Generate text using Ollama."""
    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": False,
    }
    if system:
        payload["system"] = system
    if options:
        payload["options"] = options

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{OLLAMA_URL}/api/generate",
                json=payload,
                timeout=timeout,
            )
            response.raise_for_status()
            data = response.json()
            logger.info(
                "llm_tokens",
                extra={
                    "prompt_tokens": data.get("prompt_eval_count"),
                    "completion_tokens": data.get("eval_count"),
                    "model": model,
                },
            )
            return data.get("response", "")
    except httpx.TimeoutException:
        logger.error(f"Ollama request timed out after {timeout}s")
        raise LLMTimeoutError("ollama", timeout)
    except httpx.ConnectError as e:
        logger.error(f"Ollama connection failed: {e}")
        raise LLMConnectionError("ollama", str(e))
    except Exception as e:
        logger.error(f"Ollama request failed: {e}")
        raise


async def _generate_openrouter(
    model: str,
    prompt: str,
    system: str | None,
    timeout: int,
    options: dict[str, Any] | None,
) -> str:
    """Generate text using OpenRouter."""
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY not configured")

    payload: dict[str, Any] = {
        "model": model,
        "messages": [],
    }
    if system:
        payload["messages"].append({"role": "system", "content": system})
    payload["messages"].append({"role": "user", "content": prompt})

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{PROVIDERS['openrouter']['base_url']}/chat/completions",
                json=payload,
                headers=headers,
                timeout=timeout,
            )
            if response.status_code == 429:
                retry_after_str = response.headers.get("retry-after", "")
                retry_after = (
                    int(retry_after_str) if retry_after_str.isdigit() else None
                )
                raise LLMRateLimitError("openrouter", retry_after)
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "")
    except LLMRateLimitError:
        raise
    except httpx.TimeoutException:
        logger.error(f"OpenRouter request timed out after {timeout}s")
        raise LLMTimeoutError("openrouter", timeout)
    except httpx.ConnectError as e:
        logger.error(f"OpenRouter connection failed: {e}")
        raise LLMConnectionError("openrouter", str(e))
    except Exception as e:
        logger.error(f"OpenRouter request failed: {e}")
        raise


async def _generate_opencode(
    model: str,
    prompt: str,
    system: str | None,
    timeout: int,
    options: dict[str, Any] | None,
) -> str:
    """Generate text using OpenCode."""
    if not OPENCODE_API_KEY:
        raise ValueError("OPENCODE_API_KEY not configured")

    payload: dict[str, Any] = {
        "model": model,
        "messages": [],
    }
    if system:
        payload["messages"].append({"role": "system", "content": system})
    payload["messages"].append({"role": "user", "content": prompt})

    headers = {
        "Authorization": f"Bearer {OPENCODE_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{PROVIDERS['opencode']['base_url']}/chat/completions",
                json=payload,
                headers=headers,
                timeout=timeout,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "")
    except httpx.TimeoutException:
        logger.error(f"OpenCode request timed out after {timeout}s")
        raise LLMTimeoutError("opencode", timeout)
    except httpx.ConnectError as e:
        logger.error(f"OpenCode connection failed: {e}")
        raise LLMConnectionError("opencode", str(e))
    except Exception as e:
        logger.error(f"OpenCode request failed: {e}")
        raise


async def _generate_lmstudio(
    model: str,
    prompt: str,
    system: str | None,
    timeout: int,
    options: dict[str, Any] | None,
) -> str:
    """Generate text using LM Studio."""
    model_id = model.removeprefix("lmstudio/")
    payload: dict[str, Any] = {
        "model": model_id,
        "messages": [],
    }
    if system:
        payload["messages"].append({"role": "system", "content": system})
    payload["messages"].append({"role": "user", "content": prompt})

    headers = {"Content-Type": "application/json"}
    if LMSTUDIO_API_KEY:
        headers["Authorization"] = f"Bearer {LMSTUDIO_API_KEY}"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{LMSTUDIO_URL}/chat/completions",
                json=payload,
                headers=headers,
                timeout=timeout,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "")
    except httpx.TimeoutException:
        logger.error(f"LM Studio request timed out after {timeout}s")
        raise LLMTimeoutError("lmstudio", timeout)
    except httpx.ConnectError as e:
        logger.error(f"LM Studio connection failed: {e}")
        raise LLMConnectionError("lmstudio", str(e))
    except Exception as e:
        logger.error(f"LM Studio request failed: {e}")
        raise


async def _generate_llamacpp(
    model: str,
    prompt: str,
    system: str | None,
    timeout: int,
    options: dict[str, Any] | None,
) -> str:
    """Generate text using llama.cpp server."""
    model_id = model.removeprefix("llamacpp/")
    payload: dict[str, Any] = {
        "model": model_id,
        "messages": [],
    }
    if system:
        payload["messages"].append({"role": "system", "content": system})
    payload["messages"].append({"role": "user", "content": prompt})

    headers = {"Content-Type": "application/json"}
    if LLAMACPP_API_KEY:
        headers["Authorization"] = f"Bearer {LLAMACPP_API_KEY}"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{LLAMACPP_URL}/chat/completions",
                json=payload,
                headers=headers,
                timeout=timeout,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "")
    except httpx.TimeoutException:
        logger.error(f"llama.cpp request timed out after {timeout}s")
        raise LLMTimeoutError("llamacpp", timeout)
    except httpx.ConnectError as e:
        logger.error(f"llama.cpp connection failed: {e}")
        raise LLMConnectionError("llamacpp", str(e))
    except Exception as e:
        logger.error(f"llama.cpp request failed: {e}")
        raise


# Legacy functions for backwards compatibility
async def get_available_models_legacy() -> list[dict[str, Any]]:
    """Legacy: Get list of available Ollama models."""
    return await get_available_models("ollama")


async def generate_legacy(
    model: str,
    prompt: str,
    system: str | None = None,
    timeout: int = 120,
    options: dict[str, Any] | None = None,
) -> str:
    """Legacy: Generate text using Ollama."""
    return await generate(model, prompt, system, timeout, options)
