import json
import time
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from llm_service import MODEL_ID, stream_chat
from prompts import WEB3_CODER_SYSTEM_PROMPT

BASE_DIR = Path(__file__).parent
app = FastAPI(title="Web3Coders")

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

MAX_MESSAGE_LENGTH = 8000
MAX_HISTORY_LENGTH = 20
VALID_ROLES = {"user", "assistant"}


class Message(BaseModel):
    role: Annotated[str, Field(pattern="^(user|assistant)$")]
    content: Annotated[str, Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)]


class ChatRequest(BaseModel):
    messages: Annotated[list[Message], Field(min_length=1, max_length=MAX_HISTORY_LENGTH)]

    def model_post_init(self, __context):
        roles = {m.role for m in self.messages}
        if not roles.issubset(VALID_ROLES):
            raise ValueError(f"Invalid role(s): {roles - VALID_ROLES}. Allowed: {VALID_ROLES}")


@app.middleware("http")
async def limit_request_size(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/api/chat":
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > 1024 * 1024:
            raise HTTPException(status_code=413, detail="Request too large")
    return await call_next(request)


@app.post("/api/chat")
@limiter.limit("30/minute")
async def chat(request: Request, req: ChatRequest):
    async def event_stream():
        history = [{"role": m.role, "content": m.content} for m in req.messages]
        try:
            async for delta in stream_chat(history, WEB3_CODER_SYSTEM_PROMPT):
                yield f"data: {json.dumps({'delta': delta})}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'error': str(exc)})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/health")
async def health():
    return {"status": "ok", "model": MODEL_ID}


@app.get("/", response_class=HTMLResponse)
async def index():
    return FileResponse(BASE_DIR / "index.html")


@app.get("/style.css")
async def style():
    return FileResponse(BASE_DIR / "style.css", media_type="text/css")


@app.get("/index.js")
async def js():
    return FileResponse(BASE_DIR / "index.js", media_type="application/javascript")


app.mount("/static", StaticFiles(directory=BASE_DIR), name="static")
