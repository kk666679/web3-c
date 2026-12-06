"""FastAPI application for Web3Coders.

Serves the single-page chat UI, SSE chat endpoint, and a mounted FastMCP
Streamable HTTP endpoint at `/mcp`.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
import warnings
from datetime import datetime, timezone
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

# Third-party deprecation noise from dependencies (not our code).
warnings.filterwarnings(
    "ignore",
    category=DeprecationWarning,
    module=r"fastmcp\.server\.auth\.providers\.jwt",
)
warnings.filterwarnings(
    "ignore",
    message=r".*asyncio\.iscoroutinefunction.*is deprecated.*",
    category=DeprecationWarning,
    module=r"slowapi\.extension",
)

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from ai_elements import (
    Approval,
    AttachmentData,
    ChainOfThoughtState,
    CitationCarouselState,
    CodeHighlighter,
    CommitData,
    CommitFile,
    ContextState,
    EnvVarsState,
    FileTreeState,
    GeneratedImage,
    JSXPreviewState,
    MessageBranchState,
    MicSelectorState,
    PackageInfo,
    Dependency,
    PlanState,
    QueueMessage,
    QueueMessagePart,
    QueueState,
    QueueTodo,
    ReasoningState,
    SchemaDisplayData,
    SchemaParameter,
    SchemaProperty,
    SnippetState,
    TerminalState,
    ToolState,
    Usage,
    WebPreviewState,
    accepted_visible,
    actions_visible,
    all_urls,
    audio_src,
    citation_trigger_text,
    complete_jsx_tag,
    container_visible,
    derive_tool_name,
    derive_tool_schema,
    display_value,
    dynamic_spread,
    format_frame,
    format_relative_date,
    get_attachment_label,
    get_media_category,
    media_src,
    parse_mic_label,
    format_mic_label,
    parse_stack_trace,
    provider_logo_url,
    dynamic_color_for,
    rejected_visible,
    request_visible,
    state_to_inputs,
    text_to_copy,
)
from ai_elements.stack_trace import visible_frames
from ai_elements.tool import STATUS_COLORS, STATUS_ICONS, STATUS_LABELS

from config import settings
from llm_service import MODEL_ID, WEB3_CODER_SYSTEM_PROMPT, stream_chat, get_config as get_llm_config, is_configured as llm_is_configured, describe as llm_describe
try:
    from ai_gateway.provider import ai_sdk_available, ai_sdk_enabled, get_ai_gateway_status
except Exception:
    def ai_sdk_available() -> bool:
        return False
    def ai_sdk_enabled() -> bool:
        return False
    def get_ai_gateway_status() -> dict[str, Any]:
        return {"available": False, "enabled": False, "active": False}

import integrations_probe
import repositories_scanner
from projects_store import store as projects_store

# Silence third-party deprecation emitted during FastMCP import chain.
try:
    from authlib.deprecate import AuthlibDeprecationWarning

    warnings.filterwarnings("ignore", category=AuthlibDeprecationWarning)
except Exception:
    warnings.filterwarnings(
        "ignore",
        message=r"(?s)authlib\.jose module is deprecated.*",
        category=DeprecationWarning,
    )

from mcp_server.agents.registry import get_agent as get_mcp_agent
from mcp_server.agents.registry import list_agents as list_mcp_agents
from mcp_server.agents.registry import plan_agent_task
from mcp_server.server import mcp, mcp_app
from app_pages import router as pages_router, templates as page_templates
from mcp_server.skills.registry import get_skill as get_mcp_skill
from mcp_server.skills.registry import list_skills as list_mcp_skills

# Re-apply after third-party imports: some deps install broad DeprecationWarning filters.
try:
    from authlib.deprecate import AuthlibDeprecationWarning
except Exception:
    AuthlibDeprecationWarning = DeprecationWarning
warnings.filters[:] = [
    f for f in warnings.filters
    if not (
        f[2] in (DeprecationWarning, AuthlibDeprecationWarning)
        and f[1] is None
        and f[3] is None
        and f[0] in ("default", "always")
    )
]
warnings.filterwarnings("ignore", category=AuthlibDeprecationWarning)
warnings.filterwarnings(
    "ignore",
    message=r".*asyncio\.iscoroutinefunction.*is deprecated.*",
    category=DeprecationWarning,
)

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

BASE_DIR = settings.base_dir

MAX_MESSAGE_LENGTH = settings.max_message_length
MAX_HISTORY_LENGTH = settings.max_history_length
MAX_REQUEST_BYTES = settings.max_request_bytes
CHAT_RATE_LIMIT = settings.chat_rate_limit
STARTED_AT = time.time()

DOMAIN_URL = settings.domain_url
MCP_PATH = settings.mcp_path
WEBHOOK_PATH = settings.webhook_path
CALLBACK_PATH = settings.callback_path
REDIRECT_URI = settings.redirect_uri
WEBHOOK_SECRET = settings.webhook_secret

FEATURE_FLAGS = {
    "chat_streaming": True,
    "fallback_mode": not settings.llm_configured,
    "rate_limiting": True,
    "request_size_limit": True,
    "cors": True,
    "docs": True,
    "health": True,
    "metrics": True,
    "static_files": True,
    "favicon": True,
    "mcp_server": True,
    "mcp_streamable_http": True,
    "webhooks": True,
    "oauth_callback": True,
    "async_file_io": True,
    "async_s3": settings.blob_provider == "s3",
    "ai_sdk": ai_sdk_available(),
    "ai_gateway": ai_sdk_enabled(),
}

# SSE framing — must match what the browser client expects.
SSE_DELTA_PREFIX = "data: "
SSE_DONE_FRAME = "data: [DONE]\n\n"

SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "X-Accel-Buffering": "no",  # disable proxy buffering (nginx et al.)
    "Connection": "keep-alive",
}

# --------------------------------------------------------------------------- #
# Models
# --------------------------------------------------------------------------- #

class Message(BaseModel):
    """One chat message, either from the user or the assistant."""

    role: Annotated[str, Field(pattern="^(user|assistant)$")]
    content: Annotated[str, Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)]


class ChatRequest(BaseModel):
    """A chat request containing a bounded conversation history."""

    messages: Annotated[
        list[Message],
        Field(min_length=1, max_length=MAX_HISTORY_LENGTH),
    ]


# --------------------------------------------------------------------------- #
# Middleware
# --------------------------------------------------------------------------- #

class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject oversized request bodies before FastAPI parses them."""

    def __init__(self, app, max_bytes: int, guarded_paths: set[str]) -> None:
        super().__init__(app)
        self.max_bytes = max_bytes
        self.guarded_paths = guarded_paths

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        if request.method == "POST" and request.url.path in self.guarded_paths:
            raw_len = request.headers.get("content-length")
            if raw_len is not None:
                try:
                    length = int(raw_len)
                except ValueError:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Invalid Content-Length header",
                    )
                if length > self.max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="Request too large",
                    )
        return await call_next(request)


# --------------------------------------------------------------------------- #
# App
# --------------------------------------------------------------------------- #

@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with mcp_app.lifespan(_app):
        yield


app = FastAPI(
    title="Web3Coders",
    version="1.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

cors_origins = [o.strip() for o in settings.cors_allow_origins.split(",") if o.strip()] or ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    RequestSizeLimitMiddleware,
    max_bytes=MAX_REQUEST_BYTES,
    guarded_paths={"/api/chat", MCP_PATH, WEBHOOK_PATH},
)

ACTIVITY_FILE = BASE_DIR / "data" / "activity.jsonl"


def _append_activity(event: dict[str, Any]) -> None:
    try:
        ACTIVITY_FILE.parent.mkdir(parents=True, exist_ok=True)
        event = {**event, "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")}
        with ACTIVITY_FILE.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _read_activity(limit: int = 200) -> list[dict[str, Any]]:
    if not ACTIVITY_FILE.exists():
        return []
    rows: list[dict[str, Any]] = []
    try:
        for line in ACTIVITY_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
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


METRICS: dict[str, Any] = {
    "chat_requests": 0,
    "chat_streams_completed": 0,
    "chat_errors": 0,
    "chat_delta_chunks": 0,
    "mcp_status_requests": 0,
    "webhook_requests": 0,
    "oauth_callbacks": 0,
}

# --------------------------------------------------------------------------- #
# SSE helpers
# --------------------------------------------------------------------------- #

def _sse(payload: dict) -> str:
    """Encode a JSON object as a single SSE frame."""
    return f"{SSE_DELTA_PREFIX}{json.dumps(payload, ensure_ascii=False)}\n\n"


async def _event_stream(messages: list[dict]) -> AsyncIterator[str]:
    """Adapt the LLM service's plain-text stream to SSE frames."""
    try:
        async for delta in stream_chat(messages, WEB3_CODER_SYSTEM_PROMPT):
            if delta:
                METRICS["chat_delta_chunks"] += 1
                yield _sse({"delta": delta})
        METRICS["chat_streams_completed"] += 1
    except Exception as exc:  # pragma: no cover — defensive only
        # The service already swallows expected transport errors; this
        # catches anything truly unexpected so the client sees a frame
        # instead of a dangling connection.
        METRICS["chat_errors"] += 1
        yield _sse({"error": str(exc)})
    finally:
        yield SSE_DONE_FRAME

# --------------------------------------------------------------------------- #
# Routes
# --------------------------------------------------------------------------- #

app.include_router(pages_router)


# --- LLM status -------------------------------------------------------------

@app.get("/api/llm/status")
async def llm_status() -> dict[str, Any]:
    return llm_describe()


# --- Projects CRUD ----------------------------------------------------------

class ProjectCreateRequest(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=120)]
    description: str = ""


class ProjectUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None


@app.get("/api/projects")
async def api_projects_list() -> dict[str, Any]:
    projects = [p.__dict__ for p in projects_store.list()]
    return {"status": "ok", "count": len(projects), "projects": projects}


@app.post("/api/projects")
async def api_projects_create(req: ProjectCreateRequest) -> dict[str, Any]:
    try:
        project = projects_store.create(req.name, req.description)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    _append_activity({"type": "project.created", "id": project.id, "name": project.name})
    return {"status": "ok", "project": project.__dict__, **project.__dict__}


@app.get("/api/projects/{project_id}")
async def api_projects_get(project_id: str) -> dict[str, Any]:
    project = projects_store.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "ok", "project": project.__dict__, "files": projects_store.list_files(project_id)}


@app.put("/api/projects/{project_id}")
async def api_projects_update(project_id: str, req: ProjectUpdateRequest) -> dict[str, Any]:
    try:
        project = projects_store.update(project_id, name=req.name, description=req.description)
    except KeyError:
        raise HTTPException(status_code=404, detail="Project not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    _append_activity({"type": "project.updated", "id": project.id, "name": project.name})
    return {"status": "ok", "project": project.__dict__}


@app.delete("/api/projects/{project_id}")
async def api_projects_delete(project_id: str) -> dict[str, Any]:
    try:
        projects_store.delete(project_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Project not found")
    _append_activity({"type": "project.deleted", "id": project_id})
    return {"status": "ok", "deleted": project_id}


# --- Repositories / Integrations / Activity ---------------------------------

@app.get("/api/repositories")
async def api_repositories() -> dict[str, Any]:
    repos = repositories_scanner.scan(BASE_DIR)
    return {"status": "ok", "count": len(repos), "repositories": repos}


@app.get("/api/integrations/status")
async def api_integrations_status() -> dict[str, Any]:
    return {"status": "ok", **integrations_probe.summary(), "llm": llm_describe()}


@app.get("/api/activity")
async def api_activity(limit: int = 100) -> dict[str, Any]:
    limit = max(1, min(limit, 1000))
    return {"status": "ok", "events": _read_activity(limit=limit)}


# --- Files (scoped to workspace) --------------------------------------------

def _safe_workspace_path(rel: str) -> Path:
    raw = (rel or "").strip().lstrip("/")
    target = (BASE_DIR / raw).resolve()
    base = BASE_DIR.resolve()
    if base != target and base not in target.parents:
        raise HTTPException(status_code=400, detail="Path outside workspace")
    # deny sensitive/internal dirs
    denied = {".git", ".env", "__pycache__", "node_modules"}
    parts = set(target.relative_to(base).parts)
    if parts & denied:
        raise HTTPException(status_code=400, detail="Path not allowed")
    return target


@app.get("/api/files/list")
async def api_files_list(path: str = "") -> dict[str, Any]:
    target = _safe_workspace_path(path)
    if not target.exists():
        raise HTTPException(status_code=404, detail="Path not found")
    if not target.is_dir():
        raise HTTPException(status_code=400, detail="Not a directory")
    entries = []
    for child in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
        if child.name in {".git", "node_modules", "__pycache__", ".pytest_cache", ".next"}:
            continue
        entries.append({
            "name": child.name,
            "path": str(child.relative_to(BASE_DIR)),
            "is_dir": child.is_dir(),
            "size": child.stat().st_size if child.is_file() else 0,
        })
    return {"status": "ok", "path": path, "entries": entries}


@app.get("/api/files/read")
async def api_files_read(path: str) -> dict[str, Any]:
    target = _safe_workspace_path(path)
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    if target.stat().st_size > 512 * 1024:
        raise HTTPException(status_code=413, detail="File too large")
    try:
        content = target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=415, detail="Binary file")
    return {"status": "ok", "path": path, "content": content}


class FileWriteRequest(BaseModel):
    path: Annotated[str, Field(min_length=1, max_length=500)]
    content: str


@app.post("/api/files/write")
async def api_files_write(req: FileWriteRequest) -> dict[str, Any]:
    target = _safe_workspace_path(req.path)
    if target.exists() and target.is_dir():
        raise HTTPException(status_code=400, detail="Path is a directory")
    if not target.parent.exists():
        raise HTTPException(status_code=400, detail="Parent directory does not exist")
    if len(req.content.encode("utf-8")) > 512 * 1024:
        raise HTTPException(status_code=413, detail="Content too large")
    target.write_text(req.content, encoding="utf-8")
    _append_activity({"type": "file.written", "path": req.path})
    return {"status": "ok", "path": req.path, "size": target.stat().st_size}


# --- Agent chat execution (real LLM or explicit 503) ------------------------

class AgentChatRequest(BaseModel):
    prompt: Annotated[str, Field(min_length=1, max_length=8000)]
    model: str | None = None


@app.post("/api/agents/chat/execute")
async def api_agent_chat_execute(req: AgentChatRequest) -> dict[str, Any]:
    config = get_llm_config()
    if not config:
        raise HTTPException(status_code=503, detail=llm_describe().get("reason") or "LLM not configured")
    # Use existing streaming pipeline but collect into one response for simple agent execution.
    messages = [{"role": "user", "content": req.prompt}]
    chunks: list[str] = []
    try:
        async for delta in stream_chat(messages, WEB3_CODER_SYSTEM_PROMPT):
            if delta:
                chunks.append(delta)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM request failed: {e}")
    content = "".join(chunks).strip()
    _append_activity({"type": "agent.chat", "model": req.model or config.get("model")})
    return {"status": "ok", "agent": "chat", "model": req.model or config.get("model"), "provider": config.get("provider"), "content": content}


# --- Terminal alias (backward compatible) -----------------------------------

class TerminalRunRequest(BaseModel):
    command: Annotated[str, Field(min_length=1, max_length=500)]


@app.post("/api/terminal/run")
async def api_terminal_run(req: TerminalRunRequest) -> dict[str, Any]:
    result = _run_allowed_command(req.command)
    status = 200 if result.get("ok") else 400
    _append_activity({"type": "terminal.run", "command": req.command, "ok": bool(result.get("ok"))})
    return JSONResponse(status_code=status, content={"status": status, **result})


async def _render_mcp_page(request: Request):
    from mcp_server.agents.registry import list_agents as list_mcp_agents
    from mcp_server.skills.registry import list_skills as list_mcp_skills
    return page_templates.TemplateResponse(request, "pages/mcp.html", {
        "request": request,
        "title": "MCP",
        "description": "FastMCP server status, tools, resources, prompts, and connection details.",
        "active": "mcp",
        "breadcrumbs": [{"label": "MCP"}],
        "settings": settings,
        "mcp_path": settings.mcp_path,
        "mcp_url": settings.mcp_url,
        "agents": list_mcp_agents(),
        "skills": list_mcp_skills(),
    })


@app.api_route(MCP_PATH, methods=["GET", "POST", "OPTIONS", "HEAD", "DELETE"], include_in_schema=False)
async def mcp_page(request: Request):
    """Browser-facing MCP page / JSON info; delegate MCP protocol to mounted app."""
    accept = (request.headers.get("accept") or "").lower()
    if request.method == "GET" and "text/html" in accept:
        return await _render_mcp_page(request)
    if request.method == "GET" and "application/json" in accept:
        base = DOMAIN_URL.rstrip("/")
        return JSONResponse({
            "status": "ok",
            "name": "web3coders-mcp",
            "transport": "streamable-http",
            "path": MCP_PATH,
            "url": f"{base}{MCP_PATH}/",
            "message": "Use an MCP-compatible client against the mounted endpoint.",
        })
    # Delegate protocol traffic (POST initialize etc.) to mounted FastMCP app.
    body = await request.body()
    sent = False
    response_status = 200
    response_headers: list[tuple[bytes, bytes]] = []
    body_parts: list[bytes] = []

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        nonlocal response_status, response_headers
        if message["type"] == "http.response.start":
            response_status = message.get("status", 200)
            response_headers = list(message.get("headers", []))
        elif message["type"] == "http.response.body":
            body_parts.append(message.get("body", b""))

    scope = dict(request.scope)
    scope["path"] = "/"
    scope["raw_path"] = b"/"
    await mcp_app(scope, receive, send)
    headers = {}
    for k, v in response_headers:
        key = k.decode("latin-1") if isinstance(k, (bytes, bytearray)) else str(k)
        val = v.decode("latin-1") if isinstance(v, (bytes, bytearray)) else str(v)
        if key.lower() in {"content-length", "transfer-encoding", "connection"}:
            continue
        headers[key] = val
    return Response(content=b"".join(body_parts), status_code=response_status, headers=headers)


async def _call_asgi(asgi_app, scope, request: Request):
    """Call an ASGI app and return a StreamingResponse/Response."""
    from starlette.responses import StreamingResponse, Response as StarletteResponse

    body = await request.body()
    receive_messages = [{"type": "http.request", "body": body, "more_body": False}]
    receive_index = 0

    async def receive():
        nonlocal receive_index
        if receive_index < len(receive_messages):
            msg = receive_messages[receive_index]
            receive_index += 1
            return msg
        # client disconnect / no more body
        return {"type": "http.disconnect"}

    response_started = {}
    body_parts: list[bytes] = []

    async def send(message):
        if message["type"] == "http.response.start":
            response_started["status"] = message.get("status", 200)
            response_started["headers"] = list(message.get("headers", []))
        elif message["type"] == "http.response.body":
            body_parts.append(message.get("body", b""))

    await asgi_app(scope, receive, send)
    status_code = response_started.get("status", 200)
    raw_headers = response_started.get("headers", [])
    # Decode headers, skip hop-by-hop/content-length duplicates
    headers = {}
    for k, v in raw_headers:
        key = k.decode("latin-1") if isinstance(k, (bytes, bytearray)) else str(k)
        val = v.decode("latin-1") if isinstance(v, (bytes, bytearray)) else str(v)
        if key.lower() in {"content-length", "transfer-encoding", "connection"}:
            continue
        headers[key] = val
    content = b"".join(body_parts)
    return StarletteResponse(content=content, status_code=status_code, headers=headers)


@app.post("/api/chat")
@limiter.limit(CHAT_RATE_LIMIT)
async def chat(request: Request, req: ChatRequest) -> StreamingResponse:
    """Stream an assistant reply as Server-Sent Events."""
    METRICS["chat_requests"] += 1
    history = [{"role": m.role, "content": m.content} for m in req.messages]
    return StreamingResponse(
        _event_stream(history),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


@app.get("/api/health")
async def health() -> dict[str, Any]:
    """Liveness/readiness probe with per-subsystem checks."""
    started = time.perf_counter()
    checks: dict[str, dict[str, Any]] = {}

    def check(name: str, ok: bool, critical: bool = False, **detail: Any) -> None:
        checks[name] = {"ok": bool(ok), "critical": bool(critical), **detail}

    try:
        from ai_elements import ReasoningState  # noqa: F401
        check("ai_elements", True, critical=True, detail="import ok")
    except Exception as e:
        check("ai_elements", False, critical=True, error=str(e))

    try:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        probe = settings.data_dir / ".health-write-probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        check("workspace", True, critical=True, path=str(settings.data_dir), writable=True)
    except Exception as e:
        check("workspace", False, critical=True, path=str(settings.data_dir), error=str(e))

    try:
        projects = projects_store.list()
        check("projects", True, critical=True, count=len(projects), store=str(projects_store.root))
    except Exception as e:
        check("projects", False, critical=True, error=str(e))

    try:
        ACTIVITY_FILE.parent.mkdir(parents=True, exist_ok=True)
        check("activity_log", True, critical=False, path=str(ACTIVITY_FILE), exists=ACTIVITY_FILE.exists())
    except Exception as e:
        check("activity_log", False, critical=False, error=str(e))

    serverless = bool(os.getenv("VERCEL"))
    if serverless:
        check("terminal", False, critical=False, status="disabled", reason="serverless runtime")
    else:
        check("terminal", True, critical=False, status="available", allowlisted=4)

    llm = llm_describe()
    check("llm", bool(llm.get("configured")), critical=False,
          status="configured" if llm.get("configured") else "not_configured",
          provider=llm.get("provider"), model=llm.get("model"), reason=llm.get("reason"))

    check("mcp", True, critical=False, status="mounted", path=MCP_PATH, transport="streamable-http")

    try:
        git_version = subprocess.run(["git", "--version"], capture_output=True, text=True, timeout=2)
        git_ok = git_version.returncode == 0
        check("git", git_ok, critical=False, version=(git_version.stdout or git_version.stderr).strip())
    except Exception as e:
        check("git", False, critical=False, error=str(e))

    try:
        _ = settings.model_dump() if hasattr(settings, "model_dump") else settings.__dict__
        check("settings", True, critical=False, source="config.py/.env")
    except Exception as e:
        check("settings", False, critical=False, error=str(e))

    check("python", True, critical=False, version=sys.version.split()[0])

    critical_failures = [name for name, c in checks.items() if c.get("critical") and not c.get("ok")]
    overall = "ok" if not critical_failures else "degraded"
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)

    return {
        "status": overall,
        "version": "0.1.0",
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "elapsed_ms": elapsed_ms,
        "serverless": serverless,
        "checks": checks,
        "model": MODEL_ID,
        "uptime_s": round(time.time() - STARTED_AT, 2),
        "domain": DOMAIN_URL,
        "mcp": {"enabled": True, "path": MCP_PATH, "transport": "streamable-http"},
        "storage": {
            "blob_provider": settings.blob_provider,
            "data_dir": str(settings.data_dir),
            "s3_bucket_configured": bool(settings.s3_bucket),
            "s3_region": settings.s3_region,
            "s3_endpoint_configured": bool(settings.s3_endpoint_url),
        },
        "features": FEATURE_FLAGS,
    }


@app.get("/api/config")
async def config() -> dict[str, Any]:
    """Public runtime configuration for UI/clients."""
    base = DOMAIN_URL.rstrip("/")
    return {
        "model": MODEL_ID,
        "domain": DOMAIN_URL,
        "mcp": {
            "enabled": True,
            "path": MCP_PATH,
            "url": f"{base}{MCP_PATH}",
            "transport": "streamable-http",
        },
        "webhook": {
            "enabled": True,
            "path": WEBHOOK_PATH,
            "url": f"{base}{WEBHOOK_PATH}",
            "secret_configured": bool(WEBHOOK_SECRET),
        },
        "oauth": {
            "callback_path": CALLBACK_PATH,
            "redirect_uri": REDIRECT_URI,
        },
        "storage": {
            "blob_provider": settings.blob_provider,
            "data_dir": str(settings.data_dir),
            "s3_bucket_configured": bool(settings.s3_bucket),
            "s3_region": settings.s3_region,
            "s3_endpoint_configured": bool(settings.s3_endpoint_url),
            "s3_prefix": settings.s3_prefix,
        },
        "ai_gateway": get_ai_gateway_status(),
        "features": {**FEATURE_FLAGS, "ui_components": True, "ai_sdk": ai_sdk_available(), "ai_gateway": ai_sdk_enabled()},
        "ui_components": {
            "catalog_url": f"{base}/api/ui/components",
            "preview_url": f"{base}/ui/components",
        },
        "limits": {
            "max_message_length": MAX_MESSAGE_LENGTH,
            "max_history_length": MAX_HISTORY_LENGTH,
            "max_request_bytes": MAX_REQUEST_BYTES,
            "chat_rate_limit": CHAT_RATE_LIMIT,
        },
    }


async def _mcp_component_names(component_type: str) -> list[str]:
    """Return MCP component names across FastMCP 2.x and 4.x API shapes."""
    # FastMCP 4.x: list_* -> Sequence[component objects]
    list_method = getattr(mcp, f"list_{component_type}", None)
    if callable(list_method):
        items = await list_method()
        names: list[str] = []
        for item in items:
            name = (
                getattr(item, "name", None)
                or getattr(item, "uri", None)
                or getattr(item, "uri_template", None)
            )
            if name is not None:
                names.append(str(name))
        return sorted(set(names))

    # FastMCP 2.x: get_* -> dict-like mapping
    get_method = getattr(mcp, f"get_{component_type}", None)
    if callable(get_method):
        items = await get_method()
        if isinstance(items, dict):
            return sorted(str(k) for k in items.keys())
        return sorted(str(getattr(i, "name", i)) for i in items)
    return []


@app.get("/api/mcp/status")
async def mcp_status() -> dict[str, Any]:
    """MCP capability summary for UI and operators."""
    METRICS["mcp_status_requests"] += 1
    tools = await _mcp_component_names("tools")
    resources = await _mcp_component_names("resources")
    templates = await _mcp_component_names("resource_templates")
    prompts = await _mcp_component_names("prompts")
    base = DOMAIN_URL.rstrip("/")
    return {
        "status": "ok",
        "domain": DOMAIN_URL,
        "path": MCP_PATH,
        "url": f"{base}{MCP_PATH}",
        "transport": "streamable-http",
        "webhook_url": f"{base}{WEBHOOK_PATH}",
        "callback_url": REDIRECT_URI,
        "tools": tools,
        "resources": resources,
        "resource_templates": templates,
        "prompts": prompts,
        "agents": [a["name"] for a in list_mcp_agents()],
        "skills": [s["name"] for s in list_mcp_skills()],
    }


@app.get("/api/agents")
async def agents_index() -> dict[str, Any]:
    """List MCP agents available to Web3Coders."""
    agents = list_mcp_agents()
    return {"status": "ok", "count": len(agents), "agents": agents}


@app.get("/api/agents/{name}")
async def agent_detail(name: str) -> dict[str, Any]:
    agent = get_mcp_agent(name)
    if agent is None:
        raise HTTPException(status_code=404, detail=f"Agent not found: {name}")
    return {"status": "ok", "agent": agent}


@app.get("/api/skills")
async def skills_index() -> dict[str, Any]:
    """List MCP skills available to Web3Coders."""
    skills = list_mcp_skills()
    return {"status": "ok", "count": len(skills), "skills": skills}


@app.get("/api/skills/{name}")
async def skill_detail(name: str) -> dict[str, Any]:
    skill = get_mcp_skill(name)
    if skill is None:
        raise HTTPException(status_code=404, detail=f"Skill not found: {name}")
    return {"status": "ok", "skill": skill}


class AgentPlanRequest(BaseModel):
    task: Annotated[str, Field(min_length=1, max_length=4000)]
    agent: str | None = None


@app.post("/api/agents/plan")
async def agent_plan(req: AgentPlanRequest) -> dict[str, Any]:
    """Return a recommended agent/skills/tools plan for a task."""
    plan = plan_agent_task(req.task, preferred_agent=req.agent)
    if not plan.get("ok"):
        raise HTTPException(status_code=400, detail=plan)
    return {"status": "ok", **plan}


@app.post(WEBHOOK_PATH)
@limiter.limit(CHAT_RATE_LIMIT)
async def mcp_webhook(request: Request) -> dict[str, Any]:
    """Receive MCP/webhook events. Configure a shared secret for production."""
    METRICS["webhook_requests"] += 1
    if WEBHOOK_SECRET:
        provided = request.headers.get("x-webhook-secret", "")
        if provided != WEBHOOK_SECRET:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook secret")
    content_type = request.headers.get("content-type", "")
    payload: Any
    if "application/json" in content_type:
        try:
            payload = await request.json()
        except Exception:
            payload = {"raw": (await request.body()).decode(errors="replace")}
    else:
        payload = {"raw": (await request.body()).decode(errors="replace")}
    return {"status": "accepted", "path": WEBHOOK_PATH, "received": bool(payload)}


@app.get(CALLBACK_PATH)
async def oauth_callback(code: str | None = None, state: str | None = None, error: str | None = None) -> dict[str, Any]:
    """OAuth callback endpoint for MCP/client integrations."""
    METRICS["oauth_callbacks"] += 1
    return {
        "status": "ok" if not error else "error",
        "callback": CALLBACK_PATH,
        "redirect_uri": REDIRECT_URI,
        "code_received": bool(code),
        "state": state,
        "error": error,
    }



def _ui_component_catalog() -> dict[str, Any]:
    """Build a serializable preview of reusable AI Elements components.

    Uses pure ai_elements state/models (no Flet/Desktop dependency) so the
    FastAPI app can expose component contracts to any renderer.
    """
    reasoning = ReasoningState(is_streaming=True, default_open=True)
    trace = parse_stack_trace(
        "TypeError: Cannot read properties of undefined (reading 'foo')\n"
        "    at renderButton (src/button.tsx:12:5)\n"
        "    at Array.map (<anonymous>)\n"
        "    at renderApp (src/app.tsx:8:3)\n"
        "    at node:internal/main/run_main_module:23:47"
    )
    terminal = TerminalState()
    terminal.append("$ npm test\n")
    terminal.append("running 42 tests...\n")
    terminal.append("ok\n")
    queue = QueueState(
        messages=[
            QueueMessage(id="m1", parts=[QueueMessagePart(type="text", text="Audit the contract")]),
            QueueMessage(id="m2", parts=[QueueMessagePart(type="text", text="Summarize findings")]),
        ],
        todos=[
            QueueTodo(id="t1", title="Run static audit", status="completed"),
            QueueTodo(id="t2", title="Check Shariah constraints", status="in_progress"),
            QueueTodo(id="t3", title="Write report", status="pending"),
        ],
    )
    plan = PlanState(is_streaming=False, is_open=True)
    web_preview = WebPreviewState(default_url="https://web3coders.vercel.app")

    return {
        "status": "ok",
        "architecture": {
            "logic_package": "ai_elements",
            "renderer_package": "flet_app",
            "web_adapter": "app.py:/api/ui/components",
            "notes": [
                "ai_elements contains pure-Python state/parsers/builders with no UI dependency.",
                "flet_app contains Flet visual controls that consume ai_elements state.",
                "FastAPI exposes component contracts so web/desktop renderers share the same model.",
            ],
        },
        "components": [
            {
                "name": "file_tree",
                "renderer": "flet_app.file_tree.FileTree",
                "state": "ai_elements.file_tree.FileTreeState",
                "preview": {
                    "default_expanded": ["src", "src/components"],
                    "selected_path": "src/app.tsx",
                    "tree": [
                        {"type": "folder", "path": "src", "name": "src", "children": [
                            {"type": "folder", "path": "src/components", "name": "components", "children": [
                                {"type": "file", "path": "src/components/button.tsx", "name": "button.tsx"},
                                {"type": "file", "path": "src/components/card.tsx", "name": "card.tsx"},
                            ]},
                            {"type": "file", "path": "src/app.tsx", "name": "app.tsx"},
                        ]},
                        {"type": "file", "path": "package.json", "name": "package.json"},
                    ],
                },
            },
            {
                "name": "reasoning",
                "renderer": "flet_app.reasoning.Reasoning",
                "state": "ai_elements.reasoning.ReasoningState",
                "preview": {
                    "is_open": reasoning.is_open,
                    "is_streaming": reasoning.is_streaming,
                    "message": reasoning.thinking_message(),
                    "content": "I should first inspect the package.json to understand dependencies.",
                },
            },
            {
                "name": "tool",
                "renderer": "flet_app.tool.Tool",
                "state": "ai_elements.tool (stateless helpers)",
                "preview": {
                    "type": "tool-search",
                    "state": "output-available",
                    "name": derive_tool_name("tool-search"),
                    "labels": STATUS_LABELS,
                    "icons": STATUS_ICONS,
                    "colors": STATUS_COLORS,
                    "input": {"q": "react hooks"},
                    "output": {"results": ["useState", "useEffect"]},
                },
            },
            {
                "name": "stack_trace",
                "renderer": "web/flet adapter",
                "state": "ai_elements.stack_trace.parse_stack_trace",
                "preview": {
                    "error_type": trace.error_type,
                    "error_message": trace.error_message,
                    "frames": [format_frame(f) for f in visible_frames(trace)],
                },
            },
            {
                "name": "terminal",
                "renderer": "web/flet adapter",
                "state": "ai_elements.terminal.TerminalState",
                "preview": {"output": terminal.output, "is_streaming": terminal.is_streaming},
            },
            {
                "name": "queue",
                "renderer": "web/flet adapter",
                "state": "ai_elements.queue.QueueState",
                "preview": {
                    "messages": [{"id": m.id, "text": " ".join(p.text for p in m.parts if p.text)} for m in queue.messages],
                    "todos": [t.__dict__ for t in queue.todos],
                    "section_open": queue.section_open,
                },
            },
            {
                "name": "plan",
                "renderer": "web/flet adapter",
                "state": "ai_elements.plan.PlanState",
                "preview": {"is_streaming": plan.is_streaming, "is_open": plan.is_open},
            },
            {
                "name": "web_preview",
                "renderer": "web/flet adapter",
                "state": "ai_elements.web_preview.WebPreviewState",
                "preview": {"url": web_preview.url, "console_open": web_preview.console_open},
            },
            {
                "name": "open_in_chat",
                "renderer": "web/flet adapter",
                "state": "ai_elements.open_in_chat",
                "preview": {"urls": all_urls("Explain this Solidity contract")},
            },
            {
                "name": "chain_of_thought",
                "renderer": "flet_app.chain_of_thought.ChainOfThought",
                "state": "ai_elements.chain_of_thought.ChainOfThoughtState",
                "preview": {
                    "is_open": ChainOfThoughtState(default_open=True).is_open,
                    "steps": [
                        {"label": "Inspect request", "status": "complete"},
                        {"label": "Map contract surface", "status": "complete"},
                        {"label": "Draft finding", "status": "active"},
                    ],
                },
            },
            {
                "name": "commit",
                "renderer": "flet_app.commit.Commit",
                "state": "ai_elements.commit.CommitData",
                "preview": {
                    "hash": "405c215",
                    "message": "fix(dataset): store parquet artifacts as regular files",
                    "relative_time": format_relative_date(0, now=86400),
                    "files": [
                        {"path": "plugin/Web3-Dataset/train.parquet", "status": "modified", "additions": 1, "deletions": 1},
                        {"path": ".gitattributes", "status": "modified", "additions": 1, "deletions": 1},
                    ],
                },
            },
            {
                "name": "confirmation",
                "renderer": "web/flet adapter",
                "state": "ai_elements.confirmation",
                "preview": {
                    "approval_requested_visible": request_visible("approval-requested"),
                    "actions_visible": actions_visible("approval-requested"),
                    "accepted_visible": accepted_visible("approval-responded", Approval(id="a1", approved=True)),
                    "rejected_visible": rejected_visible("output-denied", Approval(id="a2", approved=False, reason="Denied")),
                },
            },
            {
                "name": "context",
                "renderer": "web/flet adapter",
                "state": "ai_elements.context.ContextState",
                "preview": (lambda c: {
                    "used_tokens": c.used_tokens,
                    "max_tokens": c.max_tokens,
                    "used_percent": c.used_percent,
                    "used_compact": c.used_compact,
                    "total_compact": c.total_compact,
                    "cost_total": c.cost_total(),
                })(ContextState(used_tokens=12_345, max_tokens=128_000, model_id="qwen", usage=Usage(input_tokens=9000, output_tokens=3345))),
            },
            {
                "name": "attachments",
                "renderer": "web/flet adapter",
                "state": "ai_elements.attachments",
                "preview": {
                    "label": get_attachment_label(AttachmentData(id="1", type="file", media_type="image/png", filename="diagram.png")),
                    "category": get_media_category(AttachmentData(id="1", type="file", media_type="image/png", filename="diagram.png")),
                },
            },
            {
                "name": "environment_variables",
                "renderer": "web/flet adapter",
                "state": "ai_elements.environment_variables.EnvVarsState",
                "preview": {
                    "masked": display_value("supersecret", show=False),
                    "visible": display_value("supersecret", show=True),
                    "export": text_to_copy("API_KEY", "supersecret", "export"),
                },
            },
            {
                "name": "code_block",
                "renderer": "web/flet adapter",
                "state": "ai_elements.code_block.CodeHighlighter",
                "preview": {
                    "raw_tokens": len(CodeHighlighter.raw_tokens("function hello() { return 1; }").tokens),
                    "language": "javascript",
                },
            },
            {
                "name": "agent_schema",
                "renderer": "web/flet adapter",
                "state": "ai_elements.agent.derive_tool_schema",
                "preview": {
                    "selected_schema": derive_tool_schema({"jsonSchema": {"type": "object", "properties": {"q": {"type": "string"}}}}),
                },
            },
            {
                "name": "audio_player",
                "renderer": "web/flet adapter",
                "state": "ai_elements.audio_player.audio_src",
                "preview": {"src": audio_src(src="https://example.com/demo.mp3")},
            },
            {
                "name": "image",
                "renderer": "web/flet adapter",
                "state": "ai_elements.image.GeneratedImage",
                "preview": {"src_prefix": GeneratedImage(base64='AAA', media_type='image/png', alt='demo').src[:22], "alt": "demo"},
            },
            {
                "name": "inline_citation",
                "renderer": "flet_app.inline_citation.InlineCitationCarousel",
                "state": "ai_elements.inline_citation.CitationCarouselState",
                "preview": {
                    "trigger": citation_trigger_text(["https://a.com/x", "https://b.com/y"]),
                    "page": (lambda s: (s.next(), s.label)[1])(CitationCarouselState(total=2)),
                },
            },
            {
                "name": "jsx_preview",
                "renderer": "web/flet adapter",
                "state": "ai_elements.jsx_preview.JSXPreviewState",
                "preview": {
                    "input": "<div><span>hi",
                    "completed": complete_jsx_tag("<div><span>hi"),
                    "streaming_display": JSXPreviewState(is_streaming=True).processed("<Card><Title>Hello"),
                },
            },
            {
                "name": "message",
                "renderer": "flet_app.message.MessageBranch",
                "state": "ai_elements.message.MessageBranchState",
                "preview": (lambda s: {"page": s.page_label, "selector_visible": s.selector_visible, "next": (s.next(), s.page_label)[1]})(MessageBranchState(total=3)),
            },
            {
                "name": "mic_selector",
                "renderer": "web/flet adapter",
                "state": "ai_elements.mic_selector.MicSelectorState",
                "preview": {"parsed_label": parse_mic_label("Headset (1234:ABCD)"), "default": MicSelectorState().display_value()},
            },
            {
                "name": "model_selector",
                "renderer": "web/flet adapter",
                "state": "ai_elements.model_selector.provider_logo_url",
                "preview": {"logo_url": provider_logo_url("openai")},
            },
            {
                "name": "package_info",
                "renderer": "flet_app.package_info.PackageInfoCard",
                "state": "ai_elements.package_info.PackageInfo",
                "preview": {
                    "name": "fastmcp",
                    "current_version": "2.14.7",
                    "new_version": "4.2.7",
                    "change_type": "major",
                    "has_version_change": PackageInfo(name="fastmcp", current_version="2.14.7", new_version="4.2.7").has_version_change,
                },
            },
            {
                "name": "persona",
                "renderer": "web/flet adapter",
                "state": "ai_elements.persona.state_to_inputs",
                "preview": {
                    "inputs": state_to_inputs("thinking"),
                    "dark_color": dynamic_color_for("halo", "dark"),
                },
            },
            {
                "name": "shimmer",
                "renderer": "web/flet adapter",
                "state": "ai_elements.shimmer.dynamic_spread",
                "preview": {"text": "Generating response", "spread": dynamic_spread("Generating response", 2)},
            },
            {
                "name": "media_src",
                "renderer": "web/flet adapter",
                "state": "ai_elements._media.media_src",
                "preview": {"src": media_src(media_type="audio/wav", base64_data="AAA")},
            },
            {
                "name": "schema_display",
                "renderer": "web/flet adapter",
                "state": "ai_elements.schema_display.SchemaDisplayData",
                "preview": {"method": "POST", "path": "/api/chat", "params": 1, "response_fields": 2},
            },
            {
                "name": "snippet",
                "renderer": "web/flet adapter",
                "state": "ai_elements.snippet.SnippetState",
                "preview": {"code": "forge test -vvv", "prefix": "$"},
            },
        ],
    }


@app.get("/api/ui/components")
async def ui_components() -> dict[str, Any]:
    """Reusable AI Elements component catalog for web/desktop renderers."""
    return _ui_component_catalog()


def _html_escape(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )



# ---------------------------------------------------------------------------
# Interactive AI Elements demo state (used by web UI)
# ---------------------------------------------------------------------------
_demo_reasoning = ReasoningState(is_streaming=True, default_open=True)
_demo_reasoning_text = "Inspecting the request, selecting component states, then wiring them into the UI."
_demo_plan = PlanState(is_streaming=True, is_open=True)
_demo_queue = QueueState(
    messages=[
        QueueMessage(id="q1", parts=[QueueMessagePart(type="text", text="Port remaining AI Elements")]),
        QueueMessage(id="q2", parts=[QueueMessagePart(type="text", text="Wire interactive preview into web UI")]),
    ],
    todos=[
        QueueTodo(id="t1", title="Export component states", status="completed"),
        QueueTodo(id="t2", title="Render interactive demos", status="in_progress"),
        QueueTodo(id="t3", title="Verify endpoints", status="pending"),
    ],
)
_demo_terminal = TerminalState()
_demo_terminal.append("$ python -m pytest -q\n4 passed in 2.81s\n")
_demo_message = MessageBranchState(total=3)
_demo_carousel = CitationCarouselState(total=3)
_demo_confirmation = {"state": "approval-requested"}
_demo_env = EnvVarsState(default_show_values=False)
_demo_env_values = {"OPENAI_API_KEY": "sk-demo-1234", "RPC_URL": "https://rpc.example"}
_demo_mic = MicSelectorState(devices=[])
_demo_mic_manual = [
    {"device_id": "default", "label": "MacBook Pro Microphone (Built-in)", "kind": "audioinput"},
    {"device_id": "usb-1", "label": "USB Condenser (1234:ABCD)", "kind": "audioinput"},
]
_demo_context = ContextState(
    used_tokens=4100,
    max_tokens=128000,
    usage=Usage(input_tokens=3200, output_tokens=900, cached_input_tokens=400),
    model_id="gpt-4o",
)
_demo_snippet = {"code": "forge test -vvv", "prefix": "$"}
_demo_tool = {"type": "tool-search", "state": "output-available", "input": {"q": "react hooks"}, "output": {"results": ["useState", "useEffect"]}}
_demo_web_preview = WebPreviewState(default_url="http://localhost:3000")
_demo_web_logs = [
    {"level": "log", "message": "preview connected", "ts": "10:24:01"},
    {"level": "warn", "message": "slow rpc response (420ms)", "ts": "10:24:03"},
]
_demo_schema = SchemaDisplayData(
    method="POST",
    path="/api/chat",
    description="Stream assistant response deltas",
    parameters=[
        SchemaParameter(name="messages", type="array", required=True, location="body", description="Conversation history"),
    ],
    request_body=[],
    response_body=[
        SchemaProperty(name="delta", type="string", required=False, description="Incremental token"),
        SchemaProperty(name="error", type="string", required=False, description="Error message"),
    ],
)
_demo_package = PackageInfo(name="fastmcp", current_version="2.14.7", new_version="4.2.7", change_type="major", description="FastMCP server framework")
_demo_image = GeneratedImage(base64="iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB", media_type="image/png", alt="Generated preview")
_demo_jsx = JSXPreviewState(is_streaming=True)
_demo_model = {"provider": "openai", "model": "gpt-4o"}
_demo_persona = {"variant": "halo", "state": "listening"}
_demo_sources = [
    {"title": "AI Elements state model", "url": "https://a.com/docs/state", "host": "a.com"},
    {"title": "Flet renderer mapping", "url": "https://b.com/flet", "host": "b.com"},
    {"title": "FastAPI integration", "url": "https://docs.local/app", "host": "docs.local"},
]
_demo_chain_steps = [
    {"label": "Search contracts", "status": "complete", "description": "Found Murabaha.sol and Escrow.sol"},
    {"label": "Apply waiver patch", "status": "active", "description": "Editing payWithLateFee() path"},
    {"label": "Run tests", "status": "pending", "description": "pytest + compile checks"},
]
_demo_active_file = "contracts/Murabaha.sol"
_demo_code = {
    "language": "solidity",
    "code": "function payWithLateFee() external payable {\n    // surplus refunded in same tx\n}",
}
_demo_test_results = {"passed": 4, "failed": 0, "total": 4, "last_run": "pytest -q", "status": "passed", "output": "4 passed"}
_demo_sandbox = {"status": "ready", "runtime": "python3.14", "port": 3000}
_demo_stack = {"error": "No runtime errors", "frames": []}

_demo_commit = CommitData(
    hash="405c215",
    message="fix(dataset): store parquet artifacts as regular files",
    author_initials="DK",
    timestamp=time.time() - 3600 * 5,
    files=[
        CommitFile(path="plugin/Web3-Dataset/.gitattributes", status="modified", additions=1, deletions=1),
        CommitFile(path="plugin/Web3-Dataset/data/train.parquet", status="modified", additions=12, deletions=0),
    ],
)
_demo_attachments = [
    AttachmentData(id="a1", type="file", media_type="text/plain", filename="deploy.log", url=""),
    AttachmentData(id="a2", type="file", media_type="image/png", filename="receipt.png", url=""),
    AttachmentData(id="a3", type="file", media_type="application/json", filename="trace.json", url=""),
]
_demo_attachment_sizes = {"a1": 2457, "a2": 188416, "a3": 8294}




def _demo_state() -> dict[str, Any]:
    env_values = {k: display_value(v, show=_demo_env.values_visible) for k, v in _demo_env_values.items()}
    pct = (_demo_context.used_tokens / _demo_context.max_tokens * 100) if _demo_context.max_tokens else 0.0
    jsx_source = "<Card><Title>Hello"
    return {
        "reasoning": {"is_open": _demo_reasoning.is_open, "is_streaming": _demo_reasoning.is_streaming, "content": _demo_reasoning_text},
        "plan": {"is_open": _demo_plan.is_open, "is_streaming": _demo_plan.is_streaming},
        "queue": {
            "count": len(_demo_queue.messages),
            "messages": [{"text": "".join((p.text or "") for p in m.parts if p.type == "text")} for m in _demo_queue.messages],
            "todos": [{"title": t.title, "status": t.status, "description": t.description} for t in _demo_queue.todos],
        },
        "terminal": {"output": _demo_terminal.output, "is_streaming": _demo_terminal.is_streaming, "status": ("streaming" if _demo_terminal.is_streaming else "idle")},
        "message": {"page": _demo_message.page_label, "index": _demo_message.current, "total": _demo_message.total},
        "carousel": {"label": _demo_carousel.label, "index": _demo_carousel.current, "total": _demo_carousel.total},
        "sources": _demo_sources,
        "confirmation": _demo_confirmation,
        "env": {"values": env_values, "show_values": _demo_env.values_visible},
        "mic": {"devices": _demo_mic_manual, "value": _demo_mic.value, "display": (_demo_mic.display_value() if _demo_mic.value is None else next((format_mic_label(d['label']) for d in _demo_mic_manual if d['device_id']==_demo_mic.value), _demo_mic.display_value()))},
        "context": {"total": _demo_context.used_tokens, "percent": pct, "cost": 0.0},
        "snippet": _demo_snippet,
        "tool": {
            **_demo_tool,
            "name": derive_tool_name(_demo_tool["type"], _demo_tool.get("tool_name")),
        },
        "web_preview": {"url": _demo_web_preview.url, "console_open": _demo_web_preview.console_open, "logs": _demo_web_logs},
        "schema": {
            "method": _demo_schema.method,
            "path": _demo_schema.path,
            "description": _demo_schema.description,
            "parameters": [{"name": p.name, "type": p.type, "required": p.required, "location": p.location, "description": p.description} for p in _demo_schema.parameters],
            "request_body": [{"name": p.name, "type": p.type, "required": p.required, "description": p.description} for p in _demo_schema.request_body],
            "response_fields": [{"name": p.name, "type": p.type, "required": p.required, "description": p.description} for p in _demo_schema.response_body],
        },
        "package": {
            "name": _demo_package.name,
            "current_version": _demo_package.current_version,
            "new_version": _demo_package.new_version,
            "change_type": _demo_package.change_type,
            "description": _demo_package.description,
        },
        "image": {"src": _demo_image.src, "alt": _demo_image.alt or "generated"},
        "jsx_preview": {
            "source": jsx_source,
            "processed": complete_jsx_tag(jsx_source),
            "is_streaming": _demo_jsx.is_streaming,
        },
        "model": {"provider": _demo_model["provider"], "model": _demo_model["model"], "logo": provider_logo_url(_demo_model["provider"])},
        "persona": {"variant": _demo_persona["variant"], "state": _demo_persona["state"], "inputs": state_to_inputs(_demo_persona["state"])},
        "chain": _demo_chain_steps,
        "commit": {
            "hash": _demo_commit.hash,
            "message": _demo_commit.message,
            "author": _demo_commit.author_initials,
            "timestamp": _demo_commit.timestamp,
            "files": [{"path": f.path, "status": f.status, "additions": f.additions, "deletions": f.deletions} for f in _demo_commit.files],
        },
        "attachments": [
            {"id": a.id, "name": (a.filename or a.id), "type": (a.media_type or a.type), "size": _demo_attachment_sizes.get(a.id, 0), "category": get_media_category(a), "label": get_attachment_label(a)}
            for a in _demo_attachments
        ],
        "audio": {"src": audio_src(src="https://example.com/demo.mp3")},
        "open_in_chat": {"providers": all_urls("Explain this Murabaha contract")},
        "stack_trace": _demo_stack,
        "file_tree": {"expanded": ["contracts", "scripts", "app"], "selected": _demo_active_file},
        "code_block": {"language": _demo_code["language"], "code": _demo_code["code"], "file": _demo_active_file},
        "agent": {"tool": "web_search", "schema_keys": list((derive_tool_schema({"inputSchema": {"type":"object","properties":{"q":{"type":"string"}}}}) or {}).keys())},
        "shimmer": {"text": "Generating response", "spread": dynamic_spread("Generating response", 2)},
        "sandbox": _demo_sandbox,
        "test_results": _demo_test_results,
        "context_extra": {"used_compact": _demo_context.used_compact, "total_compact": _demo_context.total_compact, "used_percent_label": _demo_context.used_percent},
    }


@app.get("/api/ui/demo/state")
async def ui_demo_state() -> dict[str, Any]:
    return _demo_state()


def _run_allowed_command(command: str) -> dict[str, Any]:
    allowed = {
        "pytest -q": ["python", "-m", "pytest", "-q"],
        "python -m pytest -q": ["python", "-m", "pytest", "-q"],
        "python -m compileall app.py": ["python", "-m", "compileall", "app.py"],
        "python -m compileall app.py api/index.py mcp_server ai_elements flet_app": [
            "python", "-m", "compileall", "app.py", "api/index.py", "mcp_server", "ai_elements", "flet_app"
        ],
    }
    cmd = command.strip()
    argv = allowed.get(cmd)
    if argv is None:
        return {"ok": False, "command": cmd, "error": "Command not allowed", "allowed": list(allowed.keys())}
    try:
        proc = subprocess.run(argv, cwd=str(BASE_DIR), capture_output=True, text=True, timeout=60)
        out = (proc.stdout or "") + (("\n" + proc.stderr) if proc.stderr else "")
        out = out.strip()
        return {
            "ok": proc.returncode == 0,
            "command": cmd,
            "returncode": proc.returncode,
            "output": out[-4000:],
        }
    except Exception as exc:
        return {"ok": False, "command": cmd, "error": str(exc)}


@app.post("/api/actions/run")
async def run_action(payload: dict[str, Any]):
    command = str(payload.get("command") or "").strip()
    result = _run_allowed_command(command)
    status = 200 if result.get("ok") else 400
    return JSONResponse(status_code=status, content={"status": status, **result})


@app.post("/api/actions/deploy")
async def deploy_action(payload: dict[str, Any]) -> dict[str, Any]:
    network = str(payload.get("network") or "polygon-amoy")
    file = str(payload.get("file") or _demo_active_file)
    record = {
        "ok": True,
        "network": network,
        "file": file,
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "tx": "0x" + hashlib.sha256(f"{network}:{file}:{time.time()}".encode()).hexdigest()[:40],
        "block": 12847400 + int(time.time()) % 1000,
        "artifact": f"data/exports/deploy-{int(time.time())}.json",
    }
    exports = BASE_DIR / "data" / "exports"
    exports.mkdir(parents=True, exist_ok=True)
    artifact_path = BASE_DIR / record["artifact"]
    artifact_path.write_text(json.dumps(record, indent=2))
    with (exports / "deployments.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return record


@app.get("/api/actions/export/{name}")
async def export_action(name: str):
    safe = "".join(ch for ch in name if ch.isalnum() or ch in ("-", "_", "."))
    path = (BASE_DIR / "data" / "exports" / safe).resolve()
    exports_dir = (BASE_DIR / "data" / "exports").resolve()
    if exports_dir not in path.parents and path != exports_dir:
        raise HTTPException(status_code=400, detail="Invalid export path")
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Export not found")
    return FileResponse(path)


@app.post("/api/ui/demo/action")
async def ui_demo_action(payload: dict[str, Any]) -> dict[str, Any]:
    global _demo_active_file
    action = str(payload.get("action") or "")
    if action == "reasoning.toggle":
        _demo_reasoning.set_open(not _demo_reasoning.is_open)
    elif action == "reasoning.finish":
        _demo_reasoning.update_streaming(False)
    elif action == "reasoning.restart":
        _demo_reasoning._has_auto_closed = False
        _demo_reasoning._is_explicitly_closed = False
        _demo_reasoning.update_streaming(True)
        _demo_reasoning.set_open(True)
    elif action == "plan.toggle":
        _demo_plan.toggle()
    elif action == "plan.finish":
        _demo_plan.is_streaming = False
    elif action == "queue.dequeue":
        if _demo_queue.messages:
            _demo_queue.messages.pop(0)
    elif action == "queue.enqueue":
        text = str(payload.get("text") or f"New task {len(_demo_queue.messages) + 1}")
        _demo_queue.messages.append(QueueMessage(id=f"q{len(_demo_queue.messages)+1}", parts=[QueueMessagePart(type="text", text=text)]))
    elif action == "queue.todo.next":
        order = ["pending", "in_progress", "completed"]
        idx = int(payload.get("index") or 0)
        if 0 <= idx < len(_demo_queue.todos):
            t0 = _demo_queue.todos[idx]
            t0.status = order[(order.index(t0.status) + 1) % len(order)] if t0.status in order else "pending"
    elif action == "terminal.append":
        _demo_terminal.append(str(payload.get("text") or "echo hello\nhello\n"))
    elif action == "terminal.clear":
        _demo_terminal.clear()
    elif action == "terminal.stream":
        _demo_terminal.is_streaming = not _demo_terminal.is_streaming
    elif action == "message.prev":
        _demo_message.prev()
    elif action == "message.next":
        _demo_message.next()
    elif action == "carousel.prev":
        _demo_carousel.prev()
    elif action == "carousel.next":
        _demo_carousel.next()
    elif action == "confirmation.set":
        _demo_confirmation["state"] = str(payload.get("state") or "approval-requested")
    elif action == "env.toggle":
        _demo_env.set_show_values(not _demo_env.values_visible)
    elif action == "mic.select":
        _demo_mic.value = str(payload.get("value") or "default")
    elif action == "context.bump":
        _demo_context.used_tokens = min(_demo_context.max_tokens, _demo_context.used_tokens + 2500)
        _demo_context.usage.output_tokens += 250
    elif action == "context.reset":
        _demo_context.used_tokens = 4100
        _demo_context.usage.input_tokens = 3200
        _demo_context.usage.output_tokens = 900
        _demo_context.usage.cached_input_tokens = 400
    elif action == "tool.state":
        states = ["input-streaming","input-available","approval-requested","output-available","output-error"]
        cur = _demo_tool.get("state", "input-available")
        _demo_tool["state"] = states[(states.index(cur) + 1) % len(states)] if cur in states else states[0]
    elif action == "web.open":
        _demo_web_preview.set_url(str(payload.get("url") or _demo_web_preview.url))
        _demo_web_logs.append({"level":"log","message":f"navigate {_demo_web_preview.url}","ts":time.strftime('%H:%M:%S')})
    elif action == "web.log":
        _demo_web_logs.append({"level": str(payload.get("level") or "log"), "message": str(payload.get("message") or "ping"), "ts": time.strftime('%H:%M:%S')})
        del _demo_web_logs[:-8]
    elif action == "schema.method":
        methods = ["GET","POST","PUT","PATCH","DELETE"]
        _demo_schema.method = methods[(methods.index(_demo_schema.method) + 1) % len(methods)] if _demo_schema.method in methods else "POST"
    elif action == "package.bump":
        bumps = [("patch","2.14.8"),("minor","2.15.0"),("major","3.0.0")]
        i = int(payload.get("i") or 0) % len(bumps)
        _demo_package.change_type, _demo_package.new_version = bumps[i]
    elif action == "image.regen":
        _demo_image.base64 = _demo_image.base64[::-1][:28] or "iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB"
        _demo_image.alt = f"Generated preview #{int(time.time()) % 1000}"
    elif action == "jsx.toggle":
        _demo_jsx.is_streaming = not _demo_jsx.is_streaming
    elif action == "model.next":
        models = [("openai","gpt-4o"),("anthropic","claude-sonnet-4"),("google","gemini-2.5-pro")]
        cur = (_demo_model["provider"], _demo_model["model"])
        idx = (models.index(cur) + 1) % len(models) if cur in models else 0
        _demo_model["provider"], _demo_model["model"] = models[idx]
    elif action == "persona.state":
        states = ["idle","listening","thinking","speaking","asleep"]
        cur = _demo_persona["state"]
        _demo_persona["state"] = states[(states.index(cur) + 1) % len(states)] if cur in states else "idle"
    elif action == "persona.variant":
        variants = ["halo","glint","command","mana","obsidian","opal"]
        cur = _demo_persona["variant"]
        _demo_persona["variant"] = variants[(variants.index(cur) + 1) % len(variants)] if cur in variants else "halo"
    elif action == "chain.advance":
        order = ["pending","active","complete"]
        for i, step in enumerate(_demo_chain_steps):
            if step["status"] != "complete":
                step["status"] = order[min(order.index(step["status"]) + 1, 2)] if step["status"] in order else "complete"
                if step["status"] == "complete" and i + 1 < len(_demo_chain_steps) and _demo_chain_steps[i+1]["status"] == "pending":
                    _demo_chain_steps[i+1]["status"] = "active"
                break
    elif action == "chain.reset":
        for i, step in enumerate(_demo_chain_steps):
            step["status"] = "complete" if i == 0 else ("active" if i == 1 else "pending")
    elif action == "snippet.copy":
        _demo_snippet["copied_at"] = time.strftime('%H:%M:%S')
    elif action == "snippet.set":
        _demo_snippet["code"] = str(payload.get("code") or _demo_snippet["code"])
        _demo_snippet["prefix"] = str(payload.get("prefix") or "")
    elif action == "sources.open":
        # no-op state mutation; UI uses URL
        pass
    elif action == "persona.set":
        val = str(payload.get("state") or "idle")
        if val in ("idle","listening","thinking","speaking","asleep"):
            _demo_persona["state"] = val
    elif action == "reasoning.set":
        streaming = bool(payload.get("streaming"))
        _demo_reasoning_text = str(payload.get("content") or _demo_reasoning_text)
        _demo_reasoning._has_auto_closed = False
        _demo_reasoning._is_explicitly_closed = False
        _demo_reasoning.update_streaming(streaming)
        if streaming:
            _demo_reasoning.set_open(True)
    elif action == "tool.set":
        if "state" in payload:
            _demo_tool["state"] = str(payload.get("state"))
        if "type" in payload:
            _demo_tool["type"] = str(payload.get("type"))
        if "input" in payload and isinstance(payload.get("input"), dict):
            _demo_tool["input"] = payload["input"]
        if "output" in payload and isinstance(payload.get("output"), dict):
            _demo_tool["output"] = payload["output"]
    elif action == "web.url":
        _demo_web_preview.set_url(str(payload.get("url") or _demo_web_preview.url))
        _demo_web_logs.append({"level":"log","message":f"navigate {_demo_web_preview.url}","ts":time.strftime('%H:%M:%S')})
        del _demo_web_logs[:-8]
    elif action == "code.set":
        _demo_code["code"] = str(payload.get("code") or _demo_code["code"])
        if payload.get("language"):
            _demo_code["language"] = str(payload.get("language"))
        if payload.get("file"):
            _demo_active_file = str(payload.get("file"))
        _demo_snippet["code"] = _demo_code["code"][:120]
        _demo_snippet["prefix"] = ""
    elif action == "file.select":
        _demo_active_file = str(payload.get("path") or _demo_active_file)
    elif action == "sandbox.run":
        cmd = str(payload.get("command") or _demo_test_results.get("last_run") or "pytest -q")
        _demo_sandbox["status"] = "running"
        _demo_test_results["last_run"] = cmd
        _demo_test_results["status"] = "running"
        _demo_terminal.append(f"$ {cmd}\n")
        result = _run_allowed_command(cmd)
        out = str(result.get("output") or result.get("error") or "")
        if out:
            _demo_terminal.append(out.rstrip() + "\n")
        if result.get("ok"):
            passed = 4 if "pytest" in cmd else 1
            failed = 0
            # try to parse pytest summary
            import re as _re
            m = _re.search(r"(\d+)\s+passed", out)
            if m: passed = int(m.group(1))
            m2 = _re.search(r"(\d+)\s+failed", out)
            failed = int(m2.group(1)) if m2 else 0
            _demo_test_results.update({"passed": passed, "failed": failed, "total": passed+failed, "status":"passed", "output": out[-800:] or f"{passed} passed"})
            _demo_stack["error"] = "No runtime errors"
            _demo_stack["frames"] = []
        else:
            _demo_test_results.update({"passed": 0, "failed": 1, "total": 1, "status":"failed", "output": out[-800:] or str(result.get("error") or "Command failed")})
            _demo_stack["error"] = str(result.get("error") or "Command failed")
            _demo_stack["frames"] = [f"$ {cmd}"]
        _demo_sandbox["status"] = "ready" 
    elif action == "stack.set":
        _demo_stack["error"] = str(payload.get("error") or _demo_stack["error"])
        frames = payload.get("frames")
        if isinstance(frames, list):
            _demo_stack["frames"] = [str(f) for f in frames]
    else:
        return {"ok": False, "error": f"unknown action: {action}", "state": _demo_state()}
    return {"ok": True, "action": action, "state": _demo_state()}

def _render_component_preview_html() -> str:
    catalog = _ui_component_catalog()
    cards: list[str] = []
    for comp in catalog["components"]:
        name = _html_escape(comp["name"])
        renderer = _html_escape(comp.get("renderer", ""))
        state = _html_escape(comp.get("state", ""))
        preview = comp.get("preview", {})

        body = ""
        if comp["name"] == "file_tree":
            def render_node(node: dict[str, Any], depth: int = 0) -> str:
                pad = 12 + depth * 16
                label = _html_escape(node.get("name", ""))
                path = _html_escape(node.get("path", ""))
                if node.get("type") == "folder":
                    kids = "".join(render_node(k, depth + 1) for k in node.get("children", []))
                    return (
                        f'<div class="tree-row" style="padding-left:{pad}px"><span class="ico">📁</span>'
                        f'<span class="name">{label}</span><span class="path">{path}</span></div>{kids}'
                    )
                return (
                    f'<div class="tree-row file" style="padding-left:{pad}px"><span class="ico">📄</span>'
                    f'<span class="name">{label}</span><span class="path">{path}</span></div>'
                )
            body = '<div class="tree">' + "".join(render_node(n) for n in preview.get("tree", [])) + "</div>"
        elif comp["name"] == "reasoning":
            body = (
                f'<div class="reasoning">'
                f'<div class="reasoning-head"><span class="dot"></span>{_html_escape(preview.get("message",""))}</div>'
                f'<div class="reasoning-body">{_html_escape(preview.get("content",""))}</div>'
                f'<div class="muted">open={preview.get("is_open")} streaming={preview.get("is_streaming")}</div>'
                f'</div>'
            )
        elif comp["name"] == "tool":
            body = (
                f'<div class="tool">'
                f'<div class="tool-head"><span class="tool-name">{_html_escape(preview.get("name",""))}</span>'
                f'<span class="badge ok">{_html_escape(preview.get("state",""))}</span></div>'
                f'<div class="kv"><span>type</span><code>{_html_escape(preview.get("type",""))}</code></div>'
                f'<pre>{_html_escape(json.dumps({"input": preview.get("input"), "output": preview.get("output")}, indent=2))}</pre>'
                f'</div>'
            )
        elif comp["name"] == "stack_trace":
            frames = "".join(f"<li><code>{_html_escape(f)}</code></li>" for f in preview.get("frames", []))
            body = (
                f'<div class="stack">'
                f'<div class="err">{_html_escape(preview.get("error_type","Error"))}: {_html_escape(preview.get("error_message",""))}</div>'
                f'<ul>{frames}</ul></div>'
            )
        elif comp["name"] == "terminal":
            body = f'<pre class="terminal">{_html_escape(preview.get("output",""))}</pre>'
        elif comp["name"] == "queue":
            todos = "".join(
                f'<li><span class="badge {_html_escape(t.get("status",""))}">{_html_escape(t.get("status",""))}</span> {_html_escape(t.get("title",""))}</li>'
                for t in preview.get("todos", [])
            )
            msgs = "".join(f'<li>{_html_escape(m.get("text",""))}</li>' for m in preview.get("messages", []))
            body = f'<div class="queue"><div class="muted">Messages</div><ul>{msgs}</ul><div class="muted">Todos</div><ul>{todos}</ul></div>'
        elif comp["name"] == "open_in_chat":
            raw_urls = preview.get("urls") or []
            if isinstance(raw_urls, dict):
                items = [(k, k, v) for k, v in raw_urls.items()]
            else:
                items = list(raw_urls)
            links = "".join(
                f'<li><a href="{_html_escape(url)}" target="_blank" rel="noopener noreferrer">{_html_escape(title)}</a></li>'
                for _key, title, url in items
            )
            body = f'<ul class="links">{links}</ul>'
        else:
            body = f'<pre>{_html_escape(json.dumps(preview, indent=2, ensure_ascii=False))}</pre>'

        cards.append(
            f'<section class="card">'
            f'<div class="card-head"><h2>{name}</h2>'
            f'<div class="meta"><span>{renderer}</span><span>{state}</span></div></div>'
            f'{body}</section>'
        )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Web3Coders · AI Elements Components</title>
  <style>
    :root{{--bg:#0b1020;--panel:#121a2f;--panel2:#0f172a;--line:#24314f;--text:#e6edf7;--muted:#9fb0c9;--accent:#7c9cff;--ok:#3dd68c;--warn:#f5c56b;--err:#ff7b72;}}
    *{{box-sizing:border-box}} body{{margin:0;font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:linear-gradient(180deg,#0b1020,#0a0f1d);color:var(--text)}}
    .wrap{{max-width:1200px;margin:0 auto;padding:32px 20px 48px}}
    h1{{margin:0 0 6px;font-size:28px}} p{{margin:0;color:var(--muted)}}
    .hero{{display:flex;justify-content:space-between;gap:16px;align-items:flex-start;margin-bottom:24px}}
    .pill{{display:inline-block;padding:6px 10px;border:1px solid var(--line);border-radius:999px;color:var(--muted);font-size:12px;background:rgba(255,255,255,.02)}}
    .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px}}
    .card{{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px;min-width:0}}
    .card-head{{margin-bottom:12px}} .card h2{{margin:0 0 6px;font-size:16px;color:#fff}}
    .meta{{display:flex;flex-wrap:wrap;gap:8px}} .meta span{{font-size:11px;color:var(--muted);background:var(--panel2);border:1px solid var(--line);padding:3px 8px;border-radius:999px}}
    pre,.terminal{{margin:0;padding:12px;border-radius:10px;background:#0a1222;border:1px solid #1d2942;overflow:auto;font-size:12px;line-height:1.5;color:#d7e3f5}}
    .tree{{font-size:13px}} .tree-row{{display:flex;gap:8px;align-items:center;padding:4px 8px;border-radius:6px}} .tree-row:hover{{background:rgba(255,255,255,.03)}}
    .tree-row .name{{color:#edf2fb}} .tree-row .path{{margin-left:auto;color:var(--muted);font-size:11px}}
    .reasoning-head{{display:flex;gap:8px;align-items:center;font-weight:600;margin-bottom:8px}} .dot{{width:8px;height:8px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 4px rgba(124,156,255,.12)}}
    .reasoning-body{{color:#d7e3f5;line-height:1.5;margin-bottom:8px}} .muted{{color:var(--muted);font-size:12px}}
    .tool-head{{display:flex;gap:8px;align-items:center;margin-bottom:10px}} .tool-name{{font-weight:600}} .badge{{font-size:11px;padding:3px 8px;border-radius:999px;background:#1a2742;border:1px solid #2a3b61;color:#c9d7ee}}
    .badge.ok,.badge.completed{{color:#b9f5d5;border-color:#1f5a42;background:#10261d}} .badge.in_progress{{color:#ffe7a3;border-color:#6a5a23;background:#2a2412}} .badge.pending{{color:#c9d7ee}}
    .kv{{display:flex;gap:8px;align-items:center;margin-bottom:8px;font-size:12px;color:var(--muted)}} code{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}}
    .stack .err{{color:#ffb4ae;margin-bottom:8px;font-size:13px}} .stack ul,.queue ul,.links{{margin:0;padding-left:18px}} .stack li,.queue li,.links li{{margin:6px 0;color:#d7e3f5}}
    .links a{{color:#9db7ff;text-decoration:none}} .links a:hover{{text-decoration:underline}}
    .foot{{margin-top:20px;color:var(--muted);font-size:12px}} .foot a{{color:#9db7ff}}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <div>
        <h1>AI Elements Components</h1>
        <p>Reusable visual component catalog powered by <code>ai_elements</code> and exposed by <code>app.py</code>.</p>
      </div>
      <div class="pill">JSON: <a href="/api/ui/components" style="color:#9db7ff">/api/ui/components</a></div>
    </div>
    <div class="grid">{''.join(cards)}</div>
    <div class="foot">Logic: <code>ai_elements/</code> · Flet renderer: <code>flet_app/</code> · Web adapter: <code>app.py</code></div>
  </div>
</body>
</html>"""


@app.get("/ui/components", response_class=HTMLResponse)
async def ui_components_preview() -> str:
    """Server-rendered visual preview of reusable AI Elements components."""
    return _render_component_preview_html()

@app.get("/api/metrics")
async def metrics() -> PlainTextResponse:
    """Prometheus-style plain-text metrics."""
    lines = [
        "# HELP web3coders_chat_requests_total Total chat requests",
        "# TYPE web3coders_chat_requests_total counter",
        f"web3coders_chat_requests_total {METRICS['chat_requests']}",
        "# HELP web3coders_chat_streams_completed_total Completed chat streams",
        "# TYPE web3coders_chat_streams_completed_total counter",
        f"web3coders_chat_streams_completed_total {METRICS['chat_streams_completed']}",
        "# HELP web3coders_chat_errors_total Chat stream errors",
        "# TYPE web3coders_chat_errors_total counter",
        f"web3coders_chat_errors_total {METRICS['chat_errors']}",
        "# HELP web3coders_chat_delta_chunks_total Delta chunks streamed",
        "# TYPE web3coders_chat_delta_chunks_total counter",
        f"web3coders_chat_delta_chunks_total {METRICS['chat_delta_chunks']}",
        "# HELP web3coders_mcp_status_requests_total MCP status requests",
        "# TYPE web3coders_mcp_status_requests_total counter",
        f"web3coders_mcp_status_requests_total {METRICS['mcp_status_requests']}",
        "# HELP web3coders_webhook_requests_total Webhook requests",
        "# TYPE web3coders_webhook_requests_total counter",
        f"web3coders_webhook_requests_total {METRICS['webhook_requests']}",
        "# HELP web3coders_oauth_callbacks_total OAuth callbacks",
        "# TYPE web3coders_oauth_callbacks_total counter",
        f"web3coders_oauth_callbacks_total {METRICS['oauth_callbacks']}",
        "# HELP web3coders_uptime_seconds Process uptime",
        "# TYPE web3coders_uptime_seconds gauge",
        f"web3coders_uptime_seconds {time.time() - STARTED_AT:.2f}",
    ]
    return PlainTextResponse("\n".join(lines) + "\n", media_type="text/plain; version=0.0.4")


@app.get("/", response_class=HTMLResponse)
async def index() -> FileResponse:
    return FileResponse(BASE_DIR / "index.html")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon() -> FileResponse:
    return FileResponse(BASE_DIR / "favicon.ico", media_type="image/x-icon")


@app.get("/style.css")
async def style() -> FileResponse:
    return FileResponse(BASE_DIR / "style.css", media_type="text/css")


@app.get("/index.js")
async def js() -> FileResponse:
    return FileResponse(BASE_DIR / "index.js", media_type="application/javascript")


# Serve page-specific assets and repository static assets.
app.mount("/static/pages", StaticFiles(directory=str(BASE_DIR / "static" / "pages")), name="static_pages")
app.mount("/static", StaticFiles(directory=BASE_DIR), name="static")
# MCP Streamable HTTP app mounted after static mounts; /mcp route above delegates protocol traffic.
app.mount(MCP_PATH, mcp_app)


@app.exception_handler(404)
async def not_found_handler(request: Request, exc: HTTPException):
    accept = (request.headers.get("accept") or "").lower()
    if "text/html" in accept and not request.url.path.startswith("/api/"):
        return page_templates.TemplateResponse(request, "pages/not_found.html", {
            "request": request,
            "title": "Not Found",
            "description": "The requested page does not exist.",
            "active": "",
            "breadcrumbs": [{"label": "404"}],
            "path": request.url.path,
        }, status_code=404)
    return JSONResponse({"detail": "Not Found", "path": request.url.path}, status_code=404)