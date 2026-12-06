from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class PromptInputController:
    """Port of prompt-input.tsx state — submit-on-Enter (no shift), trimmed."""

    on_submit: Callable[[str], None]
    text: str = ""
    status: str = "idle"  # "idle" | "submitted" | "streaming"
    on_stop: Callable[[], None] | None = None

    def submit(self) -> bool:
        if self.status in ("submitted", "streaming"):
            return False
        text = self.text
        if not text.strip():
            return False
        self.on_submit(text)
        return True

    def handle_key(self, key: str, *, shift: bool = False) -> bool:
        """Returns True if the key was consumed (Enter without shift)."""
        if key == "Enter" and not shift:
            return self.submit()
        return False

    def stop(self) -> None:
        if self.on_stop is not None:
            self.on_stop()
        self.status = "idle"

    @property
    def is_loading(self) -> bool:
        return self.status in ("submitted", "streaming")
