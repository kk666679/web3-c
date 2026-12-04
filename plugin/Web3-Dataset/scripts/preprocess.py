"""
Web3Coders Dataset Preprocessor – 2026 Edition (v2.0)

Preprocesses raw contract source files into the final dataset format:
- Compiles contracts to obtain bytecode and ABI (where applicable)
- Extracts security and gas metrics via Slither (Solidity) or equivalent
- Annotates with Halal compliance using HalalChain Compliance Checker
- Classifies contract type (DeFi, NFT, Token, etc.)
- Outputs JSONL files ready for Hugging Face dataset.

Usage:
    python scripts/preprocess.py --input source_contracts/ --output data/
    python scripts/preprocess.py --input source_contracts/ --output data/ --workers 8 --halal-api http://localhost:8000
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import aiofiles
import requests
from tqdm import tqdm

# ----------------------------------------------------------------------
# Language compilers/analyzers
# ----------------------------------------------------------------------

LANGUAGE_CONFIG = {
    "solidity": {
        "extensions": [".sol"],
        "compile_cmd": ["solc", "--combined-json", "bin,abi,hashes", "--optimize"],
        "analysis_module": "slither",
    },
    "vyper": {
        "extensions": [".vy"],
        "compile_cmd": ["vyper", "-f", "bytecode", "abi"],
    },
    "rust": {
        "extensions": [".rs"],
        "compile_cmd": ["rustc", "--emit=llvm-bc"],
        "note": "Rust contracts (e.g., Solana) require special handling; placeholder.",
    },
    "move": {
        "extensions": [".move"],
        "compile_cmd": ["move", "build"],
        "note": "Move contracts (Aptos/Sui) require separate tooling; placeholder.",
    },
}


def compile_solidity(file_path: Path) -> tuple[str | None, str | None]:
    """Compile Solidity and return (bytecode, abi)."""
    try:
        cmd = ["solc", "--combined-json", "bin,abi", str(file_path)]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            return None, None

        output = json.loads(result.stdout)
        contracts = output.get("contracts", {})
        if not contracts:
            return None, None

        contract_key = next(iter(contracts))
        contract_data = contracts[contract_key]
        return contract_data.get("bin"), contract_data.get("abi")
    except Exception as e:
        print(f"Compilation error for {file_path}: {e}", file=sys.stderr)
        return None, None


def compile_vyper(file_path: Path) -> tuple[str | None, str | None]:
    """Compile Vyper and return (bytecode, abi)."""
    try:
        bytecode_cmd = ["vyper", "-f", "bytecode", str(file_path)]
        bytecode_result = subprocess.run(bytecode_cmd, capture_output=True, text=True, timeout=30)
        if bytecode_result.returncode != 0:
            return None, None
        bytecode = bytecode_result.stdout.strip()

        abi_cmd = ["vyper", "-f", "abi", str(file_path)]
        abi_result = subprocess.run(abi_cmd, capture_output=True, text=True, timeout=30)
        if abi_result.returncode != 0:
            return bytecode, None
        return bytecode, abi_result.stdout.strip()
    except Exception as e:
        print(f"Compilation error for {file_path}: {e}", file=sys.stderr)
        return None, None


def analyze_solidity_security(file_path: Path) -> dict[str, Any]:
    """Use Slither to get security and gas info."""
    try:
        from slither import Slither

        slither = Slither(str(file_path))
        vulnerabilities = []
        for detector in slither.detectors:
            vulnerabilities.extend([v.name for v in detector.detect()])

        gas_info = {}
        for f in slither.functions:
            if f.gas_estimated:
                gas_info[f.name] = f.gas_estimated

        score = slither.get_code_quality_score() if hasattr(slither, "get_code_quality_score") else 0
        return {"vulnerabilities": vulnerabilities, "gas_estimates": gas_info, "slither_score": score}
    except ImportError:
        try:
            cmd = ["slither", str(file_path), "--json", "-"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if result.returncode != 0:
                return {"vulnerabilities": [], "gas_estimates": {}, "slither_score": 0}
            data = json.loads(result.stdout)
            vulns = []
            for detection in data.get("detectors", []):
                vulns.extend([issue["check"] for issue in detection.get("issues", [])])
            return {"vulnerabilities": vulns, "gas_estimates": {}, "slither_score": 0}
        except Exception:
            return {"vulnerabilities": [], "gas_estimates": {}, "slither_score": 0}
    except Exception as e:
        print(f"Slither analysis error for {file_path}: {e}", file=sys.stderr)
        return {"vulnerabilities": [], "gas_estimates": {}, "slither_score": 0}


def classify_contract_type(source_code: str) -> str:
    """Heuristic classification of contract type based on keywords and patterns."""
    source = source_code.lower()
    if "interface" in source and "erc20" in source:
        return "Token"
    elif "erc721" in source or "erc1155" in source:
        return "NFT"
    elif "dao" in source or "governance" in source or "proposal" in source:
        return "DAO"
    elif "lending" in source or "borrow" in source or "pool" in source:
        return "DeFi"
    elif "murabaha" in source or "mudarabah" in source or "islamic" in source:
        return "Islamic Finance"
    elif "staking" in source or "rewards" in source:
        return "Staking"
    else:
        return "General"


def check_halal_compliance(source_code: str, api_endpoint: str | None = None) -> tuple[str, str]:
    """Check Halal compliance using either local module or API."""
    status = "pending"
    fatwa_ref = ""
    if api_endpoint:
        try:
            resp = requests.post(f"{api_endpoint}/compliance", json={"source": source_code}, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                status = data.get("status", "pending")
                fatwa_ref = data.get("fatwa_reference", "")
        except Exception as e:
            print(f"Halal API error: {e}", file=sys.stderr)
    else:
        try:
            from halalchain import ComplianceChecker

            checker = ComplianceChecker()
            result = checker.check_contract(source_code, rules=["no-riba", "no-gharar"])
            status = result.get("status", "pending")
            fatwa_ref = result.get("fatwa_reference", "")
        except Exception:
            lowered = source_code.lower()
            if any(k in lowered for k in ["interest", "riba", "apr", "apy", "usury"]):
                status = "non-compliant"
            else:
                status = "pending"
    return status, fatwa_ref


async def read_source_async(file_path: Path) -> str:
    async with aiofiles.open(file_path, "r", encoding="utf-8") as f:
        return await f.read()


def process_contract(file_path: Path, config: dict, source_code: str | None = None) -> dict[str, Any] | None:
    """Process a single contract file and return a record ready for dataset."""
    lang = None
    for l, cfg in LANGUAGE_CONFIG.items():
        if file_path.suffix in cfg["extensions"]:
            lang = l
            break
    if not lang:
        return None

    if source_code is None:
        with open(file_path, "r", encoding="utf-8") as f:
            source_code = f.read()

    bytecode = None
    abi = None
    if not config.get("no_compile", False):
        if lang == "solidity":
            bytecode, abi = compile_solidity(file_path)
        elif lang == "vyper":
            bytecode, abi = compile_vyper(file_path)

    security_audit: Any = ""
    gas_estimates: list[float] = []
    if lang == "solidity":
        sec = analyze_solidity_security(file_path)
        security_audit = sec.get("vulnerabilities", [])
        if sec.get("gas_estimates"):
            gas_estimates = [float(v) for v in sec["gas_estimates"].values()]

    status, fatwa_ref = check_halal_compliance(source_code, config.get("halal_api"))
    contract_type = classify_contract_type(source_code)

    return {
        "source_code": source_code,
        "bytecode": bytecode or "",
        "abi": abi or "",
        "gas_estimates": gas_estimates,
        "security_audit": security_audit,
        "halal_compliance": status,
        "fatwa_reference": fatwa_ref,
        "contract_type": contract_type,
    }


async def write_shard_async(shard_file: Path, shard_records: list[dict[str, Any]]) -> None:
    async with aiofiles.open(shard_file, "w", encoding="utf-8") as f:
        for rec in shard_records:
            await f.write(json.dumps(rec) + "\n")


async def process_directory_async(input_dir: Path, output_dir: Path, config: dict) -> None:
    files = []
    for _, cfg in LANGUAGE_CONFIG.items():
        for ext in cfg["extensions"]:
            files.extend(input_dir.rglob(f"*{ext}"))

    total = len(files)
    print(f"Found {total} contract files to process.")
    output_dir.mkdir(parents=True, exist_ok=True)
    shard_size = config.get("shard_size", 10000)
    workers = config.get("workers", 4)

    records: list[dict[str, Any]] = []
    errors: list[str] = []
    loop = asyncio.get_running_loop()

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {}
        for fpath in files:
            try:
                source_code = await read_source_async(fpath)
            except Exception as e:
                errors.append(f"{fpath}: {e}")
                continue
            fut = loop.run_in_executor(executor, process_contract, fpath, config, source_code)
            futures[fut] = fpath

        with tqdm(total=len(futures), desc="Processing contracts") as pbar:
            for fut in asyncio.as_completed(futures):
                file_path = futures[fut]
                try:
                    record = await fut
                    if record:
                        records.append(record)
                    else:
                        errors.append(str(file_path))
                except Exception as e:
                    errors.append(f"{file_path}: {e}")
                pbar.update(1)

    print(f"Processed {len(records)} contracts successfully, {len(errors)} errors.")
    split_name = "train"
    total_shards = max(1, (len(records) + shard_size - 1) // shard_size)
    for i in range(0, len(records), shard_size):
        shard_records = records[i : i + shard_size]
        shard_num = i // shard_size
        shard_file = output_dir / f"{split_name}-{shard_num:05d}-of-{total_shards:05d}.jsonl"
        await write_shard_async(shard_file, shard_records)
        print(f"Written {shard_file} with {len(shard_records)} records.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Preprocess Web3Coders dataset (2026)")
    parser.add_argument("--input", required=True, help="Input directory with source contracts")
    parser.add_argument("--output", default="data", help="Output directory for JSONL shards")
    parser.add_argument("--workers", type=int, default=4, help="Number of parallel workers")
    parser.add_argument("--shard-size", type=int, default=10000, help="Records per shard")
    parser.add_argument("--halal-api", help="Halal compliance API endpoint (optional)")
    parser.add_argument("--no-compile", action="store_true", help="Skip compilation")
    args = parser.parse_args()

    input_dir = Path(args.input)
    if not input_dir.exists():
        print(f"Error: Input directory {input_dir} does not exist.", file=sys.stderr)
        sys.exit(1)

    config = {
        "workers": args.workers,
        "shard_size": args.shard_size,
        "halal_api": args.halal_api,
        "no_compile": args.no_compile,
    }
    asyncio.run(process_directory_async(input_dir, Path(args.output), config))


if __name__ == "__main__":
    main()
