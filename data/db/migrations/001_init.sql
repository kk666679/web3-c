-- Web3Coders data DB migration 001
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
