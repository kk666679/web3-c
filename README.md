---
title: Web3Coders
emoji: 🌐
colorFrom: blue
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: Web3Coders Smart Contract Specialist
---

Web3Coders is a FastAPI-backed AI coding assistant tuned for Solidity, DeFi, and Shariah-compliant smart contract design. It includes a FastMCP Streamable HTTP endpoint for agents and an interactive studio UI with AI Elements state-driven panels.

## Features

- OpenAI-compatible LLM streaming (optional `LLM_API_KEY`; local fallback when unset)
- Optional Vercel AI SDK / AI Gateway provider (`AI_SDK_ENABLED=true`, `AI_GATEWAY_API_KEY` / Vercel OIDC when configured) with fallback to existing provider
- SSE chat endpoint for token-by-token responses
- Interactive studio UI (`/`) with collapsible/resizable panels and AI Elements demo controls (`/api/ui/components`, `/api/ui/demo/*`)
- AI Elements Python state/logic package (`ai_elements/`) with optional Flet renderers (`flet_app/`)
- FastMCP Streamable HTTP endpoint at `/mcp` (tools, resources, prompts)
- MCP webhook and OAuth callback endpoints for integrations
- Async local file I/O via `aiofiles` and async S3/blob storage via `aioboto3`
- Security-first Solidity guidance with Shariah-compliance constraints
- Docker/Vercel deployment (Python 3.14)

## Architecture Overview

```mermaid
flowchart TB
    subgraph Client["Clients"]
        Browser["Browser UI<br/>index.html"]
        Agent["AI Agents / MCP Clients"]
        Integrations["External Integrations<br/>(webhooks, OAuth)"]
    end

    subgraph App["FastAPI App (app.py)"]
        API["REST / SSE API"]
        Chat["SSE Chat Endpoint"]
        Health["Health / Config / Metrics"]
        MCPMount["MCP Mount<br/>/mcp"]
        Webhook["Webhook<br/>/api/webhooks/mcp"]
        Callback["OAuth Callback<br/>/api/oauth/callback"]
    end

    subgraph Core["Core Services"]
        LLM["llm_service.py<br/>OpenAI-compatible streaming"]
        Prompts["prompts.py<br/>System Prompt"]
    end

    subgraph MCPServer["mcp_server/ (FastMCP)"]
        Tools["Tools"]
        Resources["Resources"]
        MCPPrompts["Prompts"]
        Services["Services"]
    end

    subgraph Storage["Runtime Storage (data/)"]
        Raw["raw/"]
        Processed["processed/"]
        Uploads["uploads/"]
        Embeddings["embeddings/"]
        Cache["cache/"]
        Blobs["blobs/"]
    end

    subgraph External["External Providers"]
        LLMProvider["LLM Provider<br/>(OpenAI-compatible)"]
        S3["S3-Compatible Blob<br/>(aioboto3, optional)"]
    end

    Browser --> API
    Agent --> MCPMount
    Integrations --> Webhook
    Integrations --> Callback

    API --> Chat
    API --> Health
    MCPMount --> MCPServer
    Chat --> LLM
    Chat --> Prompts

    MCPServer --> LLM
    MCPServer --> Storage

    LLM --> LLMProvider
    LLM -.->|fallback when<br/>LLM_API_KEY unset| LLM
    MCPServer --> S3

    Storage --> S3
    Storage --> Raw
    Storage --> Processed
    Storage --> Uploads
    Storage --> Embeddings
    Storage --> Cache
```

## Quick Start

1. Copy `.env.example` to `.env` and set values as needed.
2. Optional: set `LLM_API_KEY` for live model responses. Leave it empty to run in local fallback mode.
3. Install dependencies: `pip install -r requirements/dev.txt`
4. Start the app: `python -m uvicorn app:app --host 0.0.0.0 --port 7860`
5. Open `http://127.0.0.1:7860/` (or `http://localhost:7860/`). `0.0.0.0` is a bind address, not a browser URL.
6. UI components catalog: `http://127.0.0.1:7860/api/ui/components` (preview: `/ui/components`).
7. MCP endpoint: `http://127.0.0.1:7860/mcp` (Streamable HTTP). Status: `http://127.0.0.1:7860/api/mcp/status`.

### Startup Flow

