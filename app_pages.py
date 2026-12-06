from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from config import settings
from projects_store import store as projects_store
import repositories_scanner
import integrations_probe

try:
    from llm_service import describe as llm_describe
except Exception:
    def llm_describe():
        return {"configured": False, "reason": "LLM status unavailable", "provider": None, "model": settings.llm_model}

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter()


def _ctx(request: Request, title: str, description: str, active: str, breadcrumbs: list[dict[str, str]] | None = None, **extra: Any) -> dict[str, Any]:
    return {
        "request": request,
        "title": title,
        "description": description,
        "active": active,
        "breadcrumbs": breadcrumbs or [],
        "settings": settings,
        **extra,
    }


def _render(request: Request, name: str, ctx: dict[str, Any], status_code: int = 200):
    return templates.TemplateResponse(request, name, ctx, status_code=status_code)


def _safe_read_jsonl(path: Path, limit: int = 50) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    rows.append(obj)
            except Exception:
                continue
    except Exception:
        return []
    return rows[-limit:][::-1]


def _git(args: list[str]) -> str:
    try:
        proc = subprocess.run(["git", *args], cwd=str(BASE_DIR), capture_output=True, text=True, timeout=5)
        if proc.returncode != 0:
            return (proc.stdout or proc.stderr or "").strip()
        return (proc.stdout or "").strip()
    except Exception as e:
        return f"unavailable: {e}"


def _project_name() -> str:
    return BASE_DIR.name


def _list_workspace_files(limit: int = 200) -> list[str]:
    out: list[str] = []
    skip = {".git", "node_modules", "__pycache__", ".pytest_cache", ".next", "dist", "build", ".venv", "venv"}
    for root, dirs, files in os.walk(BASE_DIR):
        rel_root = Path(root).relative_to(BASE_DIR)
        dirs[:] = [d for d in dirs if d not in skip and not d.startswith('.cache')]
        for name in files:
            if name.endswith(('.pyc', '.DS_Store')):
                continue
            rel = (rel_root / name).as_posix()
            if rel.startswith('.git/'):
                continue
            out.append(rel)
            if len(out) >= limit:
                return sorted(out)
    return sorted(out)


def _deployments() -> list[dict[str, Any]]:
    return _safe_read_jsonl(BASE_DIR / "data" / "exports" / "deployments.jsonl", limit=100)


@router.get("/dashboard", response_class=HTMLResponse)
async def page_dashboard(request: Request):
    from app import FEATURE_FLAGS, _ui_component_catalog, METRICS, _read_activity
    from ai_gateway.provider import get_ai_gateway_status
    from mcp_server.agents.registry import list_agents as list_mcp_agents
    from mcp_server.skills.registry import list_skills as list_mcp_skills
    deployments = _deployments()
    catalog = _ui_component_catalog()
    llm = llm_describe()
    projects = projects_store.list()
    repos = repositories_scanner.scan(BASE_DIR, max_depth=3, limit=10)
    return _render(request, "pages/dashboard.html", _ctx(
        request,
        "Dashboard",
        "Project overview, runtime status, and recent Web3Coders Studio activity.",
        "dashboard",
        [{"label": "Dashboard"}],
        feature_flags=FEATURE_FLAGS,
        ai_gateway=get_ai_gateway_status(),
        llm=llm,
        component_count=len(catalog.get("components", [])),
        agent_count=len(list_mcp_agents()),
        skill_count=len(list_mcp_skills()),
        deployments=deployments[:5],
        deployment_count=len(deployments),
        metrics=METRICS,
        project_name=_project_name(),
        projects_count=len(projects),
        repos_count=len(repos),
        activity=_read_activity(limit=8),
    ))


@router.get("/projects", response_class=HTMLResponse)
async def page_projects(request: Request):
    projects = [p.__dict__ for p in projects_store.list()]
    return _render(request, "pages/projects.html", _ctx(
        request, "Projects", "Create and manage local workspace projects (real JSON-backed store).", "projects",
        [{"label": "Projects"}], projects=projects,
    ))


@router.get("/projects/new", response_class=HTMLResponse)
async def page_project_new(request: Request):
    return _render(request, "pages/project_new.html", _ctx(
        request, "New Project", "Create a real local project in data/projects/.", "projects",
        [{"label": "Projects", "href": "/projects"}, {"label": "New"}],
    ))


