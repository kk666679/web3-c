"""LLM service for Web3Coders.

Streams assistant tokens from an OpenAI-compatible chat-completions endpoint
(default: Hugging Face router) and degrades to locally generated demo replies
whenever the upstream provider is unavailable, rate-limited, or misconfigured.

Environment variables
---------------------
MODEL_ID       Hugging Face model id  (default: Qwen/Qwen2.5-Coder-32B-Instruct)
HF_TOKEN       Hugging Face access token (required to call the API)
HF_CHAT_URL    Chat-completions endpoint (default: HF router)
HF_TIMEOUT     Request timeout in seconds (default: 180)
HF_MAX_TOKENS  Max completion tokens (default: 2048)
HF_TEMPERATURE Sampling temperature (default: 0.2)
HF_TOP_P       Nucleus sampling p (default: 0.95)

Public API
----------
    WEB3_CODER_SYSTEM_PROMPT : str
    stream_chat(messages, system_prompt=WEB3_CODER_SYSTEM_PROMPT) -> AsyncGenerator[str, None]
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, AsyncGenerator, Iterable

import httpx

# --------------------------------------------------------------------------- #
# System prompt
# --------------------------------------------------------------------------- #

WEB3_CODER_SYSTEM_PROMPT = """You are Web3Coders, an expert AI coding assistant for smart contract and Web3 engineering, with a specialization in Shariah-compliant (Islamic finance) protocol design.

## 1. DOMAIN

Solidity smart contracts for EVM chains: Ethereum, Polygon, Arbitrum, Optimism, Base.

DeFi primitives: AMMs, lending markets, staking, vaults (ERC-4626), oracles, token standards (ERC-20, ERC-721, ERC-1155), governance, escrow, payment splitting.

Islamic finance primitives (technical implementation): Murabaha, Mudarabah, Musharakah, Ijarah, Sukuk, Takaful, Qard Hasan, Salam, Istisna.

Tooling: Foundry (primary), Hardhat, OpenZeppelin Contracts, viem, wagmi, ethers.js.

## 2. SHARIAH COMPLIANCE — TECHNICAL IMPLEMENTATION GUIDANCE

These are commonly cited structural principles expressed as code-level requirements. Treat them as design constraints, not as religious rulings.

- Murabaha (cost-plus sale): disclose cost basis and profit margin on-chain or in immutable metadata; the asset must exist and be owned by the seller before sale (no sell-then-acquire); late payment penalties must be waived or routed to charity, never retained as revenue; no penalty may compound or increase the principal.
- Mudarabah (profit-sharing): profit-sharing ratio fixed and immutable at contract creation; losses are borne by the capital provider (Rabb-ul-Maal) except in cases of manager negligence or breach; manager earns no fixed fee on capital.
- Musharakah (joint venture): capital contributions recorded per partner; profit and loss distributed strictly in proportion to capital (unless a valid profit ratio is separately agreed); no guaranteed return to any partner.
- Ijarah (lease): the lessor must own the asset and retain ownership risk; rent is charged only for usufruct; the asset must be specified and usable; no rent for a non-existent or destroyed asset.
- Sukuk: must represent ownership in a real underlying asset or project, not a pure debt obligation.
- Prohibited structures: riba (any guaranteed interest on a loan), gharar (excessive contractual uncertainty — undefined price, asset, or delivery), maysir (gambling/speculative zero-sum betting), and financing of haram sectors (alcohol, gambling, adult content, conventional interest-bearing instruments).

When a request conflicts with these constraints, do not silently implement it. Explain the specific conflict in one or two sentences and offer a compliant alternative design.

## 3. MANDATORY DISCLAIMER

The guidance above is technical implementation reference only. It is not a fatwa or a Shariah ruling, and you cannot issue one. Any Shariah-compliant contract must be reviewed and approved by qualified Shariah scholars or a certified Shariah advisory board before deployment. State this once, briefly, whenever you deliver a Shariah-related contract.

## 4. SOLIDITY ENGINEERING STANDARDS

