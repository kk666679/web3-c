from __future__ import annotations


def audio_src(*, src: str | None = None, media_type: str | None = None, base64: str | None = None) -> str:
    """Select `src` directly, or build a data URL from base64 audio."""
    if src:
        return src
    return f"data:{media_type};base64,{base64}"
