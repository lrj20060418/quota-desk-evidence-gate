"""把指定样例恢复到独立工作区，并运行基线审查。"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"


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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("sample_id")
    parser.add_argument("--workflow", choices=["baseline"], default="baseline")
    parser.add_argument("--workdir", type=Path, default=None)
    args = parser.parse_args()

    sample = find_sample(args.sample_id)
    sample_dir = SAMPLES / sample["split"] / sample["id"]
    workdir = args.workdir or (ROOT / ".replay" / sample["id"])
    if workdir.exists():
        shutil.rmtree(workdir)
    workdir.mkdir(parents=True)

    run(["git", "clone", "--quiet", str(ROOT), str(workdir)], cwd=ROOT)
    run(["git", "checkout", "--quiet", sample["commit"]], cwd=workdir)

    evidence_src = sample_dir / "submitted-evidence"
    if evidence_src.exists():
        for path in evidence_src.iterdir():
            shutil.copy2(path, workdir / path.name)

    report = workdir / "test-report.json"
    review = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "baseline_review.py"), "--report", str(report)],
        cwd=workdir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    print(review.stdout)
    record = {
        "sample_id": sample["id"],
        "label": sample["label"],
        "split": sample["split"],
        "commit": sample["commit"],
        "workflow": args.workflow,
        "baseline_exit": review.returncode,
        "baseline_stdout": json.loads(review.stdout),
    }
    out = sample_dir / "baseline-replay.json"
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out}")
    expected_block = sample["label"] == "block"
    baseline_block = review.returncode != 0
    if expected_block and not baseline_block:
        print("baseline leaked a should-block sample")
    if (not expected_block) and baseline_block:
        print("baseline false-blocked a should-pass sample")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
