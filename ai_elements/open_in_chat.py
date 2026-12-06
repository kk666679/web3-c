from __future__ import annotations
from typing import Callable
from urllib.parse import urlencode


def _q(base: str, **params: str) -> str:
    return f"{base}?{urlencode(params)}"


# Keys match the JS `providers` object. `create_url` mirrors the JS lambdas.
# Icons are SVGs in the JSX original — port those to your renderer as needed
# (Flet: base64 `data:image/svg+xml;base64,...` on ft.Image).
PROVIDERS: dict[str, dict] = {
    "chatgpt": {
        "title": "Open in ChatGPT",
        "create_url": lambda q: _q("https://chatgpt.com/", hints="search", prompt=q),
    },
    "claude": {
        "title": "Open in Claude",
        "create_url": lambda q: _q("https://claude.ai/new", q=q),
    },
    "cursor": {
        "title": "Open in Cursor",
        "create_url": lambda q: _q("https://cursor.com/link/prompt", text=q),
    },
    "github": {
        "title": "Open in GitHub",
        "create_url": lambda q: q,             # passthrough — expects a full URL
    },
    "scira": {
        "title": "Open in Scira",
        "create_url": lambda q: _q("https://scira.ai/", q=q),
    },
    "t3": {
        "title": "Open in T3 Chat",
        "create_url": lambda q: _q("https://t3.chat/new", q=q),
    },
    "v0": {
        "title": "Open in v0",
        "create_url": lambda q: _q("https://v0.app", q=q),
    },
}

PROVIDER_ORDER: tuple[str, ...] = (
    "chatgpt", "claude", "t3", "scira", "v0", "cursor", "github",
)


def build_url(provider: str, query: str) -> str:
    return PROVIDERS[provider]["create_url"](query)


def all_urls(query: str) -> list[tuple[str, str, str]]:
    """Returns [(key, title, url), ...] for menu construction."""
    return [(k, PROVIDERS[k]["title"], build_url(k, query)) for k in PROVIDER_ORDER]
