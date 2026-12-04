# data/ — Web3Coders runtime, dataset, and database storage

This directory is the canonical local data root (`WEB3CODERS_DATA_DIR`, default `./data`).

| Path | Purpose | Committed |
|---|---|---|
| `dataset/` | Generated dataset artifacts seeded from `plugin/Web3-Dataset` (parquet/jsonl/manifest/summary/checksums) | `.gitkeep` only; generated files ignored |
| `db/` | Local SQLite DB, SQL migrations, SQL seeds | `.gitkeep`/migrations/seeds as needed; `*.sqlite3` ignored |
| `db/migrations/` | SQL migrations applied by `scripts/seed_data.py` | migration SQL may be committed if desired |
| `db/seeds/` | Generated SQL seed exports | generated/ignored by default |
| `raw/` | Original uploaded/source files | ignored |
| `processed/` | Normalized/processed artifacts | ignored |
| `uploads/` | Upload staging | ignored |
| `embeddings/` | Local embedding/vector artifacts | ignored |
| `cache/` | Runtime cache | ignored |
| `blobs/` | Local blob storage | ignored |
| `exports/` | Exported reports/artifacts | ignored |
| `logs/` | Runtime logs | ignored |

## Generate / seed / migrate

```bash
python scripts/seed_data.py
```

This refreshes `data/dataset/*`, writes `data/db/migrations/001_init.sql`, exports `data/db/seeds/dataset_records.sql`, and migrates+seeds `data/db/web3coders.sqlite3`.

## Production notes

- Mount `data/` as a persistent volume.
- For production, use managed Postgres/object storage where appropriate; SQLite artifacts are for local/dev and deterministic bootstrapping.
- Do not commit secrets, generated DB files, or uploaded blobs.