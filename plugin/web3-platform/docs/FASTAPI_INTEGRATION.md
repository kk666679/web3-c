# Web3 Platform Integration

## FastAPI

Add a router or static mount for the built demo dApp:

```python
from fastapi.staticfiles import StaticFiles
app.mount("/web3", StaticFiles(directory="plugin/web3-platform/apps/demo-dapp/dist", html=True), name="web3")
```

## Environment

Set Reown project ID and RPC endpoints in `plugin/web3-platform/.env` before building the demo.

## Backend

Run `plugin/web3-platform/apps/backend` for nonce-based signature verification. Do not accept wallet address alone as auth.
