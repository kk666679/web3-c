"""FastAPI application for Web3Coders.

Serves the single-page chat UI, SSE chat endpoint, and a mounted FastMCP
Streamable HTTP endpoint at `/mcp`.
"""

from __future__ import annotations

import json
import os
import time
import warnings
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
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from ai_elements.file_tree import FileTreeState
from ai_elements.reasoning import ReasoningState
from flet_app.file_tree import FileTree, FileTreeFolder, FileTreeFile
from flet_app.reasoning import Reasoning
from flet_app.tool import Tool

from config import settings
from llm_service import MODEL_ID, WEB3_CODER_SYSTEM_PROMPT, stream_chat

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
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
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
    """Liveness probe plus active model/config status."""
    return {
        "status": "ok",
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
        "features": FEATURE_FLAGS,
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


app.mount(MCP_PATH, mcp_app)
app.mount("/static", StaticFiles(directory=BASE_DIR), name="static")