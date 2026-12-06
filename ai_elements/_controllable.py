from __future__ import annotations
from typing import Callable, Generic, Optional, TypeVar

T = TypeVar("T")


class Controllable(Generic[T]):
    """Port of @radix-ui/react-use-controllable-state.

    - `prop` set        → fully controlled: `value` mirrors `prop`, `set()` only fires callback
    - `prop` is None    → uncontrolled: `value` is internal, `set()` updates + fires callback
    """

    __slots__ = ("_default", "_prop", "_internal", "_on_change")

    def __init__(
        self,
        default: Optional[T] = None,
        prop: Optional[T] = None,
        on_change: Optional[Callable[[T], None]] = None,
    ) -> None:
        self._default = default
        self._prop = prop
        self._internal = default
        self._on_change = on_change

    @property
    def value(self) -> Optional[T]:
        return self._prop if self._prop is not None else self._internal

    def set(self, new_value: T) -> None:
        if self._prop is None:
            self._internal = new_value
        if self._on_change is not None:
            self._on_change(new_value)
