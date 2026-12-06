from __future__ import annotations

from typing import Any

from .provider import _model_for, ai_sdk_available, ai_sdk_model_id


def _require_ai():
    if not ai_sdk_available():
        raise RuntimeError("Vercel AI SDK ('ai' package) is not installed")
    import ai  # type: ignore

    return ai


def studio_component_catalog_tool():
    ai = _require_ai()

    @ai.tool
    async def studio_component_catalog() -> str:
        """List available Web3Coders Studio AI Elements component names."""
        from app import _ui_component_catalog

        catalog = _ui_component_catalog()
        names = [c.get("name", "") for c in catalog.get("components", [])]
        return ", ".join([n for n in names if n])

    return studio_component_catalog


def studio_runtime_status_tool():
    ai = _require_ai()

    @ai.tool
    async def studio_runtime_status() -> dict[str, Any]:
        """Return safe runtime status for the Web3Coders studio (no secrets)."""
        from app import FEATURE_FLAGS, MCP_PATH
        from config import settings
        from .provider import get_ai_gateway_status

        return {
            "mcp_path": MCP_PATH,
            "features": {k: bool(v) for k, v in FEATURE_FLAGS.items()},
            "llm_configured": bool(settings.llm_configured),
            "ai_gateway": get_ai_gateway_status(),
        }

    return studio_runtime_status


def build_studio_agent():
    """Create a controlled agent with read-only studio tools."""
    ai = _require_ai()
    return ai.Agent(tools=[studio_component_catalog_tool(), studio_runtime_status_tool()])


async def run_studio_agent(prompt: str, *, model_id: str | None = None) -> str:
    """Run the studio agent and return final text output."""
    ai = _require_ai()
    model = _model_for(model_id or ai_sdk_model_id())
    agent = build_studio_agent()
    messages = [ai.user_message(prompt)]
    async with agent.run(model, messages) as stream:
        async for _event in stream:
            pass
    text = getattr(stream, "text", None)
    if isinstance(text, str) and text.strip():
        return text
    out = getattr(stream, "output", None)
    if isinstance(out, str):
        return out
    msg = getattr(stream, "message", None)
    msg_text = getattr(msg, "text", None) if msg is not None else None
    return str(msg_text or "")