```mermaid
sequenceDiagram
    autonumber
    participant Dev as Developer
    participant Env as .env
    participant Pip as pip
    participant Uvicorn as uvicorn
    participant App as FastAPI App
    participant MCP as FastMCP Server

    Dev->>Env: Copy .env.example -> .env
    Dev->>Env: Set LLM_API_KEY (optional)
    Dev->>Pip: pip install -r requirements/dev.txt
    Dev->>Uvicorn: python -m uvicorn app:app --host 0.0.0.0 --port 7860
    Uvicorn->>App: Load app.py (config.py loads .env)
    App->>MCP: Mount Streamable HTTP at /mcp
    App-->>Dev: Serving on http://127.0.0.1:7860/
    Dev->>App: GET /api/mcp/status
    App-->>Dev: MCP status OK
```

## Repository Layout

- `app.py` - FastAPI app, SSE chat endpoint, health/config/metrics, MCP mount, AI Elements catalog/demo/action endpoints
- `api/index.py` - Vercel Python entrypoint (`app`)
- `index.html` - self-contained studio UI (interactive AI Elements panels, editor/preview/assistant)
- `index.js`, `style.css` - legacy static assets served for compatibility (`/index.js`, `/style.css`)
- `llm_service.py` - OpenAI-compatible LLM streaming, `.env` loading, fallback behavior
- `prompts.py` - Web3Coders system prompt
- `config.py` - shared runtime configuration
- `ai_elements/` - pure Python AI Elements state/logic models (no Flet dependency)
- `flet_app/` - optional Flet desktop renderers for AI Elements (not required by web runtime)
- `mcp_server/` - FastMCP server, tools, resources, prompts, services
- `tests/` - pytest smoke/integration tests
- `docs/REPOSITORY_STRUCTURE.md` - current structure/ownership map
- `plugin/Web3-Dataset/` - curated smart-contract dataset, metadata, and tooling
- `plugin/web3-platform/` - web3 platform workspace (contracts/apps/tests)
- `configs/` - local model/training/inference config artifacts
- `requirements/` - dependency manifests (`base.txt`, `dev.txt`, aliases)
- `.github/workflows/` - CI (`app-ci.yml`, `web3-platform-ci.yml`)

### Repository Map

```mermaid
graph LR
    Root["Repository Root"]
    Root --> AppPy["app.py"]
    Root --> Api["api/index.py"]
    Root --> UI["index.html"]
    Root --> Legacy["index.js / style.css"]
    Root --> LLMSvc["llm_service.py"]
    Root --> PromptsPy["prompts.py"]
    Root --> ConfigPy["config.py"]
    Root --> AI["ai_elements/"]
    Root --> Flet["flet_app/"]
    Root --> MCPSrv["mcp_server/"]
    Root --> Tests["tests/"]
    Root --> Docs["docs/"]
    Root --> Plugin["plugin/"]
    Root --> Configs["configs/"]
    Root --> Reqs["requirements/"]
    Root --> CI[".github/workflows/"]

    AI --> AIState["state/logic models"]
    Flet --> FletRenderers["optional desktop renderers"]
    MCPSrv --> Tools["tools"]
    MCPSrv --> Res["resources"]
    MCPSrv --> Prm["prompts"]
    MCPSrv --> Svc["services"]

    Plugin --> Dataset["Web3-Dataset/"]
    Plugin --> Platform["web3-platform/"]
    Dataset --> Source["source_contracts/"]
    Dataset --> Data["data/ (parquet)"]
    Dataset --> Scripts["scripts/ (validate, preprocess)"]

    Reqs --> BaseTxt["base.txt / dev.txt"]
```

## MCP (FastMCP)

The MCP server is exposed as Streamable HTTP at `/mcp` and mounted into the main FastAPI app.

### MCP Capabilities

- Web3 tools: `search_web3_contract_dataset`, `get_web3_contract`, `check_shariah_contract`, `audit_solidity_contract`, `explain_solidity_contract`
- Data tools: `blob_upload`, `blob_download`, `blob_presign`, `list_data_files`
- Embedding/vector tools: `embed_text`, `embed_batch`, `vector_upsert`, `vector_query`, `vector_delete`
- LLM tools: `chat_completion`, `stream_completion`
- Resources: `web3coders://config/runtime`, `web3coders://data/layout`, `web3coders://shariah/principles/{primitive}`, `web3coders://dataset/{contract_id}`
- Prompts: `audit_solidity_contract`, `design_shariah_contract`, `generate_foundry_tests`

