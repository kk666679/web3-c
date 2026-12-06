# Repository Structure

This document describes the current repository layout and ownership boundaries.

## Runtime entrypoints

- `app.py` — FastAPI application (web UI, `/api/*`, AI Elements demo/catalog endpoints, MCP mount, static serving).
- `api/index.py` — Vercel Python entrypoint that exports `app`.
- `index.html` — primary web studio UI (self-contained; served at `/`).
- `mcp_server/server.py` / `mcp_server/__main__.py` — FastMCP server and stdio entry.

## Core Python packages

- `ai_elements/` — pure, Flet-independent state/logic models for AI Elements components. Safe to import in serverless/web runtimes.
- `ai_gateway/` — optional Vercel AI SDK / AI Gateway integration (provider detection, streaming adapter, structured-output/agent helpers). Import-safe when `ai` is not installed; enabled via env config.
- `flet_app/` — optional Flet desktop renderers for AI Elements. Not required by `app.py`; keep imports isolated from web runtime paths. Renderer modules now cover agent, attachments, audio player, chain-of-thought, code block, commit, confirmation, context, environment variables, file tree, image, inline citation, JSX preview, message/branch, mic selector, model selector, open-in-chat, package info, persona, plan, queue, reasoning, schema display, shimmer, snippet, stack trace, terminal, tool, and web preview (plus `main.py` desktop demo).
- `mcp_server/` — MCP server package (tools, resources, prompts, services, auth/rate-limit config).
- `config.py`, `llm_service.py`, `prompts.py` — shared app configuration and LLM/prompt services.

## Web/static assets

- `index.html` — current studio UI.
- `index.js`, `style.css` — legacy static assets still served for compatibility (`/index.js`, `/style.css`) and included in Vercel builds; not used by `index.html`.
- `favicon.ico` — favicon.

## Data / plugins / scripts

- `plugin/Web3-Dataset/` — dataset assets, audits, gas profiles, and validation scripts.
- `plugin/web3-platform/` — separate web3 platform workspace (contracts/apps/tests) with its own CI path.
- `scripts/` — local data/training utilities (`seed_data.py`, `train_dataset.py`).
- `data/` — runtime/generated local data (db, exports, dataset metadata). Most payload dirs are gitignored; keep `.gitkeep`/metadata as needed.
- `configs/` — local model/training config files (not required by the FastAPI runtime).

## Configuration / deployment

- `requirements.txt` — Vercel/runtime dependency manifest (inlined).
- `requirements/` — split dependency manifests (`base.txt`, `dev.txt`, etc.); `base.txt` mirrors the runtime set.
- `pyproject.toml` — package metadata for `ai-elements-py` (`ai_elements`, `flet_app`).
- `vercel.json`, `.vercelignore`, `.python-version` — Vercel deployment config (Python version aligned with CI).
- `Dockerfile`, `docker-compose.yml` — container runtime.
- `.github/workflows/` — CI (`app-ci.yml` for Python app, `web3-platform-ci.yml` for plugin workspace).

## Tests

- `tests/` — pytest tests (currently MCP agent/skill smoke tests).

## Notes

- `flet_app/dist/` is local build output (ignored).
- Generated caches (`__pycache__/`, `.pytest_cache/`, `.ruff_cache/`) are ignored.
- Avoid moving Vercel-served root files without updating `app.py` routes and `vercel.json` `includeFiles`.
