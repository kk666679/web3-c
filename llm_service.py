"""LLM service for Web3Coders.

Streams assistant tokens from an OpenAI-compatible chat-completions endpoint
and degrades to locally generated demo replies whenever the upstream provider
is unavailable, rate-limited, or not configured.

Environment variables
---------------------
LLM_API_KEY     API key for the configured LLM endpoint (optional; empty = local fallback)
LLM_BASE_URL    Base URL or full chat-completions URL
LLM_MODEL       Model id (default: Qwen/Qwen2.5-Coder-32B-Instruct)
LLM_TIMEOUT     Request timeout in seconds (default: 180)
LLM_MAX_TOKENS  Max completion tokens (default: 2048)
LLM_TEMPERATURE Sampling temperature (default: 0.2)
LLM_TOP_P       Nucleus sampling p (default: 0.95)

Legacy HF_* and MODEL_ID variables are still read as fallbacks.

Public API
----------
    WEB3_CODER_SYSTEM_PROMPT : str
    stream_chat(messages, system_prompt=WEB3_CODER_SYSTEM_PROMPT) -> AsyncGenerator[str, None]
"""

from __future__ import annotations

import json
from collections.abc import AsyncGenerator, Iterable
from dataclasses import dataclass
from typing import Any

import httpx

import os
from config import settings

try:
    from ai_gateway.provider import ai_sdk_enabled, ai_sdk_model_id, stream_ai_chat
except Exception:  # optional integration
    def ai_sdk_enabled() -> bool:  # type: ignore[no-redef]
        return False

    def ai_sdk_model_id() -> str:  # type: ignore[no-redef]
        return ""

    async def stream_ai_chat(*args, **kwargs):  # type: ignore[no-redef]
        raise RuntimeError("AI SDK integration unavailable")


class LLMNotConfigured(RuntimeError):
    pass


class LLMUpstreamError(RuntimeError):
    def __init__(self, status: int, body: str) -> None:
        super().__init__(f"upstream {status}: {body}")
        self.status = status
        self.body = body


def get_config() -> dict[str, Any] | None:
    """Return active LLM config when a real provider is configured.

    Includes the existing OpenAI-compatible config and optional AI SDK/Gateway config.
    """
    if settings.llm_configured:
        return {
            "provider": "openai_compatible",
            "api_key": settings.llm_api_key,
            "base_url": settings.llm_base_url,
            "chat_url": settings.llm_chat_url,
            "model": settings.llm_model,
        }
    # AI SDK may be enabled without the legacy LLM_API_KEY; treat as configured only
    # when an API key is present (OIDC is runtime-specific and not probed here).
    if settings.ai_sdk_enabled and (settings.ai_gateway_api_key or os.getenv("AI_GATEWAY_API_KEY")):
        return {
            "provider": "ai_gateway",
            "api_key": settings.ai_gateway_api_key or os.getenv("AI_GATEWAY_API_KEY", ""),
            "base_url": "ai-gateway",
            "chat_url": "",
            "model": ai_sdk_model_id() or settings.llm_model,
        }
    return None


def is_configured() -> bool:
    return get_config() is not None


def describe() -> dict[str, Any]:
    cfg = get_config()
    if cfg is None:
        return {
            "configured": False,
            "provider": None,
            "model": settings.llm_model,
            "reason": "No LLM provider configured. Set LLM_API_KEY + LLM_BASE_URL for OpenAI-compatible streaming, or set AI_SDK_ENABLED=true and AI_GATEWAY_API_KEY for AI Gateway.",
        }
    return {
        "configured": True,
        "provider": cfg["provider"],
        "model": cfg["model"],
        "base_url": cfg.get("base_url", ""),
    }

# --------------------------------------------------------------------------- #
# System prompt
# --------------------------------------------------------------------------- #

try:
    from prompts import WEB3_CODER_SYSTEM_PROMPT
except Exception:  # pragma: no cover - defensive fallback
    WEB3_CODER_SYSTEM_PROMPT = """You are Web3Coders, an expert AI coding assistant for smart contract and Web3 engineering."""

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

MODEL_ID = settings.llm_model
LLM_API_KEY = settings.llm_api_key
LLM_BASE_URL = settings.llm_base_url
LLM_CHAT_URL = settings.llm_chat_url
LLM_TIMEOUT = settings.llm_timeout
LLM_MAX_TOKENS = settings.llm_max_tokens
LLM_TEMPERATURE = settings.llm_temperature
LLM_TOP_P = settings.llm_top_p

