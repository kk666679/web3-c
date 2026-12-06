from __future__ import annotations
from typing import Optional


def data_uri(base64_data: str, media_type: str) -> str:
    return f"data:{media_type};base64,{base64_data}"


def media_src(
    *,
    src: Optional[str] = None,
    media_type: Optional[str] = None,
    base64_data: Optional[str] = None,
) -> str:
    """Mirror of audio-player's `'src' in props ? props.src : dataUri(...)`."""
    if src:
        return src
    if media_type and base64_data:
        return data_uri(base64_data, media_type)
    raise ValueError("media_src requires either `src` or (`media_type` + `base64_data`)")
