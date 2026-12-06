from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Literal, Optional

TagType = Literal["opening", "closing", "self-closing"]

TAG_REGEX = re.compile(r"<\/?([a-zA-Z][a-zA-Z0-9]*)\s*([^>]*?)(\/)?>")


@dataclass
class JsxTagMatch:
    tag: str
    tag_name: str
    attributes: str
    type: TagType
    start_index: int
    end_index: int


def match_jsx_tag(code: str) -> Optional[JsxTagMatch]:
    if not code.strip():
        return None
    m = TAG_REGEX.search(code)
    if m is None:
        return None
    full = m.group(0)
    self_closing = m.group(3)
    if self_closing:
        tag_type: TagType = "self-closing"
    elif full.startswith("</"):
        tag_type = "closing"
    else:
        tag_type = "opening"
    return JsxTagMatch(
        tag=full,
        tag_name=m.group(1),
        attributes=(m.group(2) or "").strip(),
        type=tag_type,
        start_index=m.start(),
        end_index=m.end(),
    )


def strip_incomplete_tag(text: str) -> str:
    last_open = text.rfind("<")
    if last_open == -1:
        return text
    if ">" not in text[last_open:]:
        return text[:last_open]
    return text


def complete_jsx_tag(code: str) -> str:
    """Balance unclosed tags in a streaming JSX fragment.

    complete_jsx_tag("<div><span>hi") == "<div><span>hi</span></div>"
    """
    stack: list[str] = []
    result = ""
    pos = 0
    while pos < len(code):
        m = match_jsx_tag(code[pos:])
        if m is None:
            result += strip_incomplete_tag(code[pos:])
            break
        result += code[pos:pos + m.end_index]
        if m.type == "opening":
            stack.append(m.tag_name)
        elif m.type == "closing" and stack:
            stack.pop()
        pos += m.end_index
    return result + "".join(f"</{tag}>" for tag in reversed(stack))


@dataclass
class JSXPreviewState:
    """Renderable state — mirrors the component's cached-error / last-good logic."""

    is_streaming: bool = False
    error: Optional[Exception] = None
    last_good_jsx: str = ""

    def processed(self, jsx: str) -> str:
        return complete_jsx_tag(jsx) if self.is_streaming else jsx

    def display(self, jsx: str) -> str:
        processed = self.processed(jsx)
        if self.is_streaming and self.error is not None and self.last_good_jsx:
            return self.last_good_jsx
        return processed

    def record_success(self, jsx: str) -> None:
        self.last_good_jsx = self.processed(jsx)
        self.error = None
