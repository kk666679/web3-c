from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal, Optional

ChangeType = Literal["major", "minor", "patch", "added", "removed"]

CHANGE_TYPE_LABELS: dict[ChangeType, str] = {
    "added": "added", "major": "major", "minor": "minor",
    "patch": "patch", "removed": "removed",
}

# Flet color names — swap per your theme.
CHANGE_TYPE_COLORS: dict[ChangeType, str] = {
    "added":   "blue",
    "major":   "red",
    "minor":   "yellow",
    "patch":   "green",
    "removed": "grey",
}

CHANGE_TYPE_ICONS: dict[ChangeType, str] = {
    "added":   "add",
    "major":   "arrow_forward",
    "minor":   "arrow_forward",
    "patch":   "arrow_forward",
    "removed": "remove",
}


@dataclass
class Dependency:
    name: str
    version: Optional[str] = None


@dataclass
class PackageInfo:
    name: str
    current_version: Optional[str] = None
    new_version: Optional[str] = None
    change_type: Optional[ChangeType] = None
    description: Optional[str] = None
    dependencies: list[Dependency] = field(default_factory=list)

    @property
    def has_version_change(self) -> bool:
        return bool(self.current_version or self.new_version)
