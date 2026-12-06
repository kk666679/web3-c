from __future__ import annotations
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class ThemedToken:
    content: str
    color: Optional[str] = None
    bg_color: Optional[str] = None
    font_style: int = 0   # bitflags: 1=italic, 2=bold, 4=underline
    html_style: dict = field(default_factory=dict)


@dataclass
class TokenizedCode:
    tokens: list[list[ThemedToken]]
    fg: str = "inherit"
    bg: str = "transparent"


Highlighter = Callable[[str, str], TokenizedCode]


class CodeHighlighter:
    """Port of code-block.tsx's cache + subscriber + fire-and-forget highlight."""

    def __init__(self, highlighter: Highlighter, *, max_workers: int = 2) -> None:
        self._highlighter = highlighter
        self._cache: dict[str, TokenizedCode] = {}
        self._subscribers: dict[str, list[Callable[[TokenizedCode], None]]] = {}
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="hl")

    @staticmethod
    def _key(code: str, language: str) -> str:
        start = code[:100]
        end = code[-100:] if len(code) > 100 else ""
        return f"{language}:{len(code)}:{start}:{end}"

    @staticmethod
    def raw_tokens(code: str) -> TokenizedCode:
        lines = [[ThemedToken(line)] if line else [] for line in code.split("\n")]
        return TokenizedCode(tokens=lines)

    def highlight(
        self,
        code: str,
        language: str,
        callback: Optional[Callable[[TokenizedCode], None]] = None,
    ) -> Optional[TokenizedCode]:
        key = self._key(code, language)
        with self._lock:
            cached = self._cache.get(key)
            if cached is not None:
                return cached
            if callback is not None:
                self._subscribers.setdefault(key, []).append(callback)
        self._pool.submit(self._run, key, code, language)
        return None

    def _run(self, key: str, code: str, language: str) -> None:
        try:
            tokenized = self._highlighter(code, language)
        except Exception:
            with self._lock:
                self._subscribers.pop(key, None)
            return
        with self._lock:
            self._cache[key] = tokenized
            subs = self._subscribers.pop(key, [])
        for cb in subs:
            # NOTE: callbacks fire on the worker thread. Renderers that require
            # the UI loop (e.g. Flet) must marshal back, e.g. page.run_thread(cb, t).
            try:
                cb(tokenized)
            except Exception:
                pass

    def dispose(self) -> None:
        self._pool.shutdown(wait=False)


# --------------------------------------------------------------------------
# Optional Pygments adapter (add `pygments>=2.17` to deps to use)
# --------------------------------------------------------------------------
def pygments_highlighter(code: str, language: str) -> TokenizedCode:
    from pygments import lex
    from pygments.lexers import get_lexer_by_name
    from pygments.styles import get_style_by_name

    try:
        lexer = get_lexer_by_name(language)
    except Exception:
        return CodeHighlighter.raw_tokens(code)

    style = get_style_by_name("github-dark")
    style_map = dict(style)

    lines: list[list[ThemedToken]] = [[]]
    for tok_type, text in lex(code, lexer):
        parts = text.split("\n")
        for i, part in enumerate(parts):
            if i > 0:
                lines.append([])
            if part:
                st = style_map.get(tok_type, "")
                color = _style_color(st)
                lines[-1].append(ThemedToken(content=part, color=color))
    return TokenizedCode(tokens=lines)


def _style_color(style_str: str) -> Optional[str]:
    for piece in style_str.split():
        if piece.startswith("color:"):
            return piece.split(":", 1)[1].rstrip(";")
    return None
