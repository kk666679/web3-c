"""Vector store tools: upsert, query, delete.

Default backend is in-memory. A JSON-file backend is available for local
persistence under data/embeddings/ (no external DB dependency required).
"""

from __future__ import annotations

import asyncio
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import aiofiles

from mcp_server.config import settings


class VectorBackend(Protocol):
    async def upsert(self, id: str, vector: list[float], metadata: dict[str, Any]) -> None: ...
    async def search(self, vector: list[float], top_k: int) -> list[dict[str, Any]]: ...
    async def delete(self, id: str) -> bool: ...


@dataclass
class InMemoryBackend:
    entries: dict[str, dict[str, Any]] = field(default_factory=dict)

    async def upsert(self, id: str, vector: list[float], metadata: dict[str, Any]) -> None:
        self.entries[id] = {"id": id, "vector": vector, "metadata": metadata}

    async def search(self, vector: list[float], top_k: int) -> list[dict[str, Any]]:
        scored = []
        for entry in self.entries.values():
            score = _cosine(vector, entry["vector"])
            scored.append({**entry, "score": score})
        scored.sort(key=lambda r: r["score"], reverse=True)
        return scored[:top_k]

    async def delete(self, id: str) -> bool:
        return self.entries.pop(id, None) is not None


@dataclass
class JsonFileBackend(InMemoryBackend):
    path: Path = field(default_factory=lambda: settings.data_dir / "embeddings" / "vectors.json")
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False, repr=False)

    def __post_init__(self) -> None:
        self.path = Path(self.path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._load_sync()

    def _load_sync(self) -> None:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self.entries = {k: v for k, v in data.items() if isinstance(v, dict)}
            except Exception:
                self.entries = {}

    async def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.entries, ensure_ascii=False)
        async with self._lock:
            async with aiofiles.open(self.path, "w", encoding="utf-8") as f:
                await f.write(payload)

    async def upsert(self, id: str, vector: list[float], metadata: dict[str, Any]) -> None:
        await super().upsert(id, vector, metadata)
        await self._save()

    async def delete(self, id: str) -> bool:
        removed = await super().delete(id)
        if removed:
            await self._save()
        return removed


_BACKEND: VectorBackend = InMemoryBackend()


def configure_backend(backend: VectorBackend) -> None:
    global _BACKEND
    _BACKEND = backend


def use_json_file_backend(path: str | Path | None = None) -> JsonFileBackend:
    backend = JsonFileBackend(Path(path) if path else settings.data_dir / "embeddings" / "vectors.json")
    configure_backend(backend)
    return backend


def _cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


async def vector_upsert(
    id: str,
    vector: list[float],
    *,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Insert or overwrite a vector by id. Mutating."""
    if not id:
        return {"ok": False, "error": "id is required"}
    if not isinstance(vector, list) or not vector:
        return {"ok": False, "error": "vector must be a non-empty list"}
    if not all(isinstance(x, (int, float)) for x in vector):
        return {"ok": False, "error": "vector must contain only numbers"}
    try:
        await _BACKEND.upsert(id, [float(x) for x in vector], metadata or {})
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}
    return {"ok": True, "id": id, "dim": len(vector)}


async def vector_query(
    vector: list[float],
    *,
    top_k: int = 5,
) -> dict[str, Any]:
    """Nearest-neighbour search by cosine similarity. Read-only."""
    if not isinstance(vector, list) or not vector:
        return {"ok": False, "error": "vector must be a non-empty list"}
    if not all(isinstance(x, (int, float)) for x in vector):
        return {"ok": False, "error": "vector must contain only numbers"}
    if not 1 <= top_k <= 100:
        return {"ok": False, "error": "top_k must be in [1, 100]"}
    try:
        hits = await _BACKEND.search([float(x) for x in vector], top_k)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}
    return {"ok": True, "count": len(hits), "results": hits}


async def vector_delete(id: str) -> dict[str, Any]:
    """Delete a vector by id. Mutating."""
    if not id:
        return {"ok": False, "error": "id is required"}
    try:
        removed = await _BACKEND.delete(id)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}
    return {"ok": True, "id": id, "deleted": bool(removed)}
