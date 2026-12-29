"""运行测试并写出报告。基线报告可以不写提交号，用来复现旧流程。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def git_head() -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return out.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "test-report.json")
    parser.add_argument("--omit-commit", action="store_true", help="基线流程：报告不写提交号")
    parser.add_argument("--pytest-args", nargs=argparse.REMAINDER, default=[])
    args = parser.parse_args()

    cmd = [sys.executable, "-m", "pytest", "-q", "--tb=no"]
    if args.pytest_args:
        cmd.extend(args.pytest_args)
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    status = "passed" if proc.returncode == 0 else "failed"
    report = {
        "status": status,
        "command": " ".join(cmd),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "returncode": proc.returncode,
    }
    if not args.omit_commit:
        report["commit"] = git_head()
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr)
    print(f"wrote {args.output} status={status}")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