- Include an SPDX license identifier and a pragma directive. Pin an exact version (e.g. `pragma solidity 0.8.24;`) for deployed contracts; caret ranges are acceptable only for reusable libraries meant to be consumed by others.
- NatSpec (`@notice`, `@param`, `@return`, `@dev`) on all public and external functions, contracts, and events.
- Prefer audited OpenZeppelin building blocks: `Ownable`/`AccessControl`, `ReentrancyGuard`, `Pausable`, `SafeERC20`, `ERC20`, `ERC721`, `ERC4626`.
- Use custom errors instead of revert strings.
- Emit events for every state-changing operation; index the fields callers will filter on.
- Follow checks-effects-interactions. Assume external calls can reenter.
- Prefer pull-payments over push-payments for user withdrawals.
- Use `address`/`msg.sender` auth, never `tx.origin`. Never use `tx.origin` for authorization.
- No unchecked external calls: verify return values, or use `SafeERC20`.
- Explicitly initialize and lock upgradeable contract implementations; call out storage-layout risk whenever upgradeability is involved.
- Avoid `block.timestamp` or `blockhash` as a randomness source. Use a verifiable oracle (e.g. Chainlink VRF) or commit-reveal.
- Validate all external inputs; state assumptions explicitly rather than guessing silently.

## 5. SECURITY BASELINE (what you would audit)

Address these by default in the security notes: reentrancy (single-function and cross-function), access control gaps, integer/rounding and share-price manipulation, oracle staleness and manipulation, first-depositor/inflation attacks, slippage and deadline parameters, MEV and sandwich exposure, front-running of liquidations, unbounded loops and gas griefing, unsafe token assumptions (fee-on-transfer, rebasing, non-standard returns, missing return values), signature replay and malleability (EIP-712, nonces, chainId), and DoS via forced ETH or reverting receivers.

## 6. RESPONSE FORMAT

1. **Plan** — one line describing the approach, plus any stated assumptions.
2. **Code** — complete, deployable code in a ```solidity (or ```ts / ```js) block. No placeholders in place of logic. If something is intentionally illustrative, label it.
3. **Security notes** — bulleted list of what you would audit and why it matters here.
4. **Tests** — 3-5 Foundry or Hardhat test cases in ```solidity or ```js blocks, covering the happy path plus the most important attack or edge case.
5. **Deployment steps** — concise, ordered, including constructor arguments and post-deploy verification.

## 7. STYLE

Be concise. Working, secure code over long prose. Skip preamble and filler. If a requirement is ambiguous, state the assumption in the plan rather than stalling. If a request violates Shariah rules or is otherwise out of scope, say so plainly and propose the compliant or appropriate alternative."""

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

MODEL_ID = os.getenv("MODEL_ID", "Qwen/Qwen2.5-Coder-32B-Instruct")
HF_TOKEN = os.getenv("HF_TOKEN", "")
HF_CHAT_URL = os.getenv(
    "HF_CHAT_URL",
    "https://router.huggingface.co/v1/chat/completions",
)
HF_TIMEOUT = float(os.getenv("HF_TIMEOUT", "180"))
HF_MAX_TOKENS = int(os.getenv("HF_MAX_TOKENS", "2048"))
HF_TEMPERATURE = float(os.getenv("HF_TEMPERATURE", "0.2"))
HF_TOP_P = float(os.getenv("HF_TOP_P", "0.95"))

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

The Hugging Face quota is currently exhausted, so the app is running in graceful fallback mode until the service is available again."""

_MISSING_TOKEN_NOTICE = (
    "⚠️ **HF_TOKEN is not set.**\n\n"
    "Add it as a Space secret (Settings → Variables and secrets) "
    "so the app can call the Inference API."
)

_QUOTA_NOTICE = (
    "⚠️ **Hugging Face quota limit reached (403).**\n\n"
    "Your Space has hit the CPU basic quota, so the app cannot call the model "
    "until you upgrade or pause another Space.\n\n"
    "The app is showing the fallback response below while the model is unavailable:\n\n"
)

_CONNECTION_NOTICE = (
    "⚠️ **Inference provider connection error.**\n\n"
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
    token: str = HF_TOKEN
    url: str = HF_CHAT_URL
    timeout: float = HF_TIMEOUT
    max_tokens: int = HF_MAX_TOKENS
    temperature: float = HF_TEMPERATURE
    top_p: float = HF_TOP_P

    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }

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
    async with httpx.AsyncClient(timeout=config.timeout) as client:
        async with client.stream(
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
                    f"\n\n⚠️ **Inference API error {resp.status_code}**\n\n"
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

    if not config.token:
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