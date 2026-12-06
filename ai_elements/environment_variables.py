from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Literal, Optional

from ._controllable import Controllable

CopyFormat = Literal["name", "value", "export"]


@dataclass
class EnvVarsState:
    show_values: Optional[bool] = None           # controlled
    default_show_values: bool = False
    on_show_values_change: Optional[Callable[[bool], None]] = None

    _ctrl: Controllable = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._ctrl = Controllable(
            default=self.default_show_values,
            prop=self.show_values,
            on_change=self.on_show_values_change,
        )

    @property
    def values_visible(self) -> bool:
        return bool(self._ctrl.value)

    def set_show_values(self, value: bool) -> None:
        self._ctrl.set(value)


def display_value(value: str, *, show: bool) -> str:
    """Bullet-mask matches `'•'.repeat(Math.min(value.length, 20))`."""
    return value if show else "•" * min(len(value), 20)


def text_to_copy(name: str, value: str, fmt: CopyFormat = "value") -> str:
    if fmt == "export":
        return f'export {name}="{value}"'
    if fmt == "name":
        return name
    return value