### MCP Capability Map

```mermaid
requirementDiagram
    requirement llm_streaming {
        id: "REQ-001"
        text: "Chat must stream tokens via SSE"
        risk: Medium
        verifymethod: Test
    }
    requirement shariah_compliance {
        id: "REQ-002"
        text: "Contracts must pass Shariah compliance checks"
        risk: High
        verifymethod: Analysis
    }
    requirement blob_backends {
        id: "REQ-003"
        text: "Blob storage supports local (aiofiles) and S3 (aioboto3)"
        risk: Low
        verifymethod: Test
    }
    requirement mcp_auth {
        id: "REQ-004"
        text: "Privileged MCP tools require auth token / OAuth"
        risk: High
        verifymethod: Inspection
    }

    element chat_sse {
        type: "FastAPI endpoint"
    }
    element shariah_tool {
        type: "MCP tool"
    }
    element blob_service {
        type: "service"
    }
    element mcp_gateway {
        type: "middleware"
    }

    chat_sse - satisfies -> llm_streaming
    shariah_tool - satisfies -> shariah_compliance
    blob_service - satisfies -> blob_backends
    mcp_gateway - satisfies -> mcp_auth
```

### Agent Interaction Flow

```mermaid
sequenceDiagram
    autonumber
    participant Agent as AI Agent (MCP Client)
    participant MCP as FastMCP /mcp
    participant Tools as Tools Layer
    participant LLM as llm_service.py
    participant Store as data/ or S3

    Agent->>MCP: Streamable HTTP request (discover)
    MCP-->>Agent: Tools / Resources / Prompts list

    Agent->>MCP: Call tool (e.g. audit_solidity_contract)
    MCP->>Tools: Dispatch tool
    Tools->>LLM: stream_completion (or chat_completion)
    LLM-->>Tools: Streamed tokens
    Tools-->>MCP: Result
    MCP-->>Agent: Streamed HTTP response

    Agent->>MCP: Call data tool (blob_upload)
    MCP->>Tools: blob_upload
    Tools->>Store: aiofiles (local) OR aioboto3 (S3)
    Store-->>Tools: OK
    Tools-->>Agent: Upload confirmation

    Agent->>MCP: Read resource (web3coders://dataset/{id})
    MCP-->>Agent: Dataset resource payload
```

### Runtime Data

Runtime storage lives in `data/` (gitignored content, keep `.gitkeep`):

```text
data/
  raw/ processed/ uploads/ embeddings/ cache/ blobs/
```

Configure with `WEB3CODERS_DATA_DIR`, `WEB3CODERS_DATASET_DIR`, `WEB3CODERS_VECTOR_BACKEND`.

```mermaid
graph TB
    DataDir["WEB3CODERS_DATA_DIR<br/>(default ./data)"]
    DataDir --> Raw["raw/"]
    DataDir --> Processed["processed/"]
    DataDir --> Uploads["uploads/"]
    DataDir --> Embeddings["embeddings/"]
    DataDir --> Cache["cache/"]
    DataDir --> Blobs["blobs/"]

    DatasetDir["WEB3CODERS_DATASET_DIR<br/>(default ./plugin/Web3-Dataset)"]
    VectorBackend["WEB3CODERS_VECTOR_BACKEND<br/>(default memory)"]

    Blobs --> Provider{"BLOB_PROVIDER"}
    Provider -->|local| LocalFS["aiofiles<br/>async local FS"]
    Provider -->|s3| S3Store["aioboto3<br/>S3-compatible"]
```

Blob storage backends:
- `WEB3CODERS_BLOB_PROVIDER=local` (default): async local file storage via `aiofiles`
- `WEB3CODERS_BLOB_PROVIDER=s3`: async S3-compatible storage via `aioboto3`

S3 env vars (used when `BLOB_PROVIDER=s3`): `WEB3CODERS_S3_BUCKET`, `WEB3CODERS_S3_REGION`, `WEB3CODERS_S3_ENDPOINT_URL`, `WEB3CODERS_S3_PREFIX`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`.

```mermaid
flowchart LR
    Req["Blob Request<br/>(upload/download/presign)"]
    Req --> Switch{"WEB3CODERS_BLOB_PROVIDER"}
    Switch -->|local| Aio["aiofiles<br/>data/blobs/"]
    Switch -->|s3| Boto["aioboto3"]
    Boto --> S3["S3 Bucket<br/>WEB3CODERS_S3_BUCKET<br/>region / endpoint / prefix"]
    Aio --> Done["Response"]
    S3 --> Done
