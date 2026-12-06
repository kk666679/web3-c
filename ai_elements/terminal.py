from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Optional

STACK_FRAME_WITH_PARENS = re.compile(r"^at\s+(.+?)\s+\((.+):(\d+):(\d+)\)$")
STACK_FRAME_WITHOUT_FN = re.compile(r"^at\s+(.+):(\d+):(\d+)$")
ERROR_TYPE_RE          = re.compile(r"^(\w+Error|Error):\s*(.*)$")
AT_PREFIX              = re.compile(r"^at\s+")


@dataclass
class TerminalState:
    output: str = ""
    is_streaming: bool = False
    auto_scroll: bool = True
    on_clear: Optional[Callable[[], None]] = None
    on_change: Optional[Callable[[], None]] = None

    def append(self, chunk: str) -> None:
        self.output += chunk
        if self.on_change is not None:
            self.on_change()

    def set_output(self, output: str) -> None:
        self.output = output
        if self.on_change is not None:
            self.on_change()

    def clear(self) -> None:
        self.output = ""
        if self.on_clear is not None:
            self.on_clear()
        if self.on_change is not None:
            self.on_change()
