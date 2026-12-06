from __future__ import annotations
from dataclasses import dataclass
from typing import Literal

Role = Literal["user", "assistant", "system", "data"]


@dataclass
class MessageBranchState:
    """Port of MessageBranch / Prev / Next / Page."""

    current: int = 0
    total: int = 0

    def set_total(self, total: int) -> None:
        self.total = total
        if self.total and self.current >= self.total:
            self.current = self.total - 1

    def prev(self) -> int:
        self.current = (
            self.current - 1 if self.current > 0 else self.total - 1
        ) if self.total else 0
        return self.current

    def next(self) -> int:
        self.current = (
            self.current + 1 if self.current < self.total - 1 else 0
        ) if self.total else 0
        return self.current

    @property
    def page_label(self) -> str:
        return f"{self.current + 1} of {self.total}"

    @property
    def selector_visible(self) -> bool:
        return self.total > 1