SSE_DATA_PREFIX = "data: "
SSE_DONE = "[DONE]"

# Upstream error bodies are echoed back to the UI, so cap them.
MAX_ERROR_BODY_CHARS = 500

# --------------------------------------------------------------------------- #
# Fallback replies
# --------------------------------------------------------------------------- #

MURABAHA_REPLY = """Plan: structure a Murabaha sale contract with disclosed asset cost + profit margin, escrowed delivery, and late-fee waiver to charity.

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/Ownable.sol";

contract SimpleMurabaha is Ownable {
    uint256 public price;
    uint256 public downPayment;
    uint256 public installmentCount;
    uint256 public paidInstallments;

    error InvalidAmount();
    error PaymentNotDue();

    constructor(uint256 _price, uint256 _downPayment, uint256 _installmentCount)
        Ownable(msg.sender)
    {
        price = _price;
        downPayment = _downPayment;
        installmentCount = _installmentCount;
    }

    function payInstallment() external payable onlyOwner {
        if (msg.value == 0) revert InvalidAmount();
        paidInstallments++;
    }
}
```

Security notes: validate asset title, cash flow schedule, and clear profit disclosure.

> Shariah notice: this is technical reference only, not a fatwa. It must be reviewed and approved by qualified Shariah scholars before deployment."""

MUDARABAH_REPLY = """Plan: define capital contribution, profit ratio, and loss allocation rules.

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract MudarabahPool {
    address public manager;
    uint256 public poolBalance;
    uint256 public profitRatioBps = 8000;

    constructor() {
        manager = msg.sender;
    }

    function deposit() external payable {
        poolBalance += msg.value;
    }
}
```

Security notes: lock manager actions behind governance and keep profit sharing fixed upfront.

> Shariah notice: this is technical reference only, not a fatwa. It must be reviewed and approved by qualified Shariah scholars before deployment."""

REENTRANCY_REPLY = """Plan: fix the withdraw pattern by updating state before external calls and by using a pull-over-push pattern.

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SafeVault {
    mapping(address => uint256) public balances;

    function withdraw() external {
        uint256 amount = balances[msg.sender];
        require(amount > 0, "Nothing to withdraw");
        balances[msg.sender] = 0;
        (bool success, ) = payable(msg.sender).call{value: amount}("");
        require(success, "Transfer failed");
    }
}
```

Security notes: this is a classic reentrancy risk; always update state before sending ETH."""

GENERIC_REPLY = """Plan: keep the contract compliant by defining the asset, risk-sharing, and security assumptions before implementing logic.

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract Web3CodersDemo {
    uint256 public value;
    event ValueUpdated(uint256 oldValue, uint256 newValue);

    function setValue(uint256 newValue) external {
        uint256 oldValue = value;
        value = newValue;
        emit ValueUpdated(oldValue, newValue);
    }
}
```

The live LLM endpoint is currently unavailable, so the app is running in graceful fallback mode."""

_MISSING_TOKEN_NOTICE = (
    "⚠️ **LLM_API_KEY is not set.**\n\n"
    "Running in local fallback mode. Set `LLM_API_KEY` and `LLM_BASE_URL` for live model responses."
)

_QUOTA_NOTICE = (
    "⚠️ **LLM provider quota/permission limit reached (403).**\n\n"
    "The configured model endpoint rejected the request. "
    "The app is showing the fallback response below while the model is unavailable:\n\n"
)

_CONNECTION_NOTICE = (
    "⚠️ **LLM provider connection error.**\n\n"
    "Details: {exc}\n\n"
    "The app will keep running in fallback mode until the backend is available again."
)

# --------------------------------------------------------------------------- #
# Fallback dispatch
# --------------------------------------------------------------------------- #

def _collect_user_text(messages: Iterable[dict[str, Any]]) -> str:
    """Join every user-message body into a single lowercase search string."""
    parts = [
        str(msg.get("content", ""))
        for msg in messages
        if msg.get("role") == "user"
    ]
    return "\n".join(parts).strip().lower()


def _demo_reply(messages: list[dict[str, Any]]) -> str:
    """Return a deterministic, dependency-free reply for offline mode."""
    prompt = _collect_user_text(messages)

    if "murabaha" in prompt:
        return MURABAHA_REPLY
    if "mudarabah" in prompt:
        return MUDARABAH_REPLY
    if "reentrancy" in prompt or "withdraw" in prompt:
        return REENTRANCY_REPLY
    return GENERIC_REPLY

