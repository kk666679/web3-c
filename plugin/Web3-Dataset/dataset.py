import asyncio
import glob
import json
from pathlib import Path
from typing import Any

import aiofiles
from datasets import Dataset, DatasetDict, Features, Sequence, Value, load_dataset

FEATURES = Features(
    {
        "source_code": Value("string"),
        "bytecode": Value("string"),
        "abi": Value("string"),
        "gas_estimates": Sequence(Value("float32")),
        "security_audit": Value("string"),
        "halal_compliance": Value("string"),
        "fatwa_reference": Value("string"),
        "contract_type": Value("string"),
    }
)


class Web3CodersDataset:
    """Load local Web3Coders dataset shards as a Hugging Face DatasetDict.

    Supports JSONL shards (`<split>-*.jsonl` / `<split>.jsonl`) and Parquet
    shards (`<split>-*.parquet` / `<split>.parquet`).
    """

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.splits = ["train", "validation", "test"]

    @staticmethod
    def _cast(dataset: Dataset) -> Dataset:
        keep = [name for name in FEATURES.keys() if name in dataset.column_names]
        if not keep:
            raise ValueError("Dataset has no recognized Web3Coders columns")
        dataset = dataset.select_columns(keep)
        missing = [name for name in FEATURES.keys() if name not in dataset.column_names]
        for name in missing:
            dataset = dataset.add_column(name, [None] * len(dataset))
        return dataset.cast(FEATURES)

    async def _load_jsonl_shard_async(self, shard_path: Path) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        async with aiofiles.open(shard_path, "r", encoding="utf-8") as f:
            async for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
        return records

    def _load_jsonl_shard(self, shard_path: Path) -> list[dict[str, Any]]:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self._load_jsonl_shard_async(shard_path))
        # Running loop present; fall back to sync read for compatibility.
        records: list[dict[str, Any]] = []
        with open(shard_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
        return records

    def _load_split(self, split: str) -> Dataset:
        parquet_paths = sorted(glob.glob(str(self.data_dir / f"{split}-*.parquet")))
        single_parquet = self.data_dir / f"{split}.parquet"
        if not parquet_paths and single_parquet.exists():
            parquet_paths = [str(single_parquet)]
        if parquet_paths:
            from datasets import load_dataset as hf_load_dataset

            ds = hf_load_dataset(
                "parquet",
                data_files={split: parquet_paths},
                split=split,
            )
            return self._cast(ds)

        jsonl_paths = sorted(glob.glob(str(self.data_dir / f"{split}-*.jsonl")))
        single_jsonl = self.data_dir / f"{split}.jsonl"
        if not jsonl_paths and single_jsonl.exists():
            jsonl_paths = [str(single_jsonl)]
        if not jsonl_paths:
            raise FileNotFoundError(f"No data found for split '{split}' in {self.data_dir}")

        records: list[dict[str, Any]] = []
        for shard_path in jsonl_paths:
            records.extend(self._load_jsonl_shard(Path(shard_path)))
        return self._cast(Dataset.from_list(records))

    def load_dataset(self) -> DatasetDict:
        return DatasetDict({split: self._load_split(split) for split in self.splits})

    async def load_dataset_async(self) -> DatasetDict:
        splits: dict[str, Dataset] = {}
        for split in self.splits:
            parquet_paths = sorted(glob.glob(str(self.data_dir / f"{split}-*.parquet")))
            single_parquet = self.data_dir / f"{split}.parquet"
            if not parquet_paths and single_parquet.exists():
                parquet_paths = [str(single_parquet)]
            if parquet_paths:
                from datasets import load_dataset as hf_load_dataset

                ds = await asyncio.to_thread(
                    hf_load_dataset,
                    "parquet",
                    data_files={split: parquet_paths},
                    split=split,
                )
                splits[split] = self._cast(ds)
                continue

            jsonl_paths = sorted(glob.glob(str(self.data_dir / f"{split}-*.jsonl")))
            single_jsonl = self.data_dir / f"{split}.jsonl"
            if not jsonl_paths and single_jsonl.exists():
                jsonl_paths = [str(single_jsonl)]
            if not jsonl_paths:
                raise FileNotFoundError(f"No data found for split '{split}' in {self.data_dir}")

            records: list[dict[str, Any]] = []
            for shard_path in jsonl_paths:
                records.extend(await self._load_jsonl_shard_async(Path(shard_path)))
            splits[split] = self._cast(Dataset.from_list(records))
        return DatasetDict(splits)

    def push_to_hub(
        self,
        dataset_dict: DatasetDict,
        repo_id: str = "Web3Coders/smart-contracts-dataset",
        revision: str = "v2.0.0",
        private: bool = False,
        token: str | None = None,
    ) -> None:
        dataset_dict.push_to_hub(
            repo_id=repo_id,
            revision=revision,
            private=private,
            token=token,
            commit_message="Update Web3Coders dataset",
        )

    @staticmethod
    def from_hub(
        repo_id: str = "Web3Coders/smart-contracts-dataset",
        revision: str = "v2.0.0",
        split: str | None = None,
    ):
        return load_dataset(repo_id, revision=revision, split=split)


if __name__ == "__main__":
    dataset_loader = Web3CodersDataset(data_dir="data")
    dataset_dict = dataset_loader.load_dataset()
    print("Dataset loaded. Split sizes:")
    for split in dataset_dict:
        print(f"  {split}: {len(dataset_dict[split])} examples")
