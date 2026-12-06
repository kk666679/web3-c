"""Optional Vercel AI SDK (Python) integration for Web3Coders."""

from .provider import (
    ai_sdk_available,
    ai_sdk_enabled,
    ai_sdk_model_id,
    get_ai_gateway_status,
    stream_ai_chat,
)
try:
    from .structured import generate_structured, ImplementationPlan, ReviewSummary, DeploymentReport
except Exception:  # optional; pydantic/ai may be unavailable in minimal envs
    generate_structured = None  # type: ignore
    ImplementationPlan = None  # type: ignore
    ReviewSummary = None  # type: ignore
    DeploymentReport = None  # type: ignore

try:
    from .agents import build_studio_agent, run_studio_agent
except Exception:
    build_studio_agent = None  # type: ignore
    run_studio_agent = None  # type: ignore

__all__ = [
    "ai_sdk_available",
    "ai_sdk_enabled",
    "ai_sdk_model_id",
    "get_ai_gateway_status",
    "stream_ai_chat",
    "generate_structured",
    "ImplementationPlan",
    "ReviewSummary",
    "DeploymentReport",
    "build_studio_agent",
    "run_studio_agent",
]
