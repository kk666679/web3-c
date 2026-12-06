from __future__ import annotations
from dataclasses import dataclass
from urllib.parse import urlparse


def citation_host(url: str) -> str:
    """Port of `new URL(url).hostname` — returns 'unknown' on parse failure."""
    try:
        host = urlparse(url).hostname
    except (ValueError, AttributeError):
        return "unknown"
    return host or "unknown"


def citation_trigger_text(sources: list[str]) -> str:
    """Port of the InlineCitationCardTrigger body."""
    if not sources:
        return "unknown"
    first = citation_host(sources[0])
    if len(sources) > 1:
        return f"{first} +{len(sources) - 1}"
    return first


@dataclass
class CitationCarouselState:
    """Port of the CarouselIndex / Prev / Next trio."""

    current: int = 0    # 0-indexed
    total: int = 0

    def set_total(self, total: int) -> None:
        self.total = total
        if self.total and self.current >= self.total:
            self.current = self.total - 1

    def next(self) -> int:
        if self.total:
            self.current = (self.current + 1) % self.total
        return self.current

    def prev(self) -> int:
        if self.total:
            self.current = (self.current - 1) % self.total
        return self.current

    @property
    def label(self) -> str:
        return f"{self.current + 1}/{self.total}"
