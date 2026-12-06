"""
JSON-backed project store for local Web3Coders workspace.

Real CRUD, atomic writes, no external DB. Projects are stored as
`data/projects/index.json` plus a per-project directory under `data/projects/<slug>-<id>/`.
"""

from __future__ import annotations

import json
import re
import shutil
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from config import settings


@dataclass
class Project:
    id: str
    name: str
    description: str = ""
    created_at: str = ""
    updated_at: str = ""
    path: str = ""  # workspace-relative


class ProjectsStore:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = Path(base_dir or settings.base_dir)
        self.root = self.base_dir / "data" / "projects"
        self.root.mkdir(parents=True, exist_ok=True)
        self.index_file = self.root / "index.json"
        self._lock = threading.Lock()
        if not self.index_file.exists():
            self._write_index([])

    def _read_index(self) -> list[dict]:
        if not self.index_file.exists():
            return []
        try:
            data = json.loads(self.index_file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _write_index(self, entries: list[dict]) -> None:
        tmp = self.index_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(self.index_file)

    @staticmethod
    def _slug(name: str) -> str:
        base = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.lower()).strip("-") or "project"
        return base[:48]

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    def list(self) -> list[Project]:
        with self._lock:
            return [Project(**e) for e in self._read_index()]

    def get(self, project_id: str) -> Optional[Project]:
        with self._lock:
            for e in self._read_index():
                if e.get("id") == project_id:
                    return Project(**e)
        return None

    def create(self, name: str, description: str = "") -> Project:
        name = (name or "").strip()
        description = (description or "").strip()
        if not name:
            raise ValueError("name is required")
        with self._lock:
            entries = self._read_index()
            if any((e.get("name") or "").lower() == name.lower() for e in entries):
                raise ValueError(f"Project already exists: {name}")
            from uuid import uuid4

            project_id = uuid4().hex[:12]
            now = self._now()
            slug = self._slug(name)
            project_dir = self.root / f"{slug}-{project_id}"
            project_dir.mkdir(parents=True, exist_ok=False)
            (project_dir / "README.md").write_text(f"# {name}\n\n{description}\n", encoding="utf-8")
            project = Project(
                id=project_id,
                name=name,
                description=description,
                created_at=now,
                updated_at=now,
                path=str(project_dir.relative_to(self.base_dir)),
            )
            entries.append(asdict(project))
            self._write_index(entries)
            return project

    def update(self, project_id: str, *, name: Optional[str] = None, description: Optional[str] = None) -> Project:
        with self._lock:
            entries = self._read_index()
            for e in entries:
                if e.get("id") != project_id:
                    continue
                if name is not None:
                    n = name.strip()
                    if not n:
                        raise ValueError("name is required")
                    if any((o.get("id") != project_id and (o.get("name") or "").lower() == n.lower()) for o in entries):
                        raise ValueError(f"Project already exists: {n}")
                    e["name"] = n
                if description is not None:
                    e["description"] = description.strip()
                e["updated_at"] = self._now()
                self._write_index(entries)
                return Project(**e)
        raise KeyError(project_id)

    def delete(self, project_id: str) -> None:
        with self._lock:
            entries = self._read_index()
            target = next((e for e in entries if e.get("id") == project_id), None)
            if target is None:
                raise KeyError(project_id)
            entries = [e for e in entries if e.get("id") != project_id]
            self._write_index(entries)
            project_dir = self.base_dir / str(target.get("path") or "")
            # Safety: only delete inside the projects root.
            try:
                resolved = project_dir.resolve()
                root = self.root.resolve()
                if root in resolved.parents or resolved == root:
                    shutil.rmtree(resolved, ignore_errors=True)
            except Exception:
                pass

    def list_files(self, project_id: str) -> list[dict]:
        project = self.get(project_id)
        if project is None:
            raise KeyError(project_id)
        project_dir = (self.base_dir / project.path).resolve()
        root = self.root.resolve()
        if root not in project_dir.parents and project_dir != root:
            raise ValueError("Project path escaped root")
        if not project_dir.exists():
            return []
        files = []
        for p in sorted(project_dir.rglob("*")):
            if p.is_file():
                files.append({
                    "name": p.name,
                    "path": str(p.relative_to(project_dir)),
                    "size": p.stat().st_size,
                })
        return files


store = ProjectsStore()
