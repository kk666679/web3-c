# Web3 Platform - Gaps Closed / Remaining

## Addressed in recent passes

- **Config hardening**: env-driven backend config; production requires strong `SESSION_SECRET` (>=32 chars), dev/test uses ephemeral secret if unset (no hardcoded secret). CORS allowlist, body limit, rate limit, health endpoint.
- **RPC**: chain-aware RPC selection for `/chains/:chainId/gas`; no auto-sign/auto-broadcast. Deeper RPC failover/circuit-breaker remains package-level where implemented.
- **Auth**: SIWE-like EIP-4361 nonce flow, signature verification, JWT sessions, nonce replay checks, sqlite/in-memory fallback, audit log.
- **Tx safety**: `/tx/preview` returns warnings; UI requires explicit wallet confirmation.
- **Storefront baseline**: `Web3CodersStorefront` contract (Hardhat + Foundry), backend catalog/product/order endpoints, API client methods, demo UI. Orders with tx hash are marked `pending_verification` and response warns fulfillment requires on-chain verification.
- **CI**: web3-platform workflow runs typecheck/test/build, Hardhat compile/test, demo build, Foundry install+test, audit report + gitleaks.

## Still open (production)

- **Environment-blocked local verification**: Hardhat tests on Windows EDR/Application Control; Foundry not installed locally; demo-dapp Vite build not reliably confirmed locally; full root pnpm typecheck/test not single-command green; live Reown/browser/mobile/Solana QA needs credentials/devices.
- **Storefront productionization**: on-chain event indexer/reconciliation, verify tx receipt/token transfer/value/recipient before fulfillment, idempotent order settlement, refunds/disputes, inventory race hardening, seller/admin moderation, KYC/tax/shipping/legal/compliance, anti-fraud monitoring.
- **Backend persistence/ops**: managed Postgres, migrations, backups, secret rotation, centralized audit/metrics/logging, alerting, runbooks.
- **Security/QA**: enforced dependency/SCA/SBOM gates, contract call allowlists, tx simulation, Playwright e2e, threat model, external smart-contract audit.
- **Real integrations**: Reown/AppKit live QA, Solana SIWS/tx flows, real DeFi adapters/allowlists/simulations, NFT indexer/IPFS/marketplace integrations.