@router.get("/projects/{project_id}", response_class=HTMLResponse)
async def page_project_detail(project_id: str, request: Request):
    project = projects_store.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    files = projects_store.list_files(project_id)
    return _render(request, "pages/project_detail.html", _ctx(
        request, f"Project: {project.name}", "Project details, files, and actions.", "projects",
        [{"label": "Projects", "href": "/projects"}, {"label": project.name}],
        project=project.__dict__, files=files,
    ))


@router.get("/repositories", response_class=HTMLResponse)
async def page_repositories(request: Request):
    repos = repositories_scanner.scan(BASE_DIR, max_depth=4, limit=20)
    return _render(request, "pages/repositories.html", _ctx(
        request, "Repositories", "Git repositories discovered under this workspace (real git scan).", "repositories",
        [{"label": "Repositories"}], repos=repos, workspace=str(BASE_DIR),
    ))


@router.get("/agents", response_class=HTMLResponse)
async def page_agents(request: Request):
    from mcp_server.agents.registry import list_agents as list_mcp_agents
    agents = list_mcp_agents()
    llm = llm_describe()
    return _render(request, "pages/agents.html", _ctx(
        request, "Agents", "MCP agent roles and real chat-agent execution (when LLM is configured).", "agents",
        [{"label": "Agents"}], agents=agents, llm=llm,
    ))


@router.get("/models", response_class=HTMLResponse)
async def page_models(request: Request):
    from ai_gateway.provider import get_ai_gateway_status
    llm = llm_describe()
    return _render(request, "pages/models.html", _ctx(
        request, "Models", "Configured LLM providers, AI Gateway status, and model routing settings.", "models",
        [{"label": "Models"}], ai_gateway=get_ai_gateway_status(), model=settings.llm_model,
        llm_configured=settings.llm_configured, ai_sdk_enabled=settings.ai_sdk_enabled,
        ai_sdk_default_model=settings.ai_sdk_default_model or settings.llm_model,
        llm=llm,
    ))


@router.get("/ai-elements", response_class=HTMLResponse)
async def page_ai_elements(request: Request):
    from app import _ui_component_catalog
    catalog = _ui_component_catalog()
    return _render(request, "pages/ai_elements.html", _ctx(
        request, "AI Elements", "Live catalog of AI Elements components used by Web3Coders Studio.", "ai-elements",
        [{"label": "AI Elements"}], components=catalog.get("components", []), count=len(catalog.get("components", [])),
    ))


@router.get("/playground", response_class=HTMLResponse)
async def page_playground(request: Request):
    llm = llm_describe()
    return _render(request, "pages/playground.html", _ctx(
        request, "Playground", "Test prompts against the configured chat provider using the existing SSE endpoint.", "playground",
        [{"label": "Playground"}], llm=llm,
    ))


@router.get("/workflows", response_class=HTMLResponse)
async def page_workflows(request: Request):
    from app import _demo_state
    state = _demo_state()
    return _render(request, "pages/workflows.html", _ctx(
        request, "Workflows", "Plan, queue, chain, and execution state used by the studio.", "workflows",
        [{"label": "Workflows"}], state=state,
    ))


@router.get("/tools", response_class=HTMLResponse)
async def page_tools(request: Request):
    allowed = ["pytest -q", "python -m pytest -q", "python -m compileall app.py", "python -m compileall app.py api/index.py mcp_server ai_elements flet_app"]
    return _render(request, "pages/tools.html", _ctx(
        request, "Tools", "Approved local actions and MCP tool surfaces available in this workspace.", "tools",
        [{"label": "Tools"}], allowed_commands=allowed,
    ))


@router.get("/files", response_class=HTMLResponse)
async def page_files(request: Request):
    files = _list_workspace_files(limit=300)
    return _render(request, "pages/files.html", _ctx(
        request, "Files", "Workspace file index for quick navigation and inspection.", "files",
        [{"label": "Files"}], files=files, root=str(BASE_DIR),
    ))


@router.get("/terminal", response_class=HTMLResponse)
async def page_terminal(request: Request):
    return _render(request, "pages/terminal.html", _ctx(
        request, "Terminal", "Run allowlisted workspace commands through the existing safe action endpoint.", "terminal",
        [{"label": "Terminal"}],
    ))


