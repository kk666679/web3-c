from __future__ import annotations

import os
from collections.abc import AsyncGenerator
from typing import Any

from config import settings


def ai_sdk_available() -> bool:
    try:
        import ai  # noqa: F401
        return True
    except Exception:
        return False


def ai_sdk_enabled() -> bool:
    return bool(settings.ai_sdk_enabled and ai_sdk_available())


def ai_sdk_model_id() -> str:
    return settings.ai_sdk_default_model or settings.llm_model


def get_ai_gateway_status() -> dict[str, Any]:
    return {
        "available": ai_sdk_available(),
        "enabled": bool(settings.ai_sdk_enabled),
        "active": ai_sdk_enabled(),
        "provider": settings.ai_sdk_provider or "gateway",
        "default_model": ai_sdk_model_id(),
        "auth_configured": bool(os.getenv("AI_GATEWAY_API_KEY") or settings.ai_gateway_api_key),
    }


def _to_ai_messages(messages: list[dict[str, Any]], system_prompt: str) -> list[Any]:
    import ai

    out: list[Any] = [ai.system_message(system_prompt)]
    for msg in messages:
        role = str(msg.get("role") or "user")
        content = str(msg.get("content") or "")
        if role == "assistant":
            out.append(ai.assistant_message(content))
        elif role == "system":
            out.append(ai.system_message(content))
        else:
            out.append(ai.user_message(content))
    return out


def _model_for(model_id: str) -> Any:
    import ai

    provider = (settings.ai_sdk_provider or "").strip().lower()
    mid = (model_id or ai_sdk_model_id()).strip()
    if provider in {"gateway", "ai_gateway", "vercel"} and mid and "/" in mid and not mid.startswith("gateway:"):
        # AI Gateway is default in SDK; explicit gateway prefix is also accepted.
        mid = mid
    return ai.get_model(mid)


async def stream_ai_chat(
    messages: list[dict[str, Any]],
    *,
    system_prompt: str,
    model_id: str | None = None,
) -> AsyncGenerator[str, None]:
    """Yield text deltas from Vercel AI SDK stream()."""
    import ai

    model = _model_for(model_id or ai_sdk_model_id())
    ai_messages = _to_ai_messages(messages, system_prompt)

    # Ensure env key is visible to SDK when provided via config.
    if settings.ai_gateway_api_key and not os.getenv("AI_GATEWAY_API_KEY"):
        os.environ["AI_GATEWAY_API_KEY"] = settings.ai_gateway_api_key

    emitted = False
    async with ai.stream(model, ai_messages) as stream:
        async for event in stream:
            if isinstance(event, ai.events.TextDelta):
                chunk = getattr(event, "chunk", None)
                if chunk:
                    emitted = True
                    yield str(chunk)
            # Some SDK versions may emit different text event names; be tolerant.
            elif hasattr(event, "text") and event.__class__.__name__.lower().endswith("delta"):
                text = getattr(event, "text", None)
                if text:
                    emitted = True
                    yield str(text)

        # If no deltas were emitted but a final message exists, emit it once.
        final_text = getattr(stream, "text", None)
        if not emitted and isinstance(final_text, str) and final_text:
            yield final_text