# --------------------------------------------------------------------------- #
# Upstream streaming
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class ChatConfig:
    """Immutable snapshot of the request configuration."""

    model_id: str = MODEL_ID
    token: str = LLM_API_KEY
    url: str = LLM_CHAT_URL
    timeout: float = LLM_TIMEOUT
    max_tokens: int = LLM_MAX_TOKENS
    temperature: float = LLM_TEMPERATURE
    top_p: float = LLM_TOP_P

    def headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def payload(
        self,
        messages: list[dict[str, Any]],
        system_prompt: str,
    ) -> dict[str, Any]:
        return {
            "model": self.model_id,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "stream": True,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "max_tokens": self.max_tokens,
        }


def _parse_sse_delta(raw_line: str) -> str | None:
    """Return the content delta carried by one SSE line, or None."""
    if not raw_line.startswith(SSE_DATA_PREFIX):
        return None

    data = raw_line[len(SSE_DATA_PREFIX):].strip()
    if not data or data == SSE_DONE:
        return None

    try:
        parsed = json.loads(data)
        return parsed["choices"][0]["delta"].get("content", "")
    except (json.JSONDecodeError, KeyError, IndexError, TypeError):
        return None


async def _read_error_body(resp: httpx.Response) -> str:
    body = (await resp.aread()).decode(errors="replace")
    return body[:MAX_ERROR_BODY_CHARS]


async def _stream_upstream(
    config: ChatConfig,
    messages: list[dict[str, Any]],
    system_prompt: str,
) -> AsyncGenerator[str, None]:
    """Proxy a streaming chat completion, yielding text deltas as they arrive.

    Yields a fallback reply instead of raising on recoverable failures so the
    caller always receives renderable content.
    """
    async with httpx.AsyncClient(timeout=config.timeout) as client, client.stream(
        "POST",
        config.url,
        headers=config.headers(),
        json=config.payload(messages, system_prompt),
    ) as resp:
        if resp.status_code == 403:
            yield _QUOTA_NOTICE
            yield _demo_reply(messages)
            return

        if resp.status_code != 200:
            body = await _read_error_body(resp)
            yield (
                f"\n\n⚠️ **LLM API error {resp.status_code}**\n\n"
                f"```\n{body}\n```"
            )
            return

        async for line in resp.aiter_lines():
            delta = _parse_sse_delta(line)
            if delta:
                yield delta

# --------------------------------------------------------------------------- #
# Public entry point
# --------------------------------------------------------------------------- #

async def stream_chat(
    messages: list[dict[str, Any]],
    system_prompt: str = WEB3_CODER_SYSTEM_PROMPT,
) -> AsyncGenerator[str, None]:
    """Stream a chat completion, falling back to a local reply when offline.

    Args:
        messages: Chat history in OpenAI format, e.g.
            ``[{"role": "user", "content": "Write a SafeERC20 vault"}]``.
        system_prompt: The system prompt to prepend. Defaults to
            ``WEB3_CODER_SYSTEM_PROMPT``.

    Yields:
        Text fragments (possibly containing markdown) suitable for direct
        rendering as they arrive.
    """
    config = ChatConfig()

    # Preferred: Vercel AI SDK / AI Gateway when explicitly enabled.
    if ai_sdk_enabled():
        try:
            async for chunk in stream_ai_chat(
                messages,
                system_prompt=system_prompt,
                model_id=ai_sdk_model_id() or config.model_id,
            ):
                if chunk:
                    yield chunk
            return
        except Exception as exc:
            # Fall back to existing OpenAI-compatible path if configured; otherwise local demo.
            if config.token and config.url:
                yield f"⚠️ **AI SDK/Gateway error; falling back to configured LLM provider.**\n\nDetails: {exc}\n\n"
            else:
                yield f"⚠️ **AI SDK/Gateway error.**\n\nDetails: {exc}\n\n"
                yield _demo_reply(messages)
                return

    if not config.token or not config.url:
        yield _MISSING_TOKEN_NOTICE
        return

    try:
        async for chunk in _stream_upstream(config, messages, system_prompt):
            yield chunk
    except httpx.HTTPError as exc:
        yield _CONNECTION_NOTICE.format(exc=exc)
        yield "\n\n" + _demo_reply(messages)


__all__ = [
    "WEB3_CODER_SYSTEM_PROMPT",
    "ChatConfig",
    "stream_chat",
]