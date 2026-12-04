"""Blob/data tools backed by local filesystem (aiofiles) or S3 (aioboto3).

`blob_upload` and `blob_download` carry `audit_target` in `GATE_MATRIX`, so
every successful call is expected to emit an audit record. Hook `configure_audit`
to your audit sink; the default is a no-op.
"""

from __future__ import annotations

import base64
import hashlib
import inspect
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import aiofiles
import aiofiles.os

from mcp_server.config import ensure_data_dirs, settings

# ---------------------------------------------------------------------------
# Backend protocol + implementations
# ---------------------------------------------------------------------------


class BlobBackend(Protocol):
    async def put(self, key: str, data: bytes, *, content_type: str) -> dict[str, Any]: ...
    async def get(self, key: str) -> bytes: ...
    async def presign(self, key: str, *, expires_in: int, method: str) -> str: ...
    async def list(self, prefix: str = "", limit: int = 100) -> list[dict[str, Any]]: ...


@dataclass
class LocalFileBackend:
    """Async local filesystem backend using aiofiles."""

    root: Path = field(default_factory=lambda: settings.data_dir)
    dirs: dict[str, Path] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.root = Path(self.root).resolve()
        if not self.dirs:
            self.dirs = ensure_data_dirs(self.root)

    def _resolve(self, key: str) -> Path:
        safe = (key or "").replace("\\", "/").lstrip("/")
        candidate = (self.root / safe).resolve()
        if self.root != candidate and self.root not in candidate.parents:
            raise ValueError("invalid_key")
        return candidate

    async def put(self, key: str, data: bytes, *, content_type: str) -> dict[str, Any]:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(path, "wb") as f:
            await f.write(data)
        return {
            "key": str(path.relative_to(self.root)).replace("\\", "/"),
            "size": len(data),
            "content_type": content_type,
        }

    async def get(self, key: str) -> bytes:
        path = self._resolve(key)
        if not path.exists() or not path.is_file():
            raise KeyError(key)
        async with aiofiles.open(path, "rb") as f:
            return await f.read()

    async def presign(self, key: str, *, expires_in: int, method: str) -> str:
        path = self._resolve(key)
        if method.upper() == "GET" and (not path.exists() or not path.is_file()):
            raise KeyError(key)
        rel = str(path.relative_to(self.root)).replace("\\", "/")
        expires_at = int(time.time()) + expires_in
        return f"local://{method.lower()}/{rel}?expires={expires_at}"

    async def list(self, prefix: str = "", limit: int = 100) -> list[dict[str, Any]]:
        prefix = (prefix or "").replace("\\", "/").lstrip("/")
        base = self._resolve(prefix) if prefix else self.root
        if not base.exists():
            return []
        files = [base] if base.is_file() else [p for p in base.rglob("*") if p.is_file()]
        items: list[dict[str, Any]] = []
        for path in sorted(files)[: max(1, min(limit, 500))]:
            rel = str(path.relative_to(self.root)).replace("\\", "/")
            try:
                stat = await aiofiles.os.stat(path)
            except OSError:
                stat = path.stat()
            items.append({"key": rel, "size": stat.st_size, "modified": int(stat.st_mtime)})
        return items


