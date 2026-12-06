from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Literal, Optional

HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]

METHOD_STYLES: dict[HttpMethod, str] = {
    "GET":     "bg-green-100 text-green-700",
    "POST":    "bg-blue-100 text-blue-700",
    "PUT":     "bg-orange-100 text-orange-700",
    "PATCH":   "bg-yellow-100 text-yellow-700",
    "DELETE":  "bg-red-100 text-red-700",
}


@dataclass
class SchemaParameter:
    name: str
    type: str
    required: bool = False
    description: Optional[str] = None
    location: Optional[Literal["path", "query", "header"]] = None


@dataclass
class SchemaProperty:
    name: str
    type: str
    required: bool = False
    description: Optional[str] = None
    properties: list["SchemaProperty"] = field(default_factory=list)
    items: Optional["SchemaProperty"] = None


@dataclass
class SchemaDisplayData:
    method: HttpMethod
    path: str
    description: Optional[str] = None
    parameters: list[SchemaParameter] = field(default_factory=list)
    request_body: list[SchemaProperty] = field(default_factory=list)
    response_body: list[SchemaProperty] = field(default_factory=list)

    def highlighted_path(self) -> list[tuple[str, bool]]:
        """Returns [(text, is_param), ...] — replaces the dangerouslySetInnerHTML highlight."""
        out: list[tuple[str, bool]] = []
        pos = 0
        for m in re.finditer(r"\{[^}]+\}", self.path):
            if m.start() > pos:
                out.append((self.path[pos:m.start()], False))
            out.append((m.group(0), True))
            pos = m.end()
        if pos < len(self.path):
            out.append((self.path[pos:], False))
        return out