```

### Local MCP Check

```bash
python -m uvicorn app:app --host 127.0.0.1 --port 7860
# MCP endpoint: http://127.0.0.1:7860/mcp
# MCP status:   http://127.0.0.1:7860/api/mcp/status
# Webhook:      http://127.0.0.1:7860/api/webhooks/mcp
# Callback:     http://127.0.0.1:7860/api/oauth/callback
```

### Production Domain (`kurnia-kadir.xyz`)

Configure these public endpoints behind TLS/reverse proxy:

| Purpose | URL |
|---|---|
| MCP (Streamable HTTP) | `https://kurnia-kadir.xyz/mcp` |
| Webhook | `https://kurnia-kadir.xyz/api/webhooks/mcp` |
| OAuth callback / Redirect URI | `https://kurnia-kadir.xyz/api/oauth/callback` |

```mermaid
flowchart TB
    Internet["Internet / AI Agents"]
    Proxy["Reverse Proxy<br/>TLS termination<br/>kurnia-kadir.xyz"]
    App["FastAPI App :7860"]

    Internet -->|https| Proxy
    Proxy -->|/mcp| MCP["/mcp<br/>Streamable HTTP"]
    Proxy -->|/api/webhooks/mcp| WH["/api/webhooks/mcp"]
    Proxy -->|/api/oauth/callback| CB["/api/oauth/callback"]
    MCP --> App
    WH --> App
    CB --> App
```

Set in `.env`:

```env
WEB3CODERS_DOMAIN_URL=https://kurnia-kadir.xyz
WEB3CODERS_MCP_PATH=/mcp
WEB3CODERS_WEBHOOK_PATH=/api/webhooks/mcp
WEB3CODERS_CALLBACK_PATH=/api/oauth/callback
WEB3CODERS_REDIRECT_URI=https://kurnia-kadir.xyz/api/oauth/callback
WEB3CODERS_WEBHOOK_SECRET=<shared-secret>
```

Security notes: validate Origin/Host, require webhook secrets/signatures, add OAuth/client auth before exposing privileged tools, and sandbox any future compile/exec tools.

## Configuration (seamless)

All runtime config is env-driven via `.env` (loaded by `config.py`). Copy `.env.example` to `.env`.

| Group | Key vars | Default |
|---|---|---|
| App | `HOST`, `PORT`, `LOG_LEVEL`, `CORS_ALLOW_ORIGINS` | `0.0.0.0`, `7860`, `info`, `*` |
| LLM | `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` | empty (fallback), empty, `Qwen/Qwen2.5-Coder-32B-Instruct` |
| MCP/domain | `WEB3CODERS_DOMAIN_URL`, `WEB3CODERS_MCP_PATH`, `WEB3CODERS_WEBHOOK_PATH`, `WEB3CODERS_CALLBACK_PATH`, `WEB3CODERS_REDIRECT_URI` | `https://kurnia-kadir.xyz`, `/mcp`, `/api/webhooks/mcp`, `/api/oauth/callback` |
| Security | `WEB3CODERS_WEBHOOK_SECRET`, `WEB3CODERS_MCP_AUTH_TOKEN` | empty |
| Data | `WEB3CODERS_DATA_DIR`, `WEB3CODERS_DATASET_DIR`, `WEB3CODERS_VECTOR_BACKEND` | `./data`, `./plugin/Web3-Dataset`, `memory` |
| Blob/S3 | `WEB3CODERS_BLOB_PROVIDER`, `WEB3CODERS_S3_BUCKET`, `WEB3CODERS_S3_REGION`, `WEB3CODERS_S3_ENDPOINT_URL`, `WEB3CODERS_S3_PREFIX`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | `local`, empty, `us-east-1`, empty, empty, empty, empty |

