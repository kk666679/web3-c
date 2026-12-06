from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

from ._media import data_uri


@dataclass
class GeneratedImage:
    base64: str
    media_type: str
    alt: Optional[str] = None

    @property
    def src(self) -> str:
        return data_uri(self.base64, self.media_type)
