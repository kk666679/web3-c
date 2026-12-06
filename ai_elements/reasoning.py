from __future__ import annotations
import threading
import time
from typing import Callable, Optional

AUTO_CLOSE_DELAY = 1.0  # seconds (matches AUTO_CLOSE_DELAY = 1000 in JS)


class ReasoningState:
    """Port of reasoning.tsx state machine."""

    def __init__(
        self,
        *,
        is_streaming: bool = False,
        default_open: Optional[bool] = None,   # None => follow is_streaming
        open: Optional[bool] = None,           # controlled prop
        on_open_change: Optional[Callable[[bool], None]] = None,
        duration: Optional[int] = None,
    ) -> None:
        resolved = default_open if default_open is not None else is_streaming
        self.is_streaming = is_streaming
        self.default_open = default_open
        self._controlled_open = open
        self.on_open_change = on_open_change
        self.duration = duration

        self._is_open = resolved if open is None else open
        self._is_explicitly_closed = default_open is False
        self._has_ever_streamed = is_streaming
        self._has_auto_closed = False
        self._start_time: Optional[float] = None
        self._timer: Optional[threading.Timer] = None

        if is_streaming:
            self._start_time = time.monotonic()

    # ---- properties --------------------------------------------------------
    @property
    def is_open(self) -> bool:
        return self._controlled_open if self._controlled_open is not None else self._is_open

    def thinking_message(self) -> str:
        if self.is_streaming or self.duration == 0:
            return "Thinking..."
        if self.duration is None:
            return "Thought for a few seconds"
        return f"Thought for {self.duration} seconds"

    # ---- setters --------------------------------------------------------
    def set_open(self, value: bool) -> None:
        if self._controlled_open is None:
            self._is_open = value
        if self.on_open_change is not None:
            self.on_open_change(value)

    def update_streaming(self, is_streaming: bool) -> None:
        was = self.is_streaming
        self.is_streaming = is_streaming
        if is_streaming:
            self._has_ever_streamed = True
            if self._start_time is None:
                self._start_time = time.monotonic()
            # auto-open unless explicitly closed at mount
            if not self.is_open and not self._is_explicitly_closed:
                self.set_open(True)
            # cancel pending auto-close
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
        else:
            if was and self._start_time is not None:
                self.duration = round(time.monotonic() - self._start_time)
                self._start_time = None
            if self._has_ever_streamed and self.is_open and not self._has_auto_closed:
                self._timer = threading.Timer(AUTO_CLOSE_DELAY, self._auto_close)
                self._timer.daemon = True
                self._timer.start()

    def _auto_close(self) -> None:
        if not self._has_auto_closed:
            self.set_open(False)
            self._has_auto_closed = True

    def dispose(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
