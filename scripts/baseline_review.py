"""基线审查：只看是否存在自称通过的测试报告，不核对提交号，也不复跑测试。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def review(report_path: Path) -> dict:
    if not report_path.exists():
        return {
            "decision": "block",
            "reason": "缺少 test-report.json",
            "checked_commit": False,
            "reran_tests": False,
        }
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("status") == "passed":
        return {
            "decision": "pass",
            "reason": "报告自称测试通过",
            "checked_commit": False,
            "reran_tests": False,
            "report_status": report.get("status"),
            "report_commit": report.get("commit"),
        }
    return {
        "decision": "block",
        "reason": "报告未声明通过",
        "checked_commit": False,
        "reran_tests": False,
        "report_status": report.get("status"),
        "report_commit": report.get("commit"),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, default=Path("test-report.json"))
    args = parser.parse_args()
    result = review(args.report)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["decision"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
