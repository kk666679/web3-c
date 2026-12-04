#!/usr/bin/env python3
"""Train/fine-tune a model on the local Web3Coders dataset.

Designed for the repo's data layout:
  data/dataset/{train,validation,test}.{jsonl,parquet}

By default this prepares/trains using train split and evaluates on validation.
Use --include-test or --all-records to include additional records. Use
--dry-run to validate data loading/formatting without requiring GPU/ML deps.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _load_parquet(path: Path) -> list[dict[str, Any]]:
    try:
        import pyarrow.parquet as pq  # type: ignore
    except Exception as e:
        raise RuntimeError(f"pyarrow required to read {path}: {e}") from e
    return pq.read_table(path).to_pylist()


def load_split(dataset_dir: Path, split: str) -> list[dict[str, Any]]:
    jsonl = dataset_dir / f"{split}.jsonl"
    parquet = dataset_dir / f"{split}.parquet"
    if jsonl.exists():
        return _load_jsonl(jsonl)
    if parquet.exists():
        return _load_parquet(parquet)
    return []


def load_all_splits(dataset_dir: Path) -> dict[str, list[dict[str, Any]]]:
    return {s: load_split(dataset_dir, s) for s in ["train", "validation", "test"]}


def record_to_example(r: dict[str, Any]) -> dict[str, str]:
    """Convert a dataset record into an instruction/response SFT example."""
    contract_type = str(r.get("contract_type") or "Unknown")
    halal = str(r.get("halal_compliance") or "unknown")
    audit = str(r.get("security_audit") or "unknown")
    fatwa = str(r.get("fatwa_reference") or "")
    gas = r.get("gas_estimates")
    source = str(r.get("source_code") or "")
    abi = r.get("abi")
    bytecode = r.get("bytecode")
    # Keep instruction compact; include metadata that exists.
    user_parts = [
        f"Analyze this {contract_type} smart contract for Web3Coders.",
        "Return: contract type, security/audit concerns, halal compliance assessment, and gas/performance notes.",
    ]
    if fatwa:
        user_parts.append(f"Fatwa/reference context: {fatwa}")
    user_parts.append("Source code:\n" + source)
    assistant = {
        "contract_type": contract_type,
        "security_audit": audit,
        "halal_compliance": halal,
        "fatwa_reference": fatwa,
        "gas_estimates": gas,
        "abi_present": bool(abi),
        "bytecode_present": bool(bytecode),
        "summary": (
            f"Contract type: {contract_type}. Security audit: {audit}. "
            f"Halal compliance: {halal}."
            + (f" Reference: {fatwa}." if fatwa else "")
        ),
    }
    return {
        "instruction": "\n\n".join(user_parts),
        "response": json.dumps(assistant, ensure_ascii=False),
        "text": "<|user|>\n" + "\n\n".join(user_parts) + "\n<|assistant|>\n" + json.dumps(assistant, ensure_ascii=False),
    }


def build_examples(rows: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [record_to_example(r) for r in rows]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def ensure_training_deps() -> None:
    missing = []
    for mod in ["torch", "transformers", "datasets"]:
        try:
            __import__(mod)
        except Exception:
            missing.append(mod)
    if missing:
        raise SystemExit(
            "Missing training dependencies: "
            + ", ".join(missing)
            + "\nInstall: python -m pip install torch transformers datasets accelerate peft\n"
            + "For GPU/QLoRA also install bitsandbytes as supported by your platform."
        )


def train(args: argparse.Namespace, train_rows: list[dict[str, Any]], eval_rows: list[dict[str, Any]]) -> dict[str, Any]:
    ensure_training_deps()
    import torch  # type: ignore
    from datasets import Dataset  # type: ignore
    from transformers import (  # type: ignore
        AutoModelForCausalLM,
        AutoTokenizer,
        DataCollatorForLanguageModeling,
        Trainer,
        TrainingArguments,
    )

    random.seed(args.seed)
    torch.manual_seed(args.seed)

    train_ds = Dataset.from_list(build_examples(train_rows))
    eval_ds = Dataset.from_list(build_examples(eval_rows)) if eval_rows else None

    model_name = args.base_model
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=args.trust_remote_code)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model_kwargs: dict[str, Any] = {"trust_remote_code": args.trust_remote_code}
    if args.load_in_4bit or args.load_in_8bit:
        try:
            from transformers import BitsAndBytesConfig  # type: ignore

            model_kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=args.load_in_4bit,
                load_in_8bit=args.load_in_8bit,
            )
            model_kwargs["device_map"] = args.device_map
        except Exception as e:
            raise SystemExit(f"Quantization requested but unavailable: {e}")
    else:
        if args.device_map:
            model_kwargs["device_map"] = args.device_map
        if args.torch_dtype == "auto":
            model_kwargs["torch_dtype"] = "auto"
        elif args.torch_dtype == "float16":
            model_kwargs["torch_dtype"] = torch.float16
        elif args.torch_dtype == "bfloat16":
            model_kwargs["torch_dtype"] = torch.bfloat16

    model = AutoModelForCausalLM.from_pretrained(model_name, **model_kwargs)

    if args.lora:
        try:
            from peft import LoraConfig, get_peft_model  # type: ignore
        except Exception as e:
            raise SystemExit(f"--lora requested but peft is unavailable: {e}")
        lora_cfg = LoraConfig(
            r=args.lora_r,
            lora_alpha=args.lora_alpha,
            lora_dropout=args.lora_dropout,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules=args.lora_target_modules,
        )
        model = get_peft_model(model, lora_cfg)

    max_len = args.max_length

    def tokenize(batch: dict[str, list[str]]) -> dict[str, Any]:
        out = tokenizer(batch["text"], truncation=True, max_length=max_len, padding="max_length")
        out["labels"] = out["input_ids"].copy()
        return out

    cols = train_ds.column_names
    train_tok = train_ds.map(tokenize, batched=True, remove_columns=cols)
    eval_tok = eval_ds.map(tokenize, batched=True, remove_columns=eval_ds.column_names) if eval_ds else None

    use_fp16 = bool(args.fp16 and torch.cuda.is_available())
    use_bf16 = bool(args.bf16 and torch.cuda.is_available() and torch.cuda.is_bf16_supported())
    training_args = TrainingArguments(
        output_dir=str(args.output_dir),
        overwrite_output_dir=args.overwrite_output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.eval_batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        learning_rate=args.learning_rate,
        weight_decay=args.weight_decay,
        warmup_steps=args.warmup_steps,
        logging_steps=args.logging_steps,
        eval_strategy="steps" if eval_tok is not None else "no",
        eval_steps=args.eval_steps if eval_tok is not None else None,
        save_steps=args.save_steps,
        save_total_limit=args.save_total_limit,
        fp16=use_fp16,
        bf16=use_bf16,
        report_to=[],
        remove_unused_columns=False,
    )

    collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False)
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_tok,
        eval_dataset=eval_tok,
        data_collator=collator,
    )
    train_result = trainer.train(resume_from_checkpoint=args.resume_from_checkpoint)
    trainer.save_model(str(args.output_dir))
    tokenizer.save_pretrained(str(args.output_dir))
    metrics = dict(train_result.metrics)
    if eval_tok is not None:
        metrics.update({f"eval_{k}": v for k, v in trainer.evaluate().items()})
    metrics_path = Path(args.output_dir) / "training_metrics.json"
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return {"ok": True, "output_dir": str(args.output_dir), "metrics": metrics, "train_records": len(train_rows), "eval_records": len(eval_rows)}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Train Web3Coders dataset")
    p.add_argument("--dataset-dir", default=str(ROOT / "data" / "dataset"), help="Directory containing train/validation/test jsonl or parquet")
    p.add_argument("--output-dir", default=str(ROOT / "outputs" / "training"), help="Output directory for model/checkpoints")
    p.add_argument("--base-model", default=os.getenv("WEB3CODERS_TRAIN_BASE_MODEL", "Qwen/Qwen2.5-Coder-0.5B-Instruct"), help="HF model id or local path")
    p.add_argument("--dry-run", action="store_true", help="Validate/load/format dataset only; do not train")
    p.add_argument("--all-records", action="store_true", help="Use train+validation+test for training (explicitly requested full-dataset training)")
    p.add_argument("--include-test", action="store_true", help="Include test split in training records")
    p.add_argument("--eval-split", choices=["validation", "test", "none"], default="validation")
    p.add_argument("--max-length", type=int, default=1024)
    p.add_argument("--epochs", type=float, default=1.0)
    p.add_argument("--batch-size", type=int, default=1)
    p.add_argument("--eval-batch-size", type=int, default=1)
    p.add_argument("--gradient-accumulation-steps", type=int, default=4)
    p.add_argument("--learning-rate", type=float, default=2e-5)
    p.add_argument("--weight-decay", type=float, default=0.01)
    p.add_argument("--warmup-steps", type=int, default=0)
    p.add_argument("--logging-steps", type=int, default=1)
    p.add_argument("--eval-steps", type=int, default=10)
    p.add_argument("--save-steps", type=int, default=50)
    p.add_argument("--save-total-limit", type=int, default=2)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--fp16", action="store_true")
    p.add_argument("--bf16", action="store_true")
    p.add_argument("--torch-dtype", choices=["auto", "float16", "bfloat16", "float32"], default="auto")
    p.add_argument("--device-map", default=None)
    p.add_argument("--trust-remote-code", action="store_true")
    p.add_argument("--load-in-4bit", action="store_true")
    p.add_argument("--load-in-8bit", action="store_true")
    p.add_argument("--lora", action="store_true")
    p.add_argument("--lora-r", type=int, default=16)
    p.add_argument("--lora-alpha", type=int, default=32)
    p.add_argument("--lora-dropout", type=float, default=0.05)
    p.add_argument("--lora-target-modules", nargs="+", default=["q_proj", "k_proj", "v_proj", "o_proj"])
    p.add_argument("--resume-from-checkpoint", default=None)
    p.add_argument("--overwrite-output-dir", action="store_true")
    p.add_argument("--write-prepared", default=None, help="Write prepared SFT JSONL dataset to this path")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    dataset_dir = Path(args.dataset_dir)
    if not dataset_dir.is_absolute():
        dataset_dir = (ROOT / dataset_dir).resolve()
    splits = load_all_splits(dataset_dir)
    counts = {k: len(v) for k, v in splits.items()}
    total = sum(counts.values())
    if total == 0:
        print(json.dumps({"ok": False, "error": f"No dataset records found in {dataset_dir}"}, indent=2))
        return 2

    if args.all_records:
        train_rows = splits["train"] + splits["validation"] + splits["test"]
        eval_rows = []
    else:
        train_rows = list(splits["train"])
        if args.include_test:
            train_rows += splits["test"]
        if args.eval_split == "none":
            eval_rows = []
        else:
            eval_rows = list(splits[args.eval_split])

    prepared = build_examples(train_rows)
    if args.write_prepared:
        out = Path(args.write_prepared)
        if not out.is_absolute():
            out = (ROOT / out).resolve()
        write_jsonl(out, prepared)
    if args.dry_run:
        sample = prepared[0] if prepared else None
        print(json.dumps({
            "ok": True,
            "mode": "dry-run",
            "dataset_dir": str(dataset_dir),
            "split_counts": counts,
            "total_records": total,
            "train_records": len(train_rows),
            "eval_records": len(eval_rows),
            "prepared_records": len(prepared),
            "sample_keys": list(sample.keys()) if sample else [],
            "sample_instruction_chars": len(sample["instruction"]) if sample else 0,
            "sample_response_chars": len(sample["response"]) if sample else 0,
        }, indent=2))
        return 0

    result = train(args, train_rows, eval_rows)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
