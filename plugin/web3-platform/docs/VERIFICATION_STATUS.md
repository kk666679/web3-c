# Verification Status

| Area | Status | Notes |
|---|---|---|
| Data seed/migrate | PASS (local) | `python scripts/seed_data.py` generates `data/dataset/*`, SQL migration/seed, and seeds `data/db/web3coders.sqlite3` (24 records). |
| Dataset validation | PASS (local) | `compileall` + `validate.py --no-compile --check-metadata --check-duplicates` pass. |
| Backend typecheck/build | PASS (local) | Express API builds after config hardening (env validation, CORS allowlist, testable start/stop). |
| Package typecheck/build | PASS (prior local run) | Workspace packages build/typecheck in prior verification. |
| Platform integration tests | PASS (prior local run) | `plugin/web3-platform/tests` integration pass in prior verification. |
| Hardhat compile | PASS (prior local run) | Contracts compile, including `Web3CodersStorefront`. |
| Hardhat tests | BLOCKED (Windows EDR) | Native binding blocked by Windows Application Control; run in Linux CI/WSL/allowed env. |
| Foundry tests | BLOCKED locally | `forge` not installed locally; CI workflow now includes Foundry install + `forge test`. |
| Demo dApp build | CI-configured / local unconfirmed | Vite build step present in CI with env vars; local completion not reliably confirmed in this Windows env. |
| Live Reown/AppKit QA | EXTERNAL | Requires real `VITE_REOWN_PROJECT_ID`, browser/mobile QA. |
| Solana parity/SIWS | PARTIAL | Optional adapter wiring present; live QA required. |
| Storefront productionization | PARTIAL | Contract+API+UI scaffold present; orders marked `pending_verification` when txHash supplied, but on-chain receipt/indexer reconciliation, fulfillment, disputes/refunds/compliance controls remain. |
