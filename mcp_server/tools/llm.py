"""LLM-backed MCP tools.

Uses Web3Coders llm_service for chat completions when configured, with a
deterministic local stub fallback. Embeddings are deterministic/local by
default so they work without external vector-model dependencies.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any, Protocol

from llm_service import MODEL_ID, WEB3_CODER_SYSTEM_PROMPT, stream_chat

# ---------------------------------------------------------------------------
# Backend protocol + default implementation
# ---------------------------------------------------------------------------


class LLMBackend(Protocol):
    async def chat(self, messages: list[dict[str, str]], **opts: Any) -> str: ...
    async def stream(self, messages: list[dict[str, str]], **opts: Any) -> AsyncIterator[str]: ...
    async def embed(self, texts: list[str], **opts: Any) -> list[list[float]]: ...


def _normalize_messages(messages: list[dict[str, str]]) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    for msg in messages or []:
        role = str(msg.get("role", "user"))
        if role not in {"user", "assistant", "system"}:
            role = "user"
        content = str(msg.get("content", ""))
        normalized.append({"role": role, "content": content})
    return normalized


def _hash_embedding(text: str, dim: int = 64) -> list[float]:
    dim = max(8, min(int(dim or 64), 512))
    digest = hashlib.sha256(text.encode("utf-8", errors="ignore")).digest()
    # Expand digest deterministically.
    buf = (digest * ((dim // len(digest)) + 1))[:dim]
    vec = [((b / 255.0) * 2.0) - 1.0 for b in buf]
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


@dataclass
class Web3CodersBackend:
    """Backend that reuses the app's configured llm_service."""

    async def chat(self, messages: list[dict[str, str]], **opts: Any) -> str:
        msgs = _normalize_messages(messages)
        system_prompt = str(opts.get("system_prompt") or WEB3_CODER_SYSTEM_PROMPT)
        parts: list[str] = []
        async for delta in stream_chat(msgs, system_prompt=system_prompt):
            if delta:
                parts.append(delta)
        return "".join(parts).strip()

    async def stream(self, messages: list[dict[str, str]], **opts: Any) -> AsyncIterator[str]:
        msgs = _normalize_messages(messages)
        system_prompt = str(opts.get("system_prompt") or WEB3_CODER_SYSTEM_PROMPT)
        async for delta in stream_chat(msgs, system_prompt=system_prompt):
            if delta:
                yield delta

    async def embed(self, texts: list[str], **opts: Any) -> list[list[float]]:
        dim = int(opts.get("dim") or 64)
        return [_hash_embedding(t, dim=dim) for t in texts]


_BACKEND: LLMBackend = Web3CodersBackend()


def configure_backend(backend: LLMBackend) -> None:
    """Install a real backend (e.g. OpenAI, Azure OpenAI, Ollama)."""
    global _BACKEND
    _BACKEND = backend


def set_backend(backend: LLMBackend) -> None:  # alias used by tests
    configure_backend(backend)


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


async def chat_completion(
    messages: list[dict[str, str]],
    *,
    model: str = MODEL_ID,
    temperature: float = 0.7,
    max_tokens: int | None = None,
    system_prompt: str | None = None,
    **opts: Any,
) -> dict[str, Any]:
    """Single-turn or multi-turn buffered chat completion."""
    if not messages:
        return {"ok": False, "error": "messages must be non-empty"}
    try:
        content = await _BACKEND.chat(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            system_prompt=system_prompt or WEB3_CODER_SYSTEM_PROMPT,
            **opts,
        )
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}
    return {"ok": True, "model": model, "content": content}


async def stream_completion(
    messages: list[dict[str, str]],
    *,
    model: str = MODEL_ID,
    temperature: float = 0.7,
    system_prompt: str | None = None,
    **opts: Any,
) -> dict[str, Any]:
    """Streaming completion, buffered into a single result.

    Note: MCP stdio transport is line-delimited, so this tool returns the
    full concatenated stream rather than incremental chunks. Wire this to a
    real streaming transport (see `mcp_server.transport`) if you need tokens
    delivered live.
    """
    if not messages:
        return {"ok": False, "error": "messages must be non-empty"}
    try:
        chunks: list[str] = []
        async for token in _BACKEND.stream(
            messages,
            model=model,
            temperature=temperature,
            system_prompt=system_prompt or WEB3_CODER_SYSTEM_PROMPT,
            **opts,
        ):
            chunks.append(token)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}
    return {"ok": True, "model": model, "content": "".join(chunks)}


async def embed_text(
    text: str,
    *,
    model: str = "local-hash-64",
    dim: int = 64,
    **opts: Any,
) -> dict[str, Any]:
    """Embed a single string. Returns one vector."""
    if not isinstance(text, str) or not text:
        return {"ok": False, "error": "text must be a non-empty string"}
    try:
        vectors = await _BACKEND.embed([text], model=model, dim=dim, **opts)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}
    vector = vectors[0] if vectors else []
    return {"ok": True, "model": model, "dim": len(vector), "embedding": vector}
