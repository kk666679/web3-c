"""
Real git repository scan.

Scans for git repositories under a workspace directory. Every field comes from
git commands — nothing synthesized.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


def _git(cwd: Path, *args: str, timeout: float = 4.0) -> str:
    try:
        r = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def describe_repo(repo: Path) -> dict[str, Any]:
    branch = _git(repo, "rev-parse", "--abbrev-ref", "HEAD") or "unknown"
    head = _git(repo, "rev-parse", "--short", "HEAD") or "—"
    log = _git(repo, "log", "--oneline", "-8", "--no-color")
    status = _git(repo, "status", "--short")
    remote = _git(repo, "remote", "-v")
    remote_url = ""
    if remote:
        parts = remote.split()
        if len(parts) >= 2:
            remote_url = parts[1]
    return {
        "path": str(repo),
        "name": repo.name,
        "branch": branch,
        "head": head,
        "commits": [line for line in log.splitlines() if line.strip()],
        "dirty": bool(status.strip()),
        "changed_files": [line for line in status.splitlines() if line.strip()][:50],
        "remote_url": remote_url or None,
    }


def scan(workspace: Path, *, max_depth: int = 4, limit: int = 20) -> list[dict[str, Any]]:
    workspace = Path(workspace).resolve()
    repos: list[dict[str, Any]] = []
    seen: set[Path] = set()

    def _depth(p: Path) -> int:
        try:
            return len(p.relative_to(workspace).parts)
        except Exception:
            return max_depth + 1

    # Include workspace root first if it is a repo.
    if (workspace / ".git").exists():
        seen.add(workspace)
        repos.append(describe_repo(workspace))

    for git_dir in workspace.rglob(".git"):
        if not git_dir.exists():
            continue
        parent = git_dir.parent.resolve()
        if parent in seen:
            continue
        if _depth(parent) > max_depth:
            continue
        # skip vendored/build dirs
        parts = set(parent.parts)
        if {"node_modules", ".venv", "venv", "__pycache__"} & parts:
            continue
        seen.add(parent)
        repos.append(describe_repo(parent))
        if len(repos) >= limit:
            break
    return repos
