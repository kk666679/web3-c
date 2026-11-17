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


def _demo_reply(messages: list[dict]) -> str:
    prompt_text = "\n".join(
        msg.get("content", "")
        for msg in messages
        if msg.get("role") == "user"
    ).strip()
    lower_prompt = prompt_text.lower()

    if "murabaha" in lower_prompt:
        return (
            "Plan: structure a Murabaha sale contract with disclosed asset cost + profit margin, "
            "escrowed delivery, and late-fee waiver to charity.\n\n"
            "```solidity\n"
            "// SPDX-License-Identifier: MIT\n"
            "pragma solidity ^0.8.20;\n\n"
            'import "@openzeppelin/contracts/access/Ownable.sol";\n\n'
            "contract SimpleMurabaha is Ownable {\n"
            "    uint256 public price;\n"
            "    uint256 public downPayment;\n"
            "    uint256 public installmentCount;\n"
            "    uint256 public paidInstallments;\n\n"
            "    error InvalidAmount();\n"
            "    error PaymentNotDue();\n\n"
            "    constructor(uint256 _price, uint256 _downPayment, uint256 _installmentCount) "
            "Ownable(msg.sender) {\n"
            "        price = _price;\n"
            "        downPayment = _downPayment;\n"
            "        installmentCount = _installmentCount;\n"
            "    }\n\n"
            "    function payInstallment() external payable onlyOwner {\n"
            "        if (msg.value == 0) revert InvalidAmount();\n"
            "        paidInstallments++;\n"
            "    }\n"
            "}\n"
            "```\n\n"
            "Security notes: validate asset title, cash flow schedule, and clear profit disclosure."
        )

    if "mudarabah" in lower_prompt:
        return (
            "Plan: define capital contribution, profit ratio, and loss allocation rules.\n\n"
            "```solidity\n"
            "// SPDX-License-Identifier: MIT\n"
            "pragma solidity ^0.8.20;\n\n"
            "contract MudarabahPool {\n"
            "    address public manager;\n"
            "    uint256 public poolBalance;\n"
            "    uint256 public profitRatioBps = 8000;\n\n"
            "    constructor() { manager = msg.sender; }\n\n"
            "    function deposit() external payable { poolBalance += msg.value; }\n"
            "}\n"
            "```\n\n"
            "Security notes: lock manager actions behind governance and keep profit sharing fixed upfront."
        )

    if "reentrancy" in lower_prompt or "withdraw" in lower_prompt:
        return (
            "Plan: fix the withdraw pattern by updating state before external calls "
            "and by using a pull-over-push pattern.\n\n"
            "```solidity\n"
            "// SPDX-License-Identifier: MIT\n"
            "pragma solidity ^0.8.20;\n\n"
            "contract SafeVault {\n"
            "    mapping(address => uint256) public balances;\n\n"
            '    function withdraw() external {\n'
            "        uint256 amount = balances[msg.sender];\n"
            '        require(amount > 0, "Nothing to withdraw");\n'
            "        balances[msg.sender] = 0;\n"
            '        (bool success, ) = payable(msg.sender).call{value: amount}("");\n'
            '        require(success, "Transfer failed");\n'
            "    }\n"
            "}\n"
            "```\n\n"
            "Security notes: this is a classic reentrancy risk; always update state before sending ETH."
        )

    return (
        "Plan: keep the contract compliant by defining the asset, risk-sharing, "
        "and security assumptions before implementing logic.\n\n"
        "```solidity\n"
        "// SPDX-License-Identifier: MIT\n"
        "pragma solidity ^0.8.20;\n\n"
        "contract Web3CodersDemo {\n"
        "    uint256 public value;\n"
        "    event ValueUpdated(uint256 oldValue, uint256 newValue);\n\n"
        "    function setValue(uint256 newValue) external {\n"
        "        uint256 oldValue = value;\n"
        "        value = newValue;\n"
        "        emit ValueUpdated(oldValue, newValue);\n"
        "    }\n"
        "}\n"
        "```\n\n"
        "The Hugging Face quota is currently exhausted, so the app is running in "
        "graceful fallback mode until the service is available again."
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
        try:
            async with client.stream("POST", HF_CHAT_URL, headers=headers, json=payload) as resp:
                if resp.status_code == 403:
                    yield (
                        "⚠️ **Hugging Face quota limit reached (403).**\n\n"
                        "Your Space has hit the CPU basic quota, so the app cannot call the model until you upgrade or pause another Space.\n\n"
                        "The app is showing the fallback response below while the model is unavailable:\n\n"
                    )
                    yield _demo_reply(messages)
                    return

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
        except httpx.HTTPError as exc:
            yield (
                "⚠️ **Inference provider connection error.**\n\n"
                f"Details: {exc}\n\n"
                "The app will keep running in fallback mode until the backend is available again."
            )
            yield "\n\n" + _demo_reply(messages)
