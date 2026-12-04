# Web3Coders Smart Contracts Dataset – 2026 Edition

**Version 2.2 (2026)** – Curated smart-contract dataset with source code, security/audit labels, gas profiles, and **Halal compliance tags** for Shariah-aware Web3 development. This edition also reflects newly added `plugin/web3-platform` modules/contracts (Reown/AppKit wallet stack, backend auth/tx-preview modules, and Hardhat/Foundry scaffold tokens).

---

## Dataset Description

A comprehensive, multi-chain dataset of smart contracts (Solidity, Vyper, Rust, and Move) with:

- Full source code, bytecode, and ABI
- Security audit outcomes (Slither, Mythril, Foundry/manual review where applicable)
- Gas consumption profiles (execution cost, deployment cost)
- **Halal compliance annotations** based on AAOIFI Shariah standards, including Riba, Gharar, and Maisir detection
- Fatwa references and compliance reports for Islamic finance applications
- Platform-aligned contract artifacts from `plugin/web3-platform` (e.g. `Web3CodersToken`, `FoundryToken`)

This dataset powers the **HalalChain Web3 Coders** AI assistant, enabling Shariah-compliant code generation and auditing.

- **Homepage:** [https://huggingface.co/datasets/KurniaKadir/Web3Coders](https://huggingface.co/datasets/KurniaKadir/Web3Coders)
- **Repository:** [https://github.com/kk666679/turbo-doodle](https://github.com/kk666679/turbo-doodle)

---

## Intended Uses

- **Smart Contract Development** - Train and fine-tune code generation models
- **Security Analysis** - Build vulnerability detection and audit automation
- **Gas Optimization Research** - Benchmark and optimize gas usage
- **ABI & API Generation** - Synthesize interfaces and client libraries
- **Shariah-Compliant DeFi** - Identify and enforce Islamic finance rules in DeFi protocols
- **Web3 Platform Alignment** - Provide dataset examples aligned with `plugin/web3-platform` packages (core/wallet/contracts/security/defi/nft/api-client/dapp-ui/backend)

---

## Dataset Structure

```bash
.
├── data/                    # Processed dataset (Parquet)
│   ├── train.parquet
│   ├── validation.parquet
│   └── test.parquet
├── source_contracts/        # Original Solidity/Vyper/Move/Rust files
├── audits/                  # JSON security reports
├── gas_profiles/            # Execution cost analyses
├── halal_compliance/        # AAOIFI compliance status & fatwa references
├── metadata/                # Contract labels, categories, and tags
├── scripts/                 # Preprocess/validate tooling
├── dataset.py               # Local/HF dataset loader
├── train.parquet            # Root split mirrors (for loader convenience)
├── validation.parquet
└── test.parquet
```

---

## Web3 Platform Module Mapping (2026-12-04)

Newly added `plugin/web3-platform` modules are reflected in dataset metadata and platform-aligned contract artifacts:

| Platform module | Dataset reflection |
|---|---|
| `packages/core` (viem chain registry/RPC/capabilities) | Contract metadata and validation scripts include multi-chain context; EVM/Solana capability awareness documented |
| `packages/wallet` (Reown AppKit/Wagmi, optional Solana adapter) | Wallet/connect-focused platform token examples included (`Web3CodersToken`) and documented in manifest tags |
| `packages/contracts` (ABI registry, ERC20/721/1155, read service) | ERC standard coverage retained; platform ERC20 contracts added with ABI/bytecode fields in parquet schema |
| `packages/security` (nonce/signature/tx preview) | Audit/compliance records emphasize signature/tx-preview safety and no-auto-sign assumptions |
| `packages/defi` (quote/allowance/approval helpers) | Existing DeFi/Islamic finance contracts retained; compliance notes distinguish riba/speculation risks |
| `packages/nft` (metadata/IPFS gateway) | NFT contracts and metadata/gas/audit records retained |
| `packages/api-client` + `apps/backend` (SIWE-like auth, JWT, tx preview) | Dataset tooling/docs reference platform auth/preview flows; no private keys/secrets included |
| `apps/demo-dapp` + `packages/dapp-ui` | Dataset includes UI/platform-aligned token artifacts for demo flows |
| `contracts` (Hardhat + Foundry scaffold) | `Web3CodersToken.sol` and `FoundryToken.sol` added to source/audit/gas/compliance/manifest/splits |

---

## Usage Example

```python
from datasets import load_dataset

# Load local parquet splits from this directory
dataset = load_dataset("parquet", data_files={
    "train": "plugin/Web3-Dataset/train.parquet",
    "validation": "plugin/Web3-Dataset/validation.parquet",
    "test": "plugin/Web3-Dataset/test.parquet",
})

# Filter for Halal-compliant contracts
halal_contracts = dataset["train"].filter(
    lambda x: x["halal_compliance"] == "compliant"
)

# Access security-audited contracts
secure_contracts = dataset["train"].filter(
    lambda x: x["security_audit"] == "pass"
)

# Platform-aligned token examples
platform_tokens = dataset["train"].filter(
    lambda x: "Web3CodersToken" in x["source_code"] or "FoundryToken" in x["source_code"]
)
```

---

## Dataset Creation (2026 Update)

### Sources

The current repository snapshot contains **24** curated contracts across Solidity, Vyper, Rust, and Move, with manifest, audit, gas, and Shariah-compliance metadata. See `metadata/manifest.json` for the authoritative inventory.

### Annotation Process

1. **Security Analysis**:
   - Slither/Mythril/manual review for Solidity contracts where tooling is available
   - Foundry/Hardhat compile/test signals for platform scaffold contracts (environment permitting)

2. **Gas Profiling**:
   - Hardhat gas reports / Foundry snapshots / curated estimates recorded in `gas_profiles/`

3. **Halal Compliance Checking**:
   - AAOIFI standards review (Riba/Gharar/Maisir)
   - Manual Shariah review notes in `halal_compliance/`

4. **Platform Alignment**:
   - Map new `plugin/web3-platform` modules/contracts into dataset metadata and splits
   - Keep schema stable for downstream tooling

---

## Validation

```bash
python -m compileall plugin/Web3-Dataset/dataset.py plugin/Web3-Dataset/scripts/preprocess.py plugin/Web3-Dataset/scripts/validate.py
python plugin/Web3-Dataset/scripts/validate.py --source-root plugin/Web3-Dataset/source_contracts --data-root plugin/Web3-Dataset/data --no-compile --check-metadata --check-duplicates
```

---

## License

Apache 2.0 (see repository license metadata where applicable).