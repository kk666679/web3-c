from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import aiofiles
import aiofiles.os

from mcp_server.config import settings


def _roots() -> list[Path]:
    roots = [settings.dataset_dir]
    data_processed = settings.data_dir / "processed"
    data_raw = settings.data_dir / "raw"
    if data_processed.exists():
        roots.append(data_processed)
    if data_raw.exists():
        roots.append(data_raw)
    return roots


async def _read_text(path: Path) -> str:
    async with aiofiles.open(path, "r", encoding="utf-8", errors="ignore") as f:
        return await f.read()


def _safe_rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except Exception:
        return str(path).replace("\\", "/")


def _candidate_files() -> list[Path]:
    candidate_files: list[Path] = []
    for base in _roots():
        if base.name == "Web3-Dataset":
            for sub in ("metadata", "source_contracts"):
                p = base / sub
                if p.exists():
                    candidate_files.extend(p.rglob("*.json"))
                    candidate_files.extend(p.rglob("*.sol"))
        else:
            candidate_files.extend(base.rglob("*.json"))
            candidate_files.extend(base.rglob("*.sol"))
            candidate_files.extend(base.rglob("*.md"))
    # de-dupe while preserving order
    seen: set[str] = set()
    deduped: list[Path] = []
    for p in candidate_files:
        k = str(p.resolve()).lower()
        if k in seen:
            continue
        seen.add(k)
        deduped.append(p)
    return deduped


async def search_contract_dataset_async(query: str, limit: int = 10) -> dict[str, Any]:
    q = (query or "").strip().lower()
    limit = max(1, min(int(limit or 10), 25))
    root = settings.dataset_dir
    matches: list[dict[str, Any]] = []
    if not q or not root.exists():
        return {"query": query, "count": 0, "matches": matches, "dataset_available": root.exists()}

    sem = asyncio.Semaphore(32)

    async def _scan(path: Path) -> dict[str, Any] | None:
        async with sem:
            try:
                text = await _read_text(path)
            except Exception:
                return None
        if q not in text.lower() and q not in path.name.lower():
            return None
        item: dict[str, Any] = {"path": _safe_rel(path, root), "name": path.name}
        if path.suffix == ".json":
            try:
                obj = json.loads(text)
                if isinstance(obj, dict):
                    for key in ("name", "title", "description", "category", "tags", "license"):
                        if key in obj:
                            item[key] = obj[key]
            except Exception:
                pass
        else:
            item["preview"] = "\n".join(text.splitlines()[:8])
        return item

    results = await asyncio.gather(*(_scan(p) for p in _candidate_files()))
    for item in results:
        if item is None:
            continue
        matches.append(item)
        if len(matches) >= limit:
            break

    return {"query": query, "count": len(matches), "matches": matches, "dataset_available": True}


def search_contract_dataset(query: str, limit: int = 10) -> dict[str, Any]:
    """Sync wrapper (safe when not inside a running event loop)."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(search_contract_dataset_async(query=query, limit=limit))
    # Fallback for rare sync call inside running loop: lightweight sync scan.
    q = (query or "").strip().lower()
    limit = max(1, min(int(limit or 10), 25))
    root = settings.dataset_dir
    matches: list[dict[str, Any]] = []
    if not q or not root.exists():
        return {"query": query, "count": 0, "matches": matches, "dataset_available": root.exists()}
    for path in _candidate_files():
        if len(matches) >= limit:
            break
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        if q not in text.lower() and q not in path.name.lower():
            continue
        item: dict[str, Any] = {"path": _safe_rel(path, root), "name": path.name}
        if path.suffix == ".json":
            try:
                obj = json.loads(text)
                if isinstance(obj, dict):
                    for key in ("name", "title", "description", "category", "tags", "license"):
                        if key in obj:
                            item[key] = obj[key]
            except Exception:
                pass
        else:
            item["preview"] = "\n".join(text.splitlines()[:8])
        matches.append(item)
    return {"query": query, "count": len(matches), "matches": matches, "dataset_available": True}


async def get_dataset_contract_async(contract_id: str) -> dict[str, Any]:
    safe = (contract_id or "").replace("\\", "/").lstrip("/")
    if not safe:
        return {"error": "invalid_path"}

    candidate: Path | None = None
    for root in _roots():
        for base in (root, root / "source_contracts", root / "metadata"):
            c = (base / safe).resolve()
            if root.resolve() not in c.parents and c != root.resolve():
                continue
            if c.exists() and c.is_file():
                candidate = c
                break
        if candidate:
            break

    if not candidate:
        return {"error": "not_found", "contract_id": contract_id}

    try:
        path = str(candidate.relative_to(settings.base_dir)).replace("\\", "/")
    except Exception:
        path = str(candidate).replace("\\", "/")
    try:
        text = await _read_text(candidate)
    except Exception:
        return {"error": "read_failed", "contract_id": contract_id}
    return {
        "contract_id": contract_id,
        "path": path,
        "content": text[:20000],
        "truncated": len(text) > 20000,
    }


def get_dataset_contract(contract_id: str) -> dict[str, Any]:
    """Sync wrapper (safe when not inside a running event loop)."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(get_dataset_contract_async(contract_id))
    safe = (contract_id or "").replace("\\", "/").lstrip("/")
    if not safe:
        return {"error": "invalid_path"}
    candidate: Path | None = None
    for root in _roots():
        for base in (root, root / "source_contracts", root / "metadata"):
            c = (base / safe).resolve()
            if root.resolve() not in c.parents and c != root.resolve():
                continue
            if c.exists() and c.is_file():
                candidate = c
                break
        if candidate:
            break
    if not candidate:
        return {"error": "not_found", "contract_id": contract_id}
    try:
        path = str(candidate.relative_to(settings.base_dir)).replace("\\", "/")
    except Exception:
        path = str(candidate).replace("\\", "/")
    try:
        text = candidate.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return {"error": "read_failed", "contract_id": contract_id}
    return {"contract_id": contract_id, "path": path, "content": text[:20000], "truncated": len(text) > 20000}
