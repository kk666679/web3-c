import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from llm_service import MODEL_ID, stream_chat
from prompts import WEB3_CODER_SYSTEM_PROMPT

BASE_DIR = Path(__file__).parent
app = FastAPI(title="Web3Coders")


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]


@app.post("/api/chat")
async def chat(req: ChatRequest):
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
