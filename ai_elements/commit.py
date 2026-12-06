from __future__ import annotations
import time
from dataclasses import dataclass, field
from typing import Literal

from ._fmt import js_round, relative_day

FileStatus = Literal["added", "modified", "deleted", "renamed"]

STATUS_LABELS: dict[FileStatus, str] = {
    "added":    "A",
    "deleted":  "D",
    "modified": "M",
    "renamed":  "R",
}

# Flet color names — swap per your theme.
STATUS_COLORS: dict[FileStatus, str] = {
    "added":    "green",
    "deleted":  "red",
    "modified": "yellow",
    "renamed":  "blue",
}

# Backward-compatible aliases used by older renderer code.
COMMIT_STATUS_LABELS = STATUS_LABELS
COMMIT_STATUS_COLORS = STATUS_COLORS



def format_relative_date(date: "time.struct_time | float", *, now: float | None = None) -> str:
    """Port of `formatRelativeDate` — rounds to whole days (JS Math.round)."""
    ts = date if isinstance(date, (int, float)) else time.mktime(date)
    ref = now if now is not None else time.time()
    days = js_round((ts - ref) / 86400.0)
    return relative_day(days)


@dataclass
class CommitFile:
    path: str
    status: FileStatus
    additions: int = 0
    deletions: int = 0


@dataclass
class CommitData:
    hash: str
    message: str
    author_initials: str
    timestamp: float                # epoch seconds
    files: list[CommitFile] = field(default_factory=list)

    def relative_time(self, *, now: float | None = None) -> str:
        return format_relative_date(self.timestamp, now=now)
