from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Optional

LogLevel = str  # "log" | "warn" | "error"


@dataclass
class ConsoleLog:
    level: LogLevel
    message: str
    timestamp: float   # epoch seconds; format with time.strftime when rendering


class WebPreviewState:
    def __init__(
        self,
        default_url: str = "",
        *,
        on_url_change: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.url = default_url
        self.console_open = False
        self.on_url_change = on_url_change

    def set_url(self, url: str) -> None:
        self.url = url
        if self.on_url_change is not None:
            self.on_url_change(url)

    def set_console_open(self, open_: bool) -> None:
        self.console_open = open_
