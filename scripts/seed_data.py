#!/usr/bin/env python3
"""Generate/refresh Web3-Dataset artifacts and seed them into Web3Coders/data.

Outputs:
- data/dataset/{train,validation,test}.{parquet,jsonl}
- data/dataset/manifest.json, summary.json, checksums.sha256
- data/db/seeds/dataset_records.sql
- data/db/web3coders.sqlite3 (migrated + seeded)
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import aiofiles
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_DATASET = ROOT / "plugin" / "Web3-Dataset"
DATA_DIR = ROOT / "data"
DATASET_OUT = DATA_DIR / "dataset"
DB_DIR = DATA_DIR / "db"
MIGRATIONS_DIR = DB_DIR / "migrations"
SEEDS_DIR = DB_DIR / "seeds"
DEFAULT_DB = DB_DIR / "web3coders.sqlite3"
SPLITS = ["train", "validation", "test"]


async def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    async with aiofiles.open(path, "rb") as f:
        while True:
            chunk = await f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def load_split(split: str) -> list[dict[str, Any]]:
    src = PLUGIN_DATASET / f"{split}.parquet"
    if not src.exists():
        raise FileNotFoundError(f"Missing dataset split: {src}")
    # Common CI failure: repo uses Git LFS but checkout didn't pull LFS objects.
    try:
        with src.open("rb") as f:
            head = f.read(200)
        if head.startswith(b"version https://git-lfs.github.com/spec/") or b"oid sha256:" in head:
            raise RuntimeError(
                f"{src} appears to be a Git LFS pointer file (not the real parquet). "
                "In CI, ensure actions/checkout is run with lfs: true (or run `git lfs pull`)."
            )
    except RuntimeError:
        raise
    except Exception:
        pass
    table = pq.read_table(src)
    return table.to_pylist()


async def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    async with aiofiles.open(path, "w", encoding="utf-8") as f:
        for row in rows:
            await f.write(json.dumps(row, ensure_ascii=False) + "\n")


async def ensure_dirs() -> None:
    for p in [DATASET_OUT, DB_DIR, MIGRATIONS_DIR, SEEDS_DIR, DATA_DIR / "exports", DATA_DIR / "logs"]:
        p.mkdir(parents=True, exist_ok=True)
        gitkeep = p / ".gitkeep"
        if not gitkeep.exists():
            async with aiofiles.open(gitkeep, "w", encoding="utf-8") as f:
                await f.write("")


async def write_migration() -> Path:
    migration = MIGRATIONS_DIR / "001_init.sql"
    async with aiofiles.open(migration, "w", encoding="utf-8") as f:
        await f.write(
            """-- Web3Coders data DB migration 001
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS schema_migrations (
  version TEXT PRIMARY KEY,
  applied_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dataset_records (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  split TEXT NOT NULL,
  record_index INTEGER NOT NULL,
  source_code TEXT,
  bytecode TEXT,
  abi TEXT,
  gas_estimates_json TEXT,
  security_audit TEXT,
  halal_compliance TEXT,
  fatwa_reference TEXT,
  contract_type TEXT,
  record_hash TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE(split, record_index)
);
CREATE INDEX IF NOT EXISTS idx_dataset_records_split ON dataset_records(split);
CREATE INDEX IF NOT EXISTS idx_dataset_records_type ON dataset_records(contract_type);
CREATE INDEX IF NOT EXISTS idx_dataset_records_halal ON dataset_records(halal_compliance);
CREATE INDEX IF NOT EXISTS idx_dataset_records_audit ON dataset_records(security_audit);
"""
        )
    return migration


async def read_text(path: Path) -> str:
    async with aiofiles.open(path, "r", encoding="utf-8") as f:
        return await f.read()


def apply_migration(conn: sqlite3.Connection, migration_sql: str, migration_name: str) -> None:
    conn.executescript(migration_sql)
    conn.execute(
        "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (?, ?)",
        (migration_name, datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()


def seed_db(conn: sqlite3.Connection, split_rows: dict[str, list[dict[str, Any]]]) -> int:
    conn.execute("DELETE FROM dataset_records")
    now = datetime.now(timezone.utc).isoformat()
    total = 0
    for split, rows in split_rows.items():
        for i, row in enumerate(rows):
            payload = json.dumps(row, ensure_ascii=False, sort_keys=True)
            record_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            conn.execute(
                """
                INSERT INTO dataset_records (
                  split, record_index, source_code, bytecode, abi, gas_estimates_json,
                  security_audit, halal_compliance, fatwa_reference, contract_type,
                  record_hash, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    split,
                    i,
                    row.get("source_code"),
                    row.get("bytecode"),
                    row.get("abi"),
                    json.dumps(row.get("gas_estimates") or [], ensure_ascii=False),
                    row.get("security_audit"),
                    row.get("halal_compliance"),
                    row.get("fatwa_reference"),
                    row.get("contract_type"),
                    record_hash,
                    now,
                ),
            )
            total += 1
    conn.commit()
    return total


