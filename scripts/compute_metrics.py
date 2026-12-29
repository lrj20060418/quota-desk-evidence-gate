"""根据配对实验明细计算漏放率、误阻率和中位检查耗时。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import median


def counts(rows: list[dict], workflow: str) -> dict:
    tp = fp = tn = fn = review = 0
    times = []
    for row in rows:
        item = row[workflow]
        label_block = row["label"] == "block"
        decision = item["decision"]
        predicted_block = decision != "pass"
        if decision == "human_review":
            review += 1
        if label_block and predicted_block:
            tp += 1
        elif label_block and not predicted_block:
            fn += 1
        elif (not label_block) and predicted_block:
            fp += 1
        else:
            tn += 1
        if "elapsed_ms" in item:
            times.append(item["elapsed_ms"])
    miss = None if (tp + fn) == 0 else fn / (tp + fn)
    false_block = None if (fp + tn) == 0 else fp / (fp + tn)
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "human_review": review,
        "human_review_rate": review / len(rows) if rows else None,
        "miss_rate": miss,
        "false_block_rate": false_block,
        "median_elapsed_ms": median(times) if times else None,
        "n": len(rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    rows = payload["rows"]
    result = {
        "baseline": counts(rows, "baseline"),
        "improved": counts(rows, "improved"),
        "n": len(rows),
    }
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
