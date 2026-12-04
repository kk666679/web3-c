# Security Checklist

## Enforced in code/config

- [x] No private keys/seed phrases in source.
- [x] Env-based configuration (`.env.example` files; runtime env vars). No hardcoded production secrets.
- [x] Backend refuses weak/missing `SESSION_SECRET` in production; dev/test uses ephemeral secret if unset.
- [x] Wallet address alone is not authentication; nonce + signature verification required.
- [x] Transaction preview endpoint warns about calldata/value; server never signs/broadcasts user txs.
- [x] Storefront contract: ReentrancyGuard, SafeERC20, Pausable, Ownable, capped fees, pull withdrawals.
- [x] CI includes secret scan (gitleaks) and dependency audit report workflow.

## Required before production

- [ ] Managed DB + migrations/backups/secret rotation (SQLite dev only; in-memory fallback is non-persistent).
- [ ] On-chain receipt/indexer verification before storefront fulfillment; fraud/dispute/refund controls.
- [ ] Contract allowlist enforcement for arbitrary contract calls and tx simulation.
- [ ] Enforced dependency audit policy (fail thresholds), SBOM, SCA gates.
- [ ] E2E security tests, threat model, incident runbooks, monitoring/alerting.
- [ ] External smart-contract audit and formalized release process.
