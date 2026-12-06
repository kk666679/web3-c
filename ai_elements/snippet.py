from __future__ import annotations
import threading
from typing import Callable, Optional


class SnippetState:
    """Port of snippet.tsx copy-button logic — callback-driven clipboard."""

    def __init__(
        self,
        code: str,
        *,
        write_clipboard: Callable[[str], None],
        on_copy: Optional[Callable[[], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None,
        timeout: float = 2.0,
    ) -> None:
        self.code = code
        self.write_clipboard = write_clipboard
        self.on_copy = on_copy
        self.on_error = on_error
        self.timeout = timeout
        self.is_copied = False
        self._timer: Optional[threading.Timer] = None

    def copy(self) -> bool:
        if self.is_copied:
            return False
        try:
            self.write_clipboard(self.code)
        except Exception as e:
            if self.on_error is not None:
                self.on_error(e)
            return False
        self.is_copied = True
        if self.on_copy is not None:
            self.on_copy()
        self._timer = threading.Timer(self.timeout, self._reset)
        self._timer.daemon = True
        self._timer.start()
        return True

    def _reset(self) -> None:
        self.is_copied = False

    def dispose(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
