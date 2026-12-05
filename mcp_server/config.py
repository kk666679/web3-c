"""MCP server configuration and data paths.

Backed by the central Web3Coders settings; keeps MCP-specific helpers.
"""

from __future__ import annotations

import os

from dataclasses import dataclass
from pathlib import Path

from config import settings as app_settings

BASE_DIR = app_settings.base_dir
DATA_DIR = app_settings.data_dir
DATASET_DIR = app_settings.dataset_dir
DOMAIN_URL = app_settings.domain_url
MCP_PATH = app_settings.mcp_path

DATA_SUBDIRS = ("raw", "processed", "uploads", "embeddings", "cache", "blobs")


def ensure_data_dirs(base: Path = DATA_DIR) -> dict[str, Path]:
    """Create data subdirectories (git-ignored runtime storage).

    On read-only/serverless filesystems (e.g. Vercel), falls back to /tmp.
    """
    try:
        base.mkdir(parents=True, exist_ok=True)
        probe = base / ".writetest"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
    except OSError:
        base = Path(os.getenv("TMPDIR", "/tmp")) / "web3coders-data"
        base.mkdir(parents=True, exist_ok=True)

    paths: dict[str, Path] = {"base": base}
    for name in DATA_SUBDIRS:
        path = base / name
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        paths[name] = path
    return paths


@dataclass(frozen=True)
class MCPSettings:
    base_dir: Path = BASE_DIR
    data_dir: Path = DATA_DIR
    dataset_dir: Path = DATASET_DIR
    domain_url: str = DOMAIN_URL
    mcp_path: str = MCP_PATH
    data_subdirs: tuple[str, ...] = DATA_SUBDIRS
    blob_provider: str = app_settings.blob_provider
    s3_bucket: str = app_settings.s3_bucket
    s3_region: str = app_settings.s3_region
    s3_endpoint_url: str = app_settings.s3_endpoint_url
    s3_prefix: str = app_settings.s3_prefix
    aws_access_key_id: str = app_settings.aws_access_key_id
    aws_secret_access_key: str = app_settings.aws_secret_access_key
    aws_session_token: str = app_settings.aws_session_token

    @property
    def data_paths(self) -> dict[str, Path]:
        return {name: self.data_dir / name for name in self.data_subdirs} | {"base": self.data_dir}

    @property
    def mcp_url(self) -> str:
        return f"{self.domain_url}{self.mcp_path}"


settings = MCPSettings()
try:
    _actual = ensure_data_dirs(settings.data_dir)
    # If ensure_data_dirs fell back (e.g. serverless), align settings.data_dir
    if _actual.get("base") and _actual["base"] != settings.data_dir:
        object.__setattr__(settings, "data_dir", _actual["base"])
except OSError:
    pass
