from __future__ import annotations
from typing import Callable, Iterable, Optional


class FileTreeState:
    """State container for <FileTree> — expanded set + selection + callbacks.

    Mirrors the React context value in file-tree.tsx. Renderers (Flet, TUI, etc.)
    read from this and call `toggle()` / `select()` on user interaction.
    """

    def __init__(
        self,
        default_expanded: Iterable[str] = (),
        *,
        expanded: Optional[set[str]] = None,       # controlled
        selected_path: Optional[str] = None,
        on_select: Optional[Callable[[str], None]] = None,
        on_expanded_change: Optional[Callable[[set[str]], None]] = None,
    ) -> None:
        self.default_expanded = set(default_expanded)
        self.expanded = expanded                   # None => uncontrolled
        self.selected_path = selected_path
        self.on_select = on_select
        self.on_expanded_change = on_expanded_change
        self._internal = set(self.default_expanded)

    @property
    def expanded_paths(self) -> set[str]:
        return self.expanded if self.expanded is not None else self._internal

    def is_expanded(self, path: str) -> bool:
        return path in self.expanded_paths

    def is_selected(self, path: str) -> bool:
        return self.selected_path == path

    def toggle(self, path: str) -> None:
        new = set(self.expanded_paths)
        if path in new:
            new.remove(path)
        else:
            new.add(path)
        self._internal = new
        if self.on_expanded_change is not None:
            self.on_expanded_change(new)

    def select(self, path: str) -> None:
        if self.on_select is not None:
            self.on_select(path)
