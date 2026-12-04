# Production Readiness Checklist

## Verified in this environment

- [x] Data seeding/migration: `python scripts/seed_data.py` creates `data/dataset/*`, `data/db/migrations/001_init.sql`, `data/db/seeds/dataset_records.sql`, and seeds `data/db/web3coders.sqlite3` (24 records).
- [x] Dataset validation: `python -m compileall plugin/Web3-Dataset/...` and `validate.py --no-compile --check-metadata --check-duplicates` pass.
- [x] Web3 platform backend typecheck/build pass after config hardening.
- [x] Storefront baseline: `Web3CodersStorefront` contract + backend catalog/product/order endpoints + API client + demo UI components wired.
- [x] Security baseline: no-auto-sign, wallet nonce+signature auth, tx preview warnings, env-based config, secret scan workflow, audit report workflow, no hardcoded production session secret.

## Environment-blocked / external verification required

- [ ] Hardhat tests on Windows EDR/Application Control; run in Linux CI/WSL/allowed env.
- [ ] Foundry `forge` not installed locally; run Foundry tests in CI.
- [ ] Demo-dapp Vite production build not reliably completed in this environment; CI now includes build step.
- [ ] Live Reown AppKit verification requires real `VITE_REOWN_PROJECT_ID`, browser/mobile QA.
- [ ] Solana full parity/SIWS/tx flows require live QA and adapter/runtime validation.

## Production gaps (must close)

- [ ] Replace dev SQLite with managed Postgres/SQLite service, migrations, backups, secret rotation.
- [ ] Storefront productionization: on-chain event indexer/reconciliation, tx receipt/payment verification before fulfillment, refunds/disputes, inventory race hardening, seller/admin moderation/compliance, fraud monitoring.
- [ ] Real DeFi/NFT integrations: vetted SDKs/indexers, allowlists, tx simulation, legal/compliance review.
- [ ] Security hardening: contract allowlist for arbitrary calls, enforced SCA policy/SBOM, threat model, pentest/external audit, observability/alerting, incident runbooks.
- [ ] E2E QA: Playwright/browser tests, staging smoke tests, mainnet/testnet release gates.

## Security Rules Enforced

- No private keys/seed phrases in repo.
- Wallet address alone is not authentication; nonce + signature verification required.
- No automatic transaction signing/broadcast on server.
- Transaction preview returns warnings.
- Storefront contract uses checks-effects-interactions, ReentrancyGuard, Pausable, Ownable, SafeERC20, capped fees, and pull withdrawals.
- Storefront API orders with tx hashes are `pending_verification` and must not be treated as fulfilled until on-chain verification is implemented.
