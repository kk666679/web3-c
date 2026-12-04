from __future__ import annotations

import logging
from typing import Any

from fastmcp import FastMCP

from mcp_server.config import settings
from mcp_server.prompts.web3_prompts import register_prompts
from mcp_server.registry import registry
from mcp_server.resources.web3_resources import register_resources
from mcp_server.tools import blob as blob_tools
from mcp_server.tools import embed as embed_tools
from mcp_server.tools import llm as llm_tools
from mcp_server.tools import vector as vector_tools
from mcp_server.tools.web3_tools import register_tools as register_web3_tools

log = logging.getLogger(__name__)


def _enabled(name: str) -> bool:
    try:
        gate = registry.get(name)
    except Exception:
        return False
    return gate.status == "pass"


def _register_data_tools(mcp: FastMCP) -> None:
    # LLM/embedding tools
    if _enabled("chat_completion"):
        @mcp.tool
        async def chat_completion(
            messages: list[dict[str, str]],
            model: str = "Qwen/Qwen2.5-Coder-32B-Instruct",
            temperature: float = 0.7,
            max_tokens: int | None = None,
            system_prompt: str | None = None,
        ) -> dict[str, Any]:
            """Chat completion via configured Web3Coders LLM backend (fallback-aware)."""
            return await llm_tools.chat_completion(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                system_prompt=system_prompt,
            )

    if _enabled("stream_completion"):
        @mcp.tool
        async def stream_completion(
            messages: list[dict[str, str]],
            model: str = "Qwen/Qwen2.5-Coder-32B-Instruct",
            temperature: float = 0.7,
            system_prompt: str | None = None,
        ) -> dict[str, Any]:
            """Streaming completion buffered into one MCP response."""
            return await llm_tools.stream_completion(
                messages=messages,
                model=model,
                temperature=temperature,
                system_prompt=system_prompt,
            )

    if _enabled("embed_text"):
        @mcp.tool
        async def embed_text(text: str, model: str = "local-hash-64", dim: int = 64) -> dict[str, Any]:
            """Create a deterministic local embedding for text."""
            return await llm_tools.embed_text(text=text, model=model, dim=dim)

    if _enabled("embed_batch"):
        @mcp.tool
        async def embed_batch(texts: list[str], model: str = "local-hash-64", dim: int = 64) -> dict[str, Any]:
            """Create deterministic local embeddings for a batch of texts."""
            return await embed_tools.embed_batch(texts=texts, model=model, dim=dim)

    # Blob/data tools
    if _enabled("blob_upload"):
        @mcp.tool
        async def blob_upload(
            data_b64: str,
            key: str | None = None,
            content_type: str = "application/octet-stream",
            area: str = "uploads",
        ) -> dict[str, Any]:
            """Upload base64 bytes into data/<area> (runtime local storage)."""
            return await blob_tools.blob_upload(data_b64=data_b64, key=key, content_type=content_type, area=area)

    if _enabled("blob_download"):
        @mcp.tool
        async def blob_download(key: str) -> dict[str, Any]:
            """Download a file from data/ as base64."""
            return await blob_tools.blob_download(key=key)

    if _enabled("blob_presign"):
        @mcp.tool
        async def blob_presign(key: str, expires_in: int = 3600, method: str = "GET") -> dict[str, Any]:
            """Create a local pseudo-presigned URL for a data file."""
            return await blob_tools.blob_presign(key=key, expires_in=expires_in, method=method)

    if _enabled("list_data_files"):
        @mcp.tool
        async def list_data_files(prefix: str = "", limit: int = 100) -> dict[str, Any]:
            """List files stored under the runtime data directory."""
            return await blob_tools.list_data_files(prefix=prefix, limit=limit)

    # Vector tools
    if _enabled("vector_upsert"):
        @mcp.tool
        async def vector_upsert(id: str, vector: list[float], metadata: dict[str, Any] | None = None) -> dict[str, Any]:
            """Upsert a vector into the in-memory/local vector backend."""
            return await vector_tools.vector_upsert(id=id, vector=vector, metadata=metadata)

    if _enabled("vector_query"):
        @mcp.tool
        async def vector_query(vector: list[float], top_k: int = 5) -> dict[str, Any]:
            """Query nearest vectors by cosine similarity."""
            return await vector_tools.vector_query(vector=vector, top_k=top_k)

    if _enabled("vector_delete"):
        @mcp.tool
        async def vector_delete(id: str) -> dict[str, Any]:
            """Delete a vector by id."""
            return await vector_tools.vector_delete(id=id)


def build_mcp_server() -> FastMCP:
    mcp = FastMCP(
        "Web3Coders MCP",
        instructions=(
            "Web3Coders MCP exposes Solidity/Web3 tooling, Shariah-aware checks, "
            "dataset resources, and local runtime data/vector tools. Outputs are "
            "technical references only and not Shariah rulings/fatwas."
        ),
    )
    register_web3_tools(mcp)
    _register_data_tools(mcp)
    register_resources(mcp)
    register_prompts(mcp)
    log.info("MCP server built with data_dir=%s", settings.data_dir)
    return mcp


mcp = build_mcp_server()
mcp_app = mcp.http_app(path="/")
