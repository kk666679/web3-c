# Web3 Platform Runbook

## Local Development

```bash
cd plugin/web3-platform
cp .env.example .env
cp apps/backend/.env.example apps/backend/.env
cp apps/demo-dapp/.env.example apps/demo-dapp/.env
# set VITE_REOWN_PROJECT_ID and required RPC_* / SESSION_SECRET values
pnpm install
pnpm typecheck
pnpm test
pnpm build
pnpm dev:backend
pnpm dev:demo
```

## Docker (platform stack)

```bash
cd plugin/web3-platform
cp .env.example .env
# set SESSION_SECRET (>=32 chars), VITE_REOWN_PROJECT_ID, RPC_*
docker compose up --build
# backend: http://localhost:8787/health
# demo:    http://localhost:5173
```

## Data / Dataset / DB

From repo root:

```bash
python scripts/seed_data.py
```

Outputs: `data/dataset/*`, `data/db/migrations/001_init.sql`, `data/db/seeds/dataset_records.sql`, `data/db/web3coders.sqlite3`.

## Required Environment

- `VITE_REOWN_PROJECT_ID` - required for live wallet modal/connect.
- `RPC_*` - per-chain RPC endpoints; do not rely on public defaults in production.
- `SESSION_SECRET` - >= 32 random chars.
- `DATABASE_URL` - `file:./data/web3-platform.db` for local, managed DB in production.

## Production Controls

- Run behind TLS termination and reverse proxy.
- Set strict `CORS_ORIGIN`.
- Enable rate limiting and WAF rules.
- Persist audit logs to centralized logging.
- Use dependency audit + secret scanning in CI.
- Use testnet staging before mainnet.
- Never auto-sign or auto-broadcast user transactions.

## Known Limitations

- Hardhat EDR native binding may fail on some Windows setups; CI uses Linux.
- Live Reown wallet QA requires real project ID and manual device/browser testing.
- Solana support is capability-gated; full SIWS/tx flows need dedicated implementation and QA.
- Storefront backend catalog is off-chain index; production requires on-chain event/indexer reconciliation and receipt verification before fulfillment.