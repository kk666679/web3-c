import json
import os
from typing import AsyncGenerator

import httpx

MODEL_ID = os.getenv("MODEL_ID", "Qwen/Qwen2.5-Coder-32B-Instruct")
HF_TOKEN = os.getenv("HF_TOKEN", "")
HF_CHAT_URL = os.getenv(
    "HF_CHAT_URL",
    "https://router.huggingface.co/v1/chat/completions",
)


async def stream_chat(messages: list[dict], system_prompt: str) -> AsyncGenerator[str, None]:
    if not HF_TOKEN:
        yield (
            "⚠️ **HF_TOKEN is not set.**\n\n"
            "Add it as a Space secret (Settings → Variables and secrets) "
            "so the app can call the Inference API."
        )
        return

    headers = {
        "Authorization": f"Bearer {HF_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL_ID,
        "messages": [{"role": "system", "content": system_prompt}, *messages],
        "stream": True,
        "temperature": 0.2,
        "top_p": 0.95,
        "max_tokens": 2048,
    }

    async with httpx.AsyncClient(timeout=180.0) as client:
        async with client.stream("POST", HF_CHAT_URL, headers=headers, json=payload) as resp:
            if resp.status_code != 200:
                body = (await resp.aread()).decode(errors="replace")
                yield f"\n\n⚠️ **Inference API error {resp.status_code}**\n\n```\n{body[:500]}\n```"
                return

            async for line in resp.aiter_lines():
                if not line or not line.startswith("data: "):
                    continue
                data = line[6:].strip()
                if data == "[DONE]":
                    break
                try:
                    parsed = json.loads(data)
                    delta = parsed["choices"][0]["delta"].get("content", "")
                    if delta:
                        yield delta
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue
