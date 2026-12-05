from __future__ import annotations

import json
from typing import Any

from fastmcp import FastMCP

from mcp_server.agents.registry import list_agents as _list_agents
from mcp_server.config import settings
from mcp_server.services.dataset_service import get_dataset_contract_async
from mcp_server.skills.registry import list_skills as _list_skills

PRINCIPLES: dict[str, dict[str, Any]] = {
    "murabaha": {
        "name": "Murabaha",
        "constraints": [
            "Disclose cost basis and profit margin clearly.",
            "Seller must own the asset before sale.",
            "Late penalties must not be retained as revenue; waive or route to charity.",
            "No compounding penalty that increases principal.",
        ],
    },
    "mudarabah": {
        "name": "Mudarabah",
        "constraints": [
            "Profit-sharing ratio fixed at creation.",
            "Capital provider bears financial loss except manager negligence/breach.",
            "Manager does not earn fixed fee on capital.",
        ],
    },
    "musharakah": {
        "name": "Musharakah",
        "constraints": [
            "Record capital contributions per partner.",
            "Profit/loss distribution follows agreed Shariah-compliant terms; losses aligned to capital.",
            "No guaranteed return to any partner.",
        ],
    },
    "ijarah": {
        "name": "Ijarah",
        "constraints": [
            "Lessor owns asset and retains ownership risk.",
            "Rent charged for usufruct only; asset must be specified and usable.",
            "No rent for non-existent or destroyed asset unless contractually handled per Shariah review.",
        ],
    },
}


def register_resources(mcp: FastMCP) -> None:
    @mcp.resource("web3coders://config/runtime")
    def runtime_config() -> str:
        data_paths = {k: str(v) for k, v in settings.data_paths.items()}
        return json.dumps(
            {
                "domain": settings.domain_url,
                "mcp_path": settings.mcp_path,
                "mcp_url": settings.mcp_url,
                "dataset_available": settings.dataset_dir.exists(),
                "data_dir": str(settings.data_dir),
                "data_paths": data_paths,
                "storage": {
                    "blob_provider": settings.blob_provider,
                    "s3_bucket_configured": bool(settings.s3_bucket),
                    "s3_region": settings.s3_region,
                    "s3_endpoint_configured": bool(settings.s3_endpoint_url),
                    "s3_prefix": settings.s3_prefix,
                },
                "features": {
                    "mcp": True,
                    "chat_streaming": True,
                    "shariah_checks": True,
                    "dataset_search": settings.dataset_dir.exists(),
                    "data_storage": True,
                    "embeddings_local": True,
                    "async_file_io": True,
                    "async_s3": settings.blob_provider == "s3",
                },
            },
            indent=2,
        )

    @mcp.resource("web3coders://data/layout")
    def data_layout() -> str:
        return json.dumps(
            {
                "base": str(settings.data_dir),
                "subdirs": list(settings.data_subdirs),
                "paths": {k: str(v) for k, v in settings.data_paths.items()},
                "blob_provider": settings.blob_provider,
                "notes": [
                    "Runtime data is stored locally under data/ by default.",
                    "Set WEB3CODERS_BLOB_PROVIDER=s3 with S3 env vars to use aioboto3-backed blob storage.",
                    "Local file I/O uses aiofiles for non-blocking async access.",
                    "On serverless/read-only filesystems, storage falls back to a temp data directory.",
                ],
            },
            indent=2,
        )

    @mcp.resource("web3coders://agents/catalog")
    def agents_catalog() -> str:
        agents = _list_agents()
        return json.dumps(
            {
                "count": len(agents),
                "agents": agents,
                "usage": "Use list_web3_agents/get_web3_agent/plan_web3_agent_task tools for task-specific planning.",
            },
            indent=2,
        )

    @mcp.resource("web3coders://skills/catalog")
    def skills_catalog() -> str:
        skills = _list_skills()
        return json.dumps(
            {
                "count": len(skills),
                "skills": skills,
                "usage": "Use list_web3_skills/get_web3_skill tools to load a skill checklist/instructions.",
            },
            indent=2,
        )

    @mcp.resource("web3coders://shariah/principles/{primitive}")
    def shariah_principle(primitive: str) -> str:
        key = (primitive or "").strip().lower()
        data = PRINCIPLES.get(key)
        if not data:
            return json.dumps({"error": "unknown_primitive", "available": sorted(PRINCIPLES.keys())}, indent=2)
        data = {
            **data,
            "disclaimer": "Technical reference only; not a fatwa. Qualified Shariah review required before deployment.",
        }
        return json.dumps(data, indent=2)

    @mcp.resource("web3coders://dataset/{contract_id}")
    async def dataset_contract(contract_id: str) -> str:
        return json.dumps(await get_dataset_contract_async(contract_id), indent=2)
