---
title: Web3Coders
emoji: 🌐
colorFrom: indigo
colorTo: cyan
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: AI coding assistant for Web3 & Shariah-compliant smart contracts
---

Web3Coders is a FastAPI-backed AI coding assistant tuned for Solidity, DeFi, and Shariah-compliant smart contract design.

Features:
- Real LLM streaming via Hugging Face Inference API
- SSE chat endpoint for token-by-token responses
- Security-first contract guidance for Solidity and Islamic finance rules
- Docker deployment with a lightweight Python backend

Quick start:
1. Set a Hugging Face token in your Space secrets as `HF_TOKEN`
2. Run `pip install -r requirements.txt`
3. Start with `uvicorn app:app --host 0.0.0.0 --port 7860`
