from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Literal, Optional

from ._controllable import Controllable

StepStatus = Literal["complete", "active", "pending"]


@dataclass
class ChainOfThoughtState:
    open: Optional[bool] = None
    default_open: bool = False
    on_open_change: Optional[Callable[[bool], None]] = None

    _ctrl: Controllable = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._ctrl = Controllable(
            default=self.default_open, prop=self.open, on_change=self.on_open_change
        )

    @property
    def is_open(self) -> bool:
        return bool(self._ctrl.value)

    def set_open(self, value: bool) -> None:
        self._ctrl.set(value)

    def toggle(self) -> None:
        self.set_open(not self.is_open)