@dataclass
class S3BlobBackend:
    """Async S3-compatible backend using aioboto3."""

    bucket: str
    region: str = "us-east-1"
    endpoint_url: str | None = None
    key_prefix: str = ""
    access_key_id: str | None = None
    secret_access_key: str | None = None
    session_token: str | None = None

    def _session(self):
        import aioboto3  # lazy import: local mode does not require S3 deps at runtime

        return aioboto3.Session(
            aws_access_key_id=self.access_key_id or None,
            aws_secret_access_key=self.secret_access_key or None,
            aws_session_token=self.session_token or None,
            region_name=self.region or None,
        )

    def _client_kwargs(self) -> dict[str, Any]:
        kwargs: dict[str, Any] = {}
        if self.endpoint_url:
            kwargs["endpoint_url"] = self.endpoint_url
        if self.region:
            kwargs["region_name"] = self.region
        return kwargs

    def _full_key(self, key: str) -> str:
        safe = (key or "").replace("\\", "/").lstrip("/")
        if not safe:
            raise ValueError("invalid_key")
        prefix = self.key_prefix.strip("/")
        return f"{prefix}/{safe}" if prefix else safe

    @staticmethod
    def _strip_prefix(full_key: str, prefix: str) -> str:
        key = (full_key or "").replace("\\", "/").lstrip("/")
        pfx = prefix.strip("/")
        if pfx and key.startswith(pfx + "/"):
            return key[len(pfx) + 1 :]
        return key

    async def put(self, key: str, data: bytes, *, content_type: str) -> dict[str, Any]:
        full_key = self._full_key(key)
        async with self._session().client("s3", **self._client_kwargs()) as s3:
            await s3.put_object(
                Bucket=self.bucket,
                Key=full_key,
                Body=data,
                ContentType=content_type or "application/octet-stream",
            )
        return {
            "key": self._strip_prefix(full_key, self.key_prefix),
            "size": len(data),
            "content_type": content_type or "application/octet-stream",
            "bucket": self.bucket,
        }

    async def get(self, key: str) -> bytes:
        full_key = self._full_key(key)
        async with self._session().client("s3", **self._client_kwargs()) as s3:
            try:
                resp = await s3.get_object(Bucket=self.bucket, Key=full_key)
            except Exception as exc:  # noqa: BLE001
                code = ""
                if hasattr(exc, "response"):
                    code = str(exc.response.get("Error", {}).get("Code", ""))
                if code in {"NoSuchKey", "404", "NotFound"}:
                    raise KeyError(key) from exc
                raise
            body = resp.get("Body")
            if body is None:
                return b""
            return await body.read()

    async def presign(self, key: str, *, expires_in: int, method: str) -> str:
        full_key = self._full_key(key)
        method_u = method.upper()
        client_method = "put_object" if method_u == "PUT" else "get_object"
        params: dict[str, Any] = {"Bucket": self.bucket, "Key": full_key}
        async with self._session().client("s3", **self._client_kwargs()) as s3:
            if method_u == "GET":
                try:
                    await s3.head_object(Bucket=self.bucket, Key=full_key)
                except Exception as exc:  # noqa: BLE001
                    code = ""
                    if hasattr(exc, "response"):
                        code = str(exc.response.get("Error", {}).get("Code", ""))
                    if code in {"404", "NoSuchKey", "NotFound"}:
                        raise KeyError(key) from exc
                    raise
            return await s3.generate_presigned_url(
                ClientMethod=client_method,
                Params=params,
                ExpiresIn=expires_in,
            )

    async def list(self, prefix: str = "", limit: int = 100) -> list[dict[str, Any]]:
        safe_prefix = (prefix or "").replace("\\", "/").lstrip("/")
        full_prefix = self._full_key(safe_prefix) if safe_prefix else self.key_prefix.strip("/")
        if full_prefix and not full_prefix.endswith("/"):
            # treat as path prefix; S3 list works with plain prefix
            pass
        items: list[dict[str, Any]] = []
        limit = max(1, min(limit, 500))
        async with self._session().client("s3", **self._client_kwargs()) as s3:
            paginator = s3.get_paginator("list_objects_v2")
            kwargs: dict[str, Any] = {"Bucket": self.bucket}
            if full_prefix:
                kwargs["Prefix"] = full_prefix
            async for page in paginator.paginate(**kwargs):
                for obj in page.get("Contents", []):
                    key = self._strip_prefix(str(obj.get("Key", "")), self.key_prefix)
                    if not key:
                        continue
                    modified = obj.get("LastModified")
                    mtime = int(modified.timestamp()) if hasattr(modified, "timestamp") else 0
                    items.append({"key": key, "size": int(obj.get("Size", 0)), "modified": mtime})
                    if len(items) >= limit:
                        return items
        return items


def _backend_from_settings() -> BlobBackend:
    provider = (getattr(settings, "blob_provider", "local") or "local").strip().lower()
    if provider == "s3":
        bucket = (getattr(settings, "s3_bucket", "") or "").strip()
        if not bucket:
            raise ValueError("WEB3CODERS_S3_BUCKET is required when WEB3CODERS_BLOB_PROVIDER=s3")
        return S3BlobBackend(
            bucket=bucket,
            region=getattr(settings, "s3_region", "us-east-1") or "us-east-1",
            endpoint_url=getattr(settings, "s3_endpoint_url", "") or None,
            key_prefix=getattr(settings, "s3_prefix", "") or "",
            access_key_id=getattr(settings, "aws_access_key_id", "") or None,
            secret_access_key=getattr(settings, "aws_secret_access_key", "") or None,
            session_token=getattr(settings, "aws_session_token", "") or None,
        )
    return LocalFileBackend()


