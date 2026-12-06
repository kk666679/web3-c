from __future__ import annotations

from typing import Any, TypeVar

import pydantic

from config import settings

from .provider import ai_sdk_available, ai_sdk_model_id, _model_for, _to_ai_messages

T = TypeVar("T", bound=pydantic.BaseModel)


class ImplementationPlan(pydantic.BaseModel):
    title: str
    summary: str
    steps: list[str]
    risks: list[str] = []


class ReviewSummary(pydantic.BaseModel):
    summary: str
    issues: list[str] = []
    recommendations: list[str] = []


class DeploymentReport(pydantic.BaseModel):
    target: str
    ready: bool
    checks: list[str]
    blockers: list[str] = []


async def generate_structured(
    messages: list[dict[str, Any]],
    *,
    system_prompt: str,
    output_type: type[T],
    model_id: str | None = None,
) -> T:
    """Generate validated structured output using the AI SDK when available."""
    if not ai_sdk_available():
        raise RuntimeError("AI SDK is not installed")
    import ai

    model = _model_for(model_id or ai_sdk_model_id())
    ai_messages = _to_ai_messages(messages, system_prompt)

    # Use stream+output_type per AI SDK Python docs (stream.output gives validated model).
    async with ai.stream(model, ai_messages, output_type=output_type) as stream:
        async for _event in stream:
            pass
        output = getattr(stream, "output", None)
        if isinstance(output, output_type):
            return output
        # Fallback: some SDK versions may expose parsed text
        text = getattr(stream, "text", None)
        if isinstance(text, str) and text.strip():
            return output_type.model_validate_json(text)
    raise RuntimeError("AI SDK structured output could not be parsed")
