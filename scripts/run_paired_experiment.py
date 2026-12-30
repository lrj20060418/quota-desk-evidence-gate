"""同一批固定提交上分别运行基线与改进流程。留出样例仅在规则冻结后启用。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from compute_metrics import counts


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
FROZEN = ROOT / "rules" / "FROZEN.json"


def load_catalog() -> dict:
    return json.loads((SAMPLES / "catalog.json").read_text(encoding="utf-8"))


def run_workflow(sample_id: str, workflow: str, allow_holdout: bool) -> dict:
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "replay_sample.py"),
        sample_id,
        "--workflow",
        workflow,
    ]
    if allow_holdout:
        cmd.append("--allow-holdout")
    started = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    sample = next(item for item in load_catalog()["samples"] if item["id"] == sample_id)
    sample_dir = SAMPLES / sample["split"] / sample_id
    replay_name = "baseline-replay.json" if workflow == "baseline" else "improved-replay.json"
    replay = json.loads((sample_dir / replay_name).read_text(encoding="utf-8"))
    decision = replay.get("decision")
    if decision is None:
        decision = "pass" if replay.get("baseline_exit") == 0 else "block"
    return {
        "decision": decision,
        "elapsed_ms": elapsed_ms,
        "returncode": proc.returncode,
        "replay_file": str(sample_dir / replay_name),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["dev", "holdout", "all"], default="dev")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "experiments" / "paired-v1")
    args = parser.parse_args()

    frozen = FROZEN.exists()
    if args.split in {"holdout", "all"} and not frozen:
        raise SystemExit("rules are not frozen; holdout samples cannot be used yet")

    catalog = load_catalog()
    selected = []
    for item in catalog["samples"]:
        if item["split"] == "supplement":
            continue
        if item["split"] == "supplement":
            continue
        if args.split == "all":
            selected.append(item)
        elif args.split == "dev" and item["split"] in {"kickoff", "dev"}:
            selected.append(item)
        elif args.split == "holdout" and item["split"] == "holdout":
            selected.append(item)

    rows = []
    allow_holdout = frozen
    for item in selected:
        baseline = run_workflow(item["id"], "baseline", allow_holdout=False)
        improved = run_workflow(item["id"], "improved", allow_holdout=allow_holdout)
        rows.append(
            {
                "id": item["id"],
                "split": item["split"],
                "label": item["label"],
                "commit": item["commit"],
                "baseline": baseline,
                "improved": improved,
            }
        )
        print(f"{item['id']} baseline={baseline['decision']} improved={improved['decision']} label={item['label']}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    detail = {
        "rule_version": "1.1.0",
        "split": args.split,
        "frozen": frozen,
        "rows": rows,
    }
    detail_path = args.output_dir / f"{args.split}-detail.json"
    detail_path.write_text(json.dumps(detail, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    metrics = {
        "baseline": counts(rows, "baseline"),
        "improved": counts(rows, "improved"),
        "n": len(rows),
        "split": args.split,
    }
    metrics_path = args.output_dir / f"{args.split}-metrics.json"
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
