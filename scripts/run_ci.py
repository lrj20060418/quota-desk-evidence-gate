"""本地课程 CI：跑测试、写绑定提交号的报告、执行改进门禁，并保存日志。"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from evidence_gate import git_head
from improved_review import run_improved


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    commit = git_head(ROOT)
    log_dir = ROOT / "logs" / "ci" / commit
    log_dir.mkdir(parents=True, exist_ok=True)

    test_cmd = [sys.executable, "-m", "pytest", "-q", "--tb=short"]
    proc = subprocess.run(
        test_cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    report = {
        "status": "passed" if proc.returncode == 0 else "failed",
        "commit": commit,
        "command": " ".join(test_cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    report_path = ROOT / "test-report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (log_dir / "pytest.txt").write_text((proc.stdout or "") + "\n" + (proc.stderr or ""), encoding="utf-8")

    record = run_improved(
        ROOT,
        sample_id="ci-main",
        baseline_commit=commit,
        reviewer="local",
        record_dir=log_dir,
    )
    summary = {
        "commit": commit,
        "pytest_returncode": proc.returncode,
        "decision": record["decision"],
        "log_dir": str(log_dir),
        "rule_version": record["rule_version"],
        "skill_version": record["skill_version"],
    }
    (log_dir / "ci-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if proc.returncode != 0 or record["decision"] != "pass":
        return 1
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
