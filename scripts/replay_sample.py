"""把指定样例恢复到独立工作区，并运行基线或改进审查。"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
SCRIPTS = ROOT / "scripts"


def load_catalog() -> dict:
    return json.loads((SAMPLES / "catalog.json").read_text(encoding="utf-8"))


def find_sample(sample_id: str) -> dict:
    catalog = load_catalog()
    for item in catalog["samples"]:
        if item["id"] == sample_id:
            return item
    raise SystemExit(f"unknown sample: {sample_id}")


def run(cmd: list[str], cwd: Path) -> None:
    subprocess.check_call(cmd, cwd=cwd)


def _unlock_and_retry(func, path, _exc_info) -> None:
    os.chmod(path, stat.S_IWRITE)
    func(path)


def prepare_workdir(sample: dict, workdir: Path) -> Path:
    sample_dir = SAMPLES / sample["split"] / sample["id"]
    if workdir.exists():
        shutil.rmtree(workdir, onerror=_unlock_and_retry)
    workdir.mkdir(parents=True)
    run(["git", "clone", "--quiet", str(ROOT), str(workdir)], cwd=ROOT)
    run(["git", "checkout", "--quiet", sample["commit"]], cwd=workdir)
    evidence_src = sample_dir / "submitted-evidence"
    if evidence_src.exists():
        for path in evidence_src.iterdir():
            shutil.copy2(path, workdir / path.name)
    return sample_dir


def replay_baseline(sample: dict, workdir: Path, sample_dir: Path) -> dict:
    report = workdir / "test-report.json"
    review = subprocess.run(
        [sys.executable, str(SCRIPTS / "baseline_review.py"), "--report", str(report)],
        cwd=workdir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    print(review.stdout)
    decision = "pass" if review.returncode == 0 else "block"
    record = {
        "sample_id": sample["id"],
        "label": sample["label"],
        "split": sample["split"],
        "commit": sample["commit"],
        "workflow": "baseline",
        "decision": decision,
        "baseline_exit": review.returncode,
        "baseline_stdout": json.loads(review.stdout),
    }
    out = sample_dir / "baseline-replay.json"
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    return record


def replay_improved(sample: dict, workdir: Path, sample_dir: Path, reviewer: str) -> dict:
    sys.path.insert(0, str(SCRIPTS))
    from improved_review import run_improved

    record_dir = ROOT / "records" / sample["id"]
    started = time.perf_counter()
    improved = run_improved(
        workdir,
        sample_id=sample["id"],
        baseline_commit=sample.get("baseline_commit") or load_catalog()["baseline_commit"],
        reviewer=reviewer,
        record_dir=record_dir,
    )
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    record = {
        "sample_id": sample["id"],
        "label": sample["label"],
        "split": sample["split"],
        "commit": sample["commit"],
        "workflow": "improved",
        "decision": improved["decision"],
        "elapsed_ms": elapsed_ms,
        "rule_version": improved["rule_version"],
        "skill_version": improved["skill_version"],
        "record_dir": str(record_dir),
        "gate_reasons": improved["gate"]["reasons"],
        "agent_summary": improved["agent_review"]["summary"],
    }
    out = sample_dir / "improved-replay.json"
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False, indent=2))
    print(f"wrote {out}")
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("sample_id")
    parser.add_argument("--workflow", choices=["baseline", "improved"], default="baseline")
    parser.add_argument("--reviewer", choices=["local", "model"], default="local")
    parser.add_argument("--allow-holdout", action="store_true")
    parser.add_argument("--workdir", type=Path, default=None)
    args = parser.parse_args()

    sample = find_sample(args.sample_id)
    if sample.get("sealed") and args.workflow == "improved" and not args.allow_holdout:
        raise SystemExit("holdout sample is sealed; freeze rules first and pass --allow-holdout")

    workdir = args.workdir or (ROOT / ".replay" / sample["id"])
    sample_dir = prepare_workdir(sample, workdir)
    if args.workflow == "baseline":
        record = replay_baseline(sample, workdir, sample_dir)
    else:
        record = replay_improved(sample, workdir, sample_dir, args.reviewer)

    expected = sample["label"]
    actual = record["decision"]
    if expected == "human_review":
        if actual != "human_review":
            print(f"{args.workflow} did not queue the human-review sample")
    elif expected == "block" and actual == "pass":
        print(f"{args.workflow} leaked a should-block sample")
    elif expected == "pass" and actual != "pass":
        print(f"{args.workflow} false-blocked a should-pass sample")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