_BACKEND: BlobBackend | None = None


def _noop_audit(_record: dict[str, Any]) -> None:
    return None


_AUDIT: Callable[[dict[str, Any]], Any] = _noop_audit


def get_backend() -> BlobBackend:
    global _BACKEND
    if _BACKEND is None:
        _BACKEND = _backend_from_settings()
    return _BACKEND


def configure_backend(backend: BlobBackend | None) -> None:
    global _BACKEND
    _BACKEND = backend


def configure_audit(sink: Callable[[dict[str, Any]], Any]) -> None:
    """Wire the audit sink. Called on every successful mutating op."""
    global _AUDIT
    _AUDIT = sink


async def _emit_audit(record: dict[str, Any]) -> None:
    try:
        result = _AUDIT(record)
        if inspect.isawaitable(result):
            await result
    except Exception:
        # Audit failures must not break storage operations.
        return None


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


async def blob_upload(
    data_b64: str,
    *,
    key: str | None = None,
    content_type: str = "application/octet-stream",
    area: str = "uploads",
) -> dict[str, Any]:
    """Upload base64-encoded bytes into data/<area> or configured blob backend."""
    if area not in settings.data_subdirs:
        return {"ok": False, "error": f"invalid area; allowed={list(settings.data_subdirs)}"}
    try:
        payload = base64.b64decode(data_b64, validate=True)
    except Exception:  # noqa: BLE001
        return {"ok": False, "error": "data_b64 is not valid base64"}

    key = key or f"{area}/{uuid.uuid4().hex}.bin"
    digest = hashlib.sha256(payload).hexdigest()
    try:
        info = await get_backend().put(key, payload, content_type=content_type)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}

    record = {
        "tool": "blob_upload",
        **info,
        "sha256": digest,
        "backend": type(get_backend()).__name__,
    }
    await _emit_audit(record)
    return {"ok": True, **record}


async def blob_download(key: str) -> dict[str, Any]:
    """Download bytes by key. Returns base64-encoded payload."""
    if not key:
        return {"ok": False, "error": "key is required"}
    try:
        payload = await get_backend().get(key)
    except KeyError:
        return {"ok": False, "error": "not_found"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}

    record = {
        "tool": "blob_download",
        "key": key.replace("\\", "/").lstrip("/"),
        "size": len(payload),
        "backend": type(get_backend()).__name__,
    }
    await _emit_audit(record)
    return {
        "ok": True,
        "key": record["key"],
        "size": len(payload),
        "backend": record["backend"],
        "data_b64": base64.b64encode(payload).decode("ascii"),
    }


async def blob_presign(
    key: str,
    *,
    expires_in: int = 3600,
    method: str = "GET",
) -> dict[str, Any]:
    """Generate a time-limited URL for a blob (local pseudo-URL or S3 presigned URL)."""
    if not key:
        return {"ok": False, "error": "key is required"}
    if not 1 <= expires_in <= 604_800:
        return {"ok": False, "error": "expires_in must be in [1, 604800]"}
    method = method.upper()
    if method not in {"GET", "PUT"}:
        return {"ok": False, "error": "method must be GET or PUT"}
    try:
        url = await get_backend().presign(key, expires_in=expires_in, method=method)
    except KeyError:
        return {"ok": False, "error": "not_found"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}
    return {
        "ok": True,
        "key": key.replace("\\", "/").lstrip("/"),
        "method": method,
        "url": url,
        "expires_in": expires_in,
        "backend": type(get_backend()).__name__,
    }


async def list_data_files(prefix: str = "", limit: int = 100) -> dict[str, Any]:
    """List files under data/ (local) or configured blob backend."""
    try:
        items = await get_backend().list(prefix=prefix, limit=limit)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"backend_error: {exc}"}
    return {
        "ok": True,
        "prefix": (prefix or "").replace("\\", "/").lstrip("/"),
        "count": len(items),
        "backend": type(get_backend()).__name__,
        "items": items,
    }