```mermaid
flowchart LR
    EnvFile[".env"]
    Config["config.py"]
    AppPy["app.py"]
    LLMSvc["llm_service.py"]
    MCP["mcp_server/"]

    EnvFile --> Config
    Config --> AppPy
    Config --> LLMSvc
    Config --> MCP

    subgraph Groups["Config Groups"]
        G1["App: HOST, PORT, LOG_LEVEL, CORS"]
        G2["LLM: API_KEY, BASE_URL, MODEL"]
        G3["MCP/Domain: URLs & paths"]
        G4["Security: webhook secret, MCP token"]
        G5["Data: data dir, dataset dir, vector backend"]
        G6["Blob/S3: provider, bucket, region, creds"]
    end

    Config --- Groups
```

Install:

```bash
python -m pip install -r requirements/dev.txt
```

Docker:

```bash
docker compose up --build
```

```mermaid
flowchart TB
    subgraph Docker["docker compose"]
        direction TB
        Build["build from Dockerfile"]
        Container["Container<br/>FastAPI + MCP<br/>port 7860"]
    end

    Source["Source repo<br/>(app, mcp_server, plugin, configs)"] --> Build
    Build --> Container
    EnvFile[".env / env vars"] --> Container
    Container -->|"exposes"| Port["0.0.0.0:7860"]
    Port --> Browser["Browser / MCP clients"]
```

## Dataset Tooling (`plugin/Web3-Dataset`)

- Install dataset tooling deps: `pip install -r plugin/Web3-Dataset/requirements.txt`
- Validate metadata: `python plugin/Web3-Dataset/scripts/validate.py --source-root plugin/Web3-Dataset/source_contracts --data-root plugin/Web3-Dataset/data --no-compile --check-metadata --check-duplicates`
- Build/refresh dataset artifacts from source+metadata: `python plugin/Web3-Dataset/scripts/preprocess.py` (where applicable)

```mermaid
flowchart LR
    subgraph Sources["Sources"]
        SC["source_contracts/"]
        Meta["metadata"]
    end

    subgraph Scripts["Scripts"]
        Validate["validate.py<br/>--check-metadata<br/>--check-duplicates"]
        Preprocess["preprocess.py"]
    end

    subgraph Outputs["Data Artifacts"]
        Train["train.parquet"]
        Val["validation.parquet"]
        Test["test.parquet"]
    end

    SC --> Validate
    Meta --> Validate
    SC --> Preprocess
    Meta --> Preprocess
    Preprocess --> Train
    Preprocess --> Val
    Preprocess --> Test
    Validate --> Report["Validation Report"]
```

## Training / Data Notes

- Training config points at `Web3Coders/Solidity-Smart-Contracts-Dataset` and local training paths in `configs/training_config.yaml`.
- Local plugin dataset splits are generated as Parquet in `plugin/Web3-Dataset/data/{train,validation,test}.parquet`.
- This repo contains both app runtime and dataset/plugin assets; install only the dependency set needed for your workflow.

```mermaid
flowchart LR
    DS["Web3Coders/Solidity-Smart-Contracts-Dataset<br/>(remote)"] --> TC["configs/training_config.yaml"]
    Local["Local training paths"] --> TC
    TC --> TrainJob["Training Job"]

    PluginData["plugin/Web3-Dataset/data/"] --> Splits["train.parquet<br/>validation.parquet<br/>test.parquet"]
    Splits --> TrainJob
    TrainJob --> Model["Trained Model / Artifacts"]
```

---

## Summary of Diagrams Added

| Section | Diagram Type | Purpose |
|---|---|---|
| Architecture Overview | `flowchart TB` | End-to-end component map (clients → app → MCP → storage → external providers) |
| Quick Start → Startup Flow | `sequenceDiagram` | Boot sequence from `.env` copy to MCP status check |
| Repository Layout → Repository Map | `graph LR` | File/directory hierarchy |
| MCP → Capability Map | `mindmap` | All tools/resources/prompts grouped by category |
| MCP → Agent Interaction Flow | `sequenceDiagram` | How an AI agent discovers and calls tools/resources |
| Runtime Data | `graph TB` + `flowchart LR` | Data directory layout and blob provider branching |
| Production Domain | `flowchart TB` | Reverse-proxy routing to public endpoints |
| Configuration | `flowchart LR` | `.env` → `config.py` → consumers, with config groups |
| Docker | `flowchart TB` | Compose build → container → exposed port |
| Dataset Tooling | `flowchart LR` | Validate/preprocess pipeline to Parquet splits |
| Training / Data Notes | `flowchart LR` | Dataset sources → training config → artifacts |