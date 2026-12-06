"""
Real environment/config probe.

`configured=True` only when the relevant credential/config is present and non-empty.
No fake "connected" states.
"""

from __future__ import annotations

import os
from typing import Any

from config import settings


PROVIDERS = [
    {"key": "ai_gateway", "name": "Vercel AI Gateway / AI SDK", "env": "AI_GATEWAY_API_KEY"},
    {"key": "openai_compat", "name": "OpenAI-compatible LLM (LLM_API_KEY)", "env": "LLM_API_KEY"},
    {"key": "openai", "name": "OpenAI", "env": "OPENAI_API_KEY"},
    {"key": "anthropic", "name": "Anthropic", "env": "ANTHROPIC_API_KEY"},
    {"key": "openrouter", "name": "OpenRouter", "env": "OPENROUTER_API_KEY"},
    {"key": "groq", "name": "Groq", "env": "GROQ_API_KEY"},
    {"key": "github", "name": "GitHub token", "env": "GITHUB_TOKEN"},
    {"key": "vercel", "name": "Vercel token", "env": "VERCEL_TOKEN"},
]


def _present(name: str) -> bool:
    return bool((os.environ.get(name) or "").strip())


def probe() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for p in PROVIDERS:
        configured = _present(p["env"])
        if p["key"] == "openai_compat":
            configured = bool(settings.llm_api_key)
        if p["key"] == "ai_gateway":
            configured = bool(settings.ai_gateway_api_key or os.getenv("AI_GATEWAY_API_KEY"))
        out.append({
            "key": p["key"],
            "name": p["name"],
            "env_var": p["env"],
            "configured": configured,
            "hint": None if configured else f"Set {p['env']} to enable",
        })
    return out


def summary() -> dict[str, Any]:
    providers = probe()
    configured = [p["key"] for p in providers if p["configured"]]
    return {
        "providers": providers,
        "configured_keys": configured,
        "configured_count": len(configured),
    }
