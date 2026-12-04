"""
Web3Coders Dataset Validation Script – 2026 Edition (v2.0)

Validates all source contracts (Solidity, Vyper, Rust, Move) against:
- Compilation/parsing (correctness)
- Duplicate detection (MD5-based)
- Metadata completeness (halal_compliance, fatwa_reference, etc.)
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import aiofiles

LANGUAGE_CONFIG = {
    "solidity": {
        "extensions": [".sol"],
        "check_cmd": ["solc", "--validate"],
        "success_patterns": ["Compiler run successful"],
        "error_keywords": ["Error", "Exception"],
    },
    "vyper": {
        "extensions": [".vy"],
        "check_cmd": ["vyper", "-f", "bytecode"],
        "success_patterns": ["0x"],
        "error_keywords": ["Error", "Exception", "SyntaxError"],
    },
    "rust": {
        "extensions": [".rs"],
        "check_cmd": ["rustc", "--emit=mir", "-Z", "no-codegen"],
        "success_patterns": [],
        "error_keywords": ["error", "abort"],
    },
    "move": {
        "extensions": [".move"],
        "check_cmd": ["move", "build"],
        "success_patterns": ["SUCCESS"],
        "error_keywords": ["error", "abort", "failed"],
    },
}


def find_contracts(root_dir: Path) -> dict[str, list[Path]]:
    contracts = {}
    for lang, config in LANGUAGE_CONFIG.items():
        files = []
        for ext in config["extensions"]:
            files.extend(root_dir.rglob(f"*{ext}"))
        contracts[lang] = files
    return contracts


async def compute_md5_async(file_path: Path) -> str:
    hasher = hashlib.md5()
    async with aiofiles.open(file_path, "rb") as f:
        while True:
            chunk = await f.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


async def check_duplicates_async(contracts_by_lang: dict[str, list[Path]]) -> list[dict]:
    seen: dict[str, list[Path]] = {}
    duplicates = []
    for lang, files in contracts_by_lang.items():
        for f in files:
            md5 = await compute_md5_async(f)
            if md5 in seen:
                duplicates.append({"original": seen[md5][0], "duplicate": f, "lang": lang, "md5": md5})
                seen[md5].append(f)
            else:
                seen[md5] = [f]
    return duplicates


def check_duplicates(contracts_by_lang: dict[str, list[Path]]) -> list[dict]:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(check_duplicates_async(contracts_by_lang))
    # fallback
    seen: dict[str, list[Path]] = {}
    duplicates = []
    for lang, files in contracts_by_lang.items():
        for f in files:
            hasher = hashlib.md5()
            with open(f, "rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    hasher.update(chunk)
            md5 = hasher.hexdigest()
            if md5 in seen:
                duplicates.append({"original": seen[md5][0], "duplicate": f, "lang": lang, "md5": md5})
                seen[md5].append(f)
            else:
                seen[md5] = [f]
    return duplicates


def validate_file(file_path: Path, lang: str) -> dict:
    config = LANGUAGE_CONFIG.get(lang)
    if not config:
        return {"path": str(file_path), "lang": lang, "valid": False, "error": "Unknown language"}
    cmd = config["check_cmd"] + [str(file_path)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        stdout = result.stdout + result.stderr
        has_error = any(kw in stdout for kw in config["error_keywords"])
        success = not has_error
        if config["success_patterns"]:
            success = success and any(p in stdout for p in config["success_patterns"])
        return {
            "path": str(file_path),
            "lang": lang,
            "valid": success,
            "stdout": stdout[:500] + ("..." if len(stdout) > 500 else ""),
            "returncode": result.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"path": str(file_path), "lang": lang, "valid": False, "error": "Timeout"}
    except Exception as e:
        return {"path": str(file_path), "lang": lang, "valid": False, "error": str(e)}


def validate_all_contracts(contracts_by_lang: dict[str, list[Path]], workers: int = 4) -> list[dict]:
    results = []
    tasks = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for lang, files in contracts_by_lang.items():
            for f in files:
                tasks.append(executor.submit(validate_file, f, lang))
        for future in as_completed(tasks):
            results.append(future.result())
    return results


async def _read_data_file_async(path: Path):
    if path.suffix == ".jsonl":
        async with aiofiles.open(path, "r", encoding="utf-8") as f:
            line_num = 0
            async for line in f:
                line_num += 1
                line = line.strip()
                if not line:
                    continue
                yield line_num, json.loads(line)
        return
    if path.suffix == ".parquet":
        try:
            import pyarrow.parquet as pq
        except Exception as e:
            raise RuntimeError(f"pyarrow required to read parquet: {e}") from e
        table = await asyncio.to_thread(pq.read_table, path)
        for i, row in enumerate(table.to_pylist(), 1):
            yield i, row
        return
    raise ValueError(f"Unsupported data file: {path}")


def _read_data_file(path: Path):
    if path.suffix == ".jsonl":
        with open(path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                yield line_num, json.loads(line)
        return
    if path.suffix == ".parquet":
        try:
            import pyarrow.parquet as pq
        except Exception as e:
            raise RuntimeError(f"pyarrow required to read parquet: {e}") from e
        table = pq.read_table(path)
        for i, row in enumerate(table.to_pylist(), 1):
            yield i, row
        return
    raise ValueError(f"Unsupported data file: {path}")


async def check_metadata_completeness_async(data_dir: Path) -> dict:
    required_fields = {
        "source_code", "bytecode", "abi", "gas_estimates",
        "security_audit", "halal_compliance", "contract_type",
    }
    issues = {}
    for split in ["train", "validation", "test"]:
        shard_files = sorted(list(data_dir.glob(f"{split}-*.jsonl")) + list(data_dir.glob(f"{split}-*.parquet")))
        if not shard_files:
            for ext in (".jsonl", ".parquet"):
                single = data_dir / f"{split}{ext}"
                if single.exists():
                    shard_files = [single]
                    break
        missing_fields = []
        for shard in shard_files:
            try:
                async for row_num, record in _read_data_file_async(shard):
                    missing = [field for field in required_fields if field not in record]
                    if missing:
                        missing_fields.append({
                            "shard": str(shard),
                            "line": row_num,
                            "missing": missing,
                            "contract_type": record.get("contract_type", "unknown"),
                        })
            except Exception as e:
                missing_fields.append({"shard": str(shard), "line": 0, "error": str(e)})
        issues[split] = missing_fields
    return issues


def check_metadata_completeness(data_dir: Path) -> dict:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(check_metadata_completeness_async(data_dir))
    required_fields = {
        "source_code", "bytecode", "abi", "gas_estimates",
        "security_audit", "halal_compliance", "contract_type",
    }
    issues = {}
    for split in ["train", "validation", "test"]:
        shard_files = sorted(list(data_dir.glob(f"{split}-*.jsonl")) + list(data_dir.glob(f"{split}-*.parquet")))
        if not shard_files:
            for ext in (".jsonl", ".parquet"):
                single = data_dir / f"{split}{ext}"
                if single.exists():
                    shard_files = [single]
                    break
        missing_fields = []
        for shard in shard_files:
            try:
                for row_num, record in _read_data_file(shard):
                    missing = [field for field in required_fields if field not in record]
                    if missing:
                        missing_fields.append({
                            "shard": str(shard), "line": row_num, "missing": missing,
                            "contract_type": record.get("contract_type", "unknown"),
                        })
            except Exception as e:
                missing_fields.append({"shard": str(shard), "line": 0, "error": str(e)})
        issues[split] = missing_fields
    return issues


async def async_main(args: argparse.Namespace) -> int:
    source_root = Path(args.source_root)
    data_root = Path(args.data_root)
    if not source_root.exists():
        print(f"Error: source root '{source_root}' does not exist.", file=sys.stderr)
        return 1

    contracts_by_lang = find_contracts(source_root)
    print(f"Found contracts: {sum(len(files) for files in contracts_by_lang.values())} total")
    for lang, files in contracts_by_lang.items():
        print(f"  {lang}: {len(files)} files")

    if args.check_duplicates:
        duplicates = await check_duplicates_async(contracts_by_lang)
        if duplicates:
            print("\n[WARN] Duplicate files found:")
            for dup in duplicates:
                print(f"  {dup['duplicate']} (MD5: {dup['md5']}) is a duplicate of {dup['original']}")
        else:
            print("[OK] No duplicate files found.")

    if not args.no_compile:
        print("\n[INFO] Validating contracts...")
        results = validate_all_contracts(contracts_by_lang, workers=args.workers)
        errors = [r for r in results if not r["valid"]]
        if errors:
            print(f"[FAIL] {len(errors)} contracts failed validation:")
            for err in errors:
                print(f"  {err['path']} ({err['lang']}) - {err.get('error', 'compilation error')}")
                if "stdout" in err:
                    print(f"     Output: {err['stdout']}")
        else:
            print("[OK] All contracts compiled successfully!")
    else:
        print("[SKIP] Skipping compilation validation (--no-compile set)")

    if args.check_metadata:
        if data_root.exists():
            print("\n[INFO] Checking metadata completeness...")
            issues = await check_metadata_completeness_async(data_root)
            total_issues = sum(len(v) for v in issues.values())
            if total_issues > 0:
                print(f"[FAIL] {total_issues} metadata issues found:")
                for split, split_issues in issues.items():
                    if split_issues:
                        print(f"  {split}: {len(split_issues)} issues")
                        for issue in split_issues[:5]:
                            print(f"    {issue}")
                        if len(split_issues) > 5:
                            print(f"    ... and {len(split_issues)-5} more")
            else:
                print("[OK] All metadata fields are present!")
        else:
            print("[WARN] Data directory not found; skipping metadata check")

    print("\n[OK] Validation complete.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Web3Coders Dataset Validator (2026)")
    parser.add_argument("--source-root", default="source_contracts", help="Root directory of contract source files")
    parser.add_argument("--data-root", default="data", help="Root directory of JSONL/Parquet data files")
    parser.add_argument("--workers", type=int, default=4, help="Number of parallel workers for validation")
    parser.add_argument("--no-compile", action="store_true", help="Skip compilation validation")
    parser.add_argument("--check-duplicates", action="store_true", help="Check for duplicate files via MD5")
    parser.add_argument("--check-metadata", action="store_true", help="Check metadata completeness in data files")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(async_main(args)))


if __name__ == "__main__":
    main()
