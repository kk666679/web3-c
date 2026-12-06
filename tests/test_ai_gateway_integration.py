import asyncio

from fastapi.testclient import TestClient

import app as app_module
import llm_service
from ai_gateway.provider import get_ai_gateway_status


def test_ai_gateway_status_shape():
    status = get_ai_gateway_status()
    assert isinstance(status["available"], bool)
    assert isinstance(status["enabled"], bool)
    assert "provider" in status
    assert "default_model" in status


def test_config_exposes_ai_gateway_status():
    client = TestClient(app_module.app)
    res = client.get('/api/config')
    assert res.status_code == 200
    data = res.json()
    assert "ai_gateway" in data
    assert isinstance(data["ai_gateway"].get("available"), bool)
    assert "features" in data
    assert "ai_sdk" in data["features"]
    assert "ai_gateway" in data["features"]


def test_stream_chat_uses_ai_sdk_when_enabled(monkeypatch):
    monkeypatch.setattr(llm_service, "ai_sdk_enabled", lambda: True)
    monkeypatch.setattr(llm_service, "ai_sdk_model_id", lambda: "openai/gpt-5-mini")

    async def fake_stream_ai_chat(messages, *, system_prompt, model_id=None):
        assert messages[-1]["content"] == "hello"
        assert system_prompt
        for t in ["Hi", " there"]:
            yield t

    monkeypatch.setattr(llm_service, "stream_ai_chat", fake_stream_ai_chat)

    async def run():
        out = []
        async for chunk in llm_service.stream_chat([{"role": "user", "content": "hello"}]):
            out.append(chunk)
        return "".join(out)

    text = asyncio.run(run())
    assert text == "Hi there"


def test_stream_chat_falls_back_when_ai_sdk_errors(monkeypatch):
    monkeypatch.setattr(llm_service, "ai_sdk_enabled", lambda: True)
    monkeypatch.setattr(llm_service, "ai_sdk_model_id", lambda: "openai/gpt-5-mini")

    class _Cfg:
        token = ""
        url = ""
        model_id = "Qwen/Qwen2.5-Coder-32B-Instruct"

    monkeypatch.setattr(llm_service, "ChatConfig", lambda: _Cfg())

    async def failing_stream(*args, **kwargs):
        raise RuntimeError("boom")
        if False:
            yield "nope"  # pragma: no cover

    monkeypatch.setattr(llm_service, "stream_ai_chat", failing_stream)

    async def run():
        out = []
        async for chunk in llm_service.stream_chat([{"role": "user", "content": "hello"}]):
            out.append(chunk)
        return "".join(out)

    text = asyncio.run(run())
    assert "AI SDK/Gateway error" in text
    assert "fallback" in text.lower() or "Plan:" in text
