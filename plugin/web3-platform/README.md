# Web3Coders Web3 Platform

Modular, extensible Web3 platform under `plugin/web3-platform/`. It is additive to the existing FastAPI chat app and preserves `plugin/Web3-Dataset/`.

## Packages

- `@web3coders/core` - chain registry, RPC/provider management, adapters, tx/gas/receipt/event utilities.
- `@web3coders/wallet` - Reown AppKit integration and unified wallet/session state.
- `@web3coders/contracts` - ABI registry, contract read/write/deploy/verification hooks.
- `@web3coders/defi` - DeFi adapters with risk controls and transaction previews.
- `@web3coders/nft` - token/NFT/IPFS/marketplace adapters.
- `@web3coders/security` - validation, nonce/replay guards, tx checks, audit hooks.
- `@web3coders/api-client` - typed REST/GraphQL/WS client.
- `@web3coders/dapp-ui` - reusable dApp components.

## Apps

- `apps/demo-dapp` - reference dApp.
- `apps/backend` - API, auth, indexing, monitoring.

## Quick Start

```bash
cd plugin/web3-platform
cp .env.example .env
cp apps/backend/.env.example apps/backend/.env
cp apps/demo-dapp/.env.example apps/demo-dapp/.env
pnpm install
pnpm build
pnpm test
pnpm dev:backend   # http://localhost:8787
pnpm dev:demo      # http://localhost:5173
```

## Security Rules

- Never expose private keys, seed phrases, or server secrets to the client.
- Never auto-sign or auto-send transactions.
- Wallet address alone is not authentication; use signed-message auth with server nonce validation.
- Use allowlists and explicit confirmation for contract interactions.
