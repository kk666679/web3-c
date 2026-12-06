from __future__ import annotations
from dataclasses import dataclass
from typing import Literal, Optional

AttachmentCategory = Literal["image", "video", "audio", "document", "source", "unknown"]
AttachmentVariant = Literal["grid", "inline", "list"]


@dataclass
class AttachmentData:
    id: str
    type: Literal["file", "source-document"]
    media_type: Optional[str] = None
    filename: Optional[str] = None
    url: Optional[str] = None
    title: Optional[str] = None   # source-document only


# Flet icon name strings; swap for whatever icon set your renderer uses.
ICONS: dict[AttachmentCategory, str] = {
    "audio":    "music_note",
    "document": "description",
    "image":    "image",
    "source":   "public",
    "unknown":  "attach_file",
    "video":    "videocam",
}


def get_media_category(data: AttachmentData) -> AttachmentCategory:
    if data.type == "source-document":
        return "source"
    mt = data.media_type or ""
    if mt.startswith("image/"):
        return "image"
    if mt.startswith("video/"):
        return "video"
    if mt.startswith("audio/"):
        return "audio"
    if mt.startswith("application/") or mt.startswith("text/"):
        return "document"
    return "unknown"


def get_attachment_label(data: AttachmentData) -> str:
    if data.type == "source-document":
        return data.title or data.filename or "Source"
    category = get_media_category(data)
    return data.filename or ("Image" if category == "image" else "Attachment")
