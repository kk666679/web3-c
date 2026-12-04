"""Batch embedding tool.

Batch path delegates to the same LLM backend used by `embed_text` so the
two tools always produce vectors from the same model family.
"""

from __future__ import annotations

from typing import Any

from mcp_server.tools import llm as _llm

# Cap to prevent a single MCP call from blowing up the process.
MAX_BATCH = 256


async def embed_batch(
    texts: list[str],
    *,
    model: str = "local-hash-64",
    dim: int = 64,
    **opts: Any,
) -> dict[str, Any]:
    """Embed a batch of strings. Returns vectors in input order."""
    if not isinstance(texts, list) or not texts:
        return {"ok": False, "error": "texts must be a non-empty list"}
    if len(texts) > MAX_BATCH:
        return {"ok": False, "error": f"batch too large (max {MAX_BATCH})"}
    if any(not isinstance(t, str) or not t for t in texts):
        return {"ok": False, "error": "all texts must be non-empty strings"}
    try:
        vectors = await _llm._BACKEND.embed(texts, model=model, dim=dim, **opts)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}
    return {
        "ok": True,
        "model": model,
        "count": len(vectors),
        "dim": len(vectors[0]) if vectors else 0,
        "embeddings": vectors,
    }
