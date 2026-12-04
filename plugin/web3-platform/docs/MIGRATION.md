# Migration Guide

## Existing App

The existing FastAPI chat app remains the root application. The new Web3 platform is additive under `plugin/web3-platform/`.

## Adoption Steps

1. Install Node 20+ and pnpm.
2. `cd plugin/web3-platform && cp .env.example .env`
3. Set `VITE_REOWN_PROJECT_ID` and RPC URLs.
4. `pnpm install`
5. `pnpm build && pnpm test`
6. Run backend: `pnpm dev:backend`
7. Run demo dApp: `pnpm dev:demo`

## Integration Options

- Embed demo-dapp build under FastAPI static routes.
- Use `@web3coders/api-client` from frontend to backend auth/tx endpoints.
- Import `@web3coders/core` in backend/indexer services for chain config and adapters.