@router.get("/deployments", response_class=HTMLResponse)
async def page_deployments(request: Request):
    deployments = _deployments()
    return _render(request, "pages/deployments.html", _ctx(
        request, "Deployments", "Local deployment simulation records and export artifacts.", "deployments",
        [{"label": "Deployments"}], deployments=deployments,
    ))


@router.get("/activity", response_class=HTMLResponse)
async def page_activity(request: Request):
    from app import _read_activity
    deployments = _deployments()
    events = _read_activity(limit=100)
    # Add deployment records as visible events if activity log is empty.
    if not events:
        for d in deployments[:20]:
            events.append({
                "type": "deployment",
                "title": f"Deployment recorded: {d.get('file','unknown')}",
                "detail": f"Network {d.get('network','unknown')} · tx {str(d.get('tx',''))[:12]}…",
                "ts": d.get("timestamp", ""),
                "status": "ok" if d.get("ok") else "warn",
            })
    return _render(request, "pages/activity.html", _ctx(
        request, "Activity", "Recent local actions and deployment records for this workspace.", "activity",
        [{"label": "Activity"}], events=events,
    ))


@router.get("/settings", response_class=HTMLResponse)
async def page_settings(request: Request):
    return _render(request, "pages/settings.html", _ctx(
        request, "Settings", "Studio preferences, runtime configuration, and local UI behavior.", "settings",
        [{"label": "Settings"}],
        runtime={
            "model": settings.llm_model,
            "llm_configured": settings.llm_configured,
            "ai_sdk_enabled": settings.ai_sdk_enabled,
            "ai_sdk_provider": settings.ai_sdk_provider,
            "mcp_path": settings.mcp_path,
            "domain_url": settings.domain_url,
        }
    ))


@router.get("/integrations", response_class=HTMLResponse)
async def page_integrations(request: Request):
    from ai_gateway.provider import get_ai_gateway_status
    ai = get_ai_gateway_status()
    llm = llm_describe()
    probes = integrations_probe.probe()
    integrations = [
        {"name": "Vercel AI Gateway / AI SDK", "status": "configured" if ai.get("auth_configured") else ("available" if ai.get("available") else "not installed"), "detail": f"Provider={ai.get('provider')} model={ai.get('default_model')} auth_configured={ai.get('auth_configured')}", "href": "/models"},
        {"name": "OpenAI-compatible LLM", "status": "configured" if settings.llm_configured else "not configured", "detail": f"Model={settings.llm_model} (set LLM_API_KEY + LLM_BASE_URL to enable real streaming)", "href": "/models"},
        {"name": "FastMCP", "status": "enabled", "detail": f"Endpoint {settings.mcp_url}", "href": "/mcp"},
        {"name": "GitHub Repository", "status": "configured" if _git(['remote','get-url','origin']) else "not configured", "detail": _git(['remote','get-url','origin']) or "No origin remote", "href": "/repositories"},
        {"name": "Vercel Deployment", "status": "config present" if (BASE_DIR / 'vercel.json').exists() else "not configured", "detail": "vercel.json / api/index.py present; deploy requires Vercel auth/token.", "href": "/deployments"},
        {"name": "S3/Blob Storage", "status": "configured" if settings.blob_s3_configured else "local", "detail": f"Provider={settings.blob_provider}", "href": "/settings"},
    ]
    return _render(request, "pages/integrations.html", _ctx(
        request, "Integrations", "External services and runtime integrations detected by Web3Coders.", "integrations",
        [{"label": "Integrations"}], integrations=integrations, probes=probes, llm=llm, ai_gateway=ai,
    ))


@router.get("/api-health", response_class=HTMLResponse)
async def page_api_health(request: Request):
    from app import health as health_fn
    health_data = await health_fn()
    return _render(request, "pages/api_health.html", _ctx(
        request,
        "Health",
        "Live system status across every subsystem.",
        "api-health",
        [{"label": "Health"}],
        health=health_data,
        refresh_interval=5,
    ))


@router.get("/docs", response_class=HTMLResponse)
async def page_docs(request: Request):
    docs = []
    docs_dir = BASE_DIR / "docs"
    if docs_dir.exists():
        for p in sorted(docs_dir.glob("*.md")):
            docs.append({"name": p.name, "path": str(p.relative_to(BASE_DIR))})
    return _render(request, "pages/docs.html", _ctx(
        request, "Documentation", "Project documentation and operator references.", "documentation",
        [{"label": "Documentation"}], docs=docs,
    ))