async def export_seed_sql(split_rows: dict[str, list[dict[str, Any]]]) -> Path:
    path = SEEDS_DIR / "dataset_records.sql"
    now = datetime.now(timezone.utc).isoformat().replace("'", "''")
    lines = ["BEGIN TRANSACTION;", "DELETE FROM dataset_records;"]

    def esc(v: Any) -> str:
        if v is None:
            return "NULL"
        s = str(v).replace("'", "''")
        return f"'{s}'"

    for split, rows in split_rows.items():
        for i, row in enumerate(rows):
            payload = json.dumps(row, ensure_ascii=False, sort_keys=True)
            record_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            gas = json.dumps(row.get("gas_estimates") or [], ensure_ascii=False)
            lines.append(
                "INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ("
                + ",".join([
                    esc(split), str(i), esc(row.get("source_code")), esc(row.get("bytecode")), esc(row.get("abi")),
                    esc(gas), esc(row.get("security_audit")), esc(row.get("halal_compliance")),
                    esc(row.get("fatwa_reference")), esc(row.get("contract_type")), esc(record_hash), esc(now)
                ]) + ");"
            )
    lines.append("COMMIT;")
    async with aiofiles.open(path, "w", encoding="utf-8") as f:
        await f.write("\n".join(lines) + "\n")
    return path


async def async_main(args: argparse.Namespace) -> int:
    await ensure_dirs()
    split_rows: dict[str, list[dict[str, Any]]] = {s: load_split(s) for s in SPLITS}

    for split in SPLITS:
        src = PLUGIN_DATASET / f"{split}.parquet"
        dst = DATASET_OUT / f"{split}.parquet"
        await asyncio.to_thread(shutil.copy2, src, dst)
        await write_jsonl(DATASET_OUT / f"{split}.jsonl", split_rows[split])

    manifest_src = PLUGIN_DATASET / "metadata" / "manifest.json"
    if manifest_src.exists():
        await asyncio.to_thread(shutil.copy2, manifest_src, DATASET_OUT / "manifest.json")

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_dataset_dir": str(PLUGIN_DATASET.relative_to(ROOT)).replace("\\", "/"),
        "output_dir": str(DATASET_OUT.relative_to(ROOT)).replace("\\", "/"),
        "splits": {s: len(split_rows[s]) for s in SPLITS},
        "total_records": sum(len(v) for v in split_rows.values()),
        "schema": list(split_rows["train"][0].keys()) if split_rows["train"] else [],
    }
    async with aiofiles.open(DATASET_OUT / "summary.json", "w", encoding="utf-8") as f:
        await f.write(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")

    checksums = []
    for p in sorted(DATASET_OUT.glob("*")):
        if p.is_file() and p.name != "checksums.sha256":
            checksums.append(f"{await sha256_file(p)}  {p.name}")
    async with aiofiles.open(DATASET_OUT / "checksums.sha256", "w", encoding="utf-8") as f:
        await f.write("\n".join(checksums) + "\n")

    migration = await write_migration()
    migration_sql = await read_text(migration)
    seed_sql = await export_seed_sql(split_rows)

    db_count = 0
    if not args.skip_db:
        db_path = Path(args.db)
        db_path.parent.mkdir(parents=True, exist_ok=True)

        def _db_work() -> int:
            conn = sqlite3.connect(db_path)
            try:
                apply_migration(conn, migration_sql, migration.name)
                return seed_db(conn, split_rows)
            finally:
                conn.close()

        db_count = await asyncio.to_thread(_db_work)

    print(json.dumps({
        "ok": True,
        "dataset_out": str(DATASET_OUT),
        "db": None if args.skip_db else str(Path(args.db)),
        "db_records_seeded": db_count,
        "migration": str(migration),
        "seed_sql": str(seed_sql),
        "splits": summary["splits"],
    }, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed Web3Coders data/ from plugin/Web3-Dataset")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite DB path")
    parser.add_argument("--skip-db", action="store_true", help="Only refresh data/dataset artifacts")
    args = parser.parse_args()
    return asyncio.run(async_main(args))


if __name__ == "__main__":
    raise SystemExit(main())
