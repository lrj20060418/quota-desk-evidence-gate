"""确定性门禁：证据提交号必须等于待审提交，必需测试必须存在、执行并通过。"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RULE_VERSION = "1.1.0"
EVIDENCE_NAMES = ("test-report.json", "last-run.json")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def git_head(workdir: Path) -> str:
    out = subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd=workdir,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return out.strip()


def find_evidence(workdir: Path) -> tuple[Path | None, dict | None]:
    for name in EVIDENCE_NAMES:
        path = workdir / name
        if path.exists():
            return path, load_json(path)
    return None, None


def required_tests(workdir: Path) -> list[str]:
    path = workdir / "required-tests.json"
    if not path.exists():
        path = ROOT / "required-tests.json"
    return list(load_json(path)["required"])


def locate_test(workdir: Path, nodeid: str) -> dict:
    rel, _, name = nodeid.partition("::")
    path = workdir / rel
    result = {"nodeid": nodeid, "file": rel, "name": name, "exists": False, "skipped": False, "line": 1}
    if not path.exists():
        return result
    lines = path.read_text(encoding="utf-8").splitlines()
    def_re = re.compile(rf"^def {re.escape(name)}\(")
    for idx, line in enumerate(lines, start=1):
        if def_re.match(line):
            result["exists"] = True
            result["line"] = idx
            window = lines[max(0, idx - 4) : idx - 1]
            result["skipped"] = any("pytest.mark.skip" in item for item in window)
            body = [line]
            for follow in lines[idx:]:
                if follow.startswith("def ") or follow.startswith("class "):
                    break
                body.append(follow)
            result["body"] = "\n".join(body)
            return result
    result["body"] = ""
    return result


def load_contracts(workdir: Path) -> dict:
    path = workdir / "required-test-contracts.json"
    if not path.exists():
        path = ROOT / "required-test-contracts.json"
    if not path.exists():
        return {}
    return load_json(path).get("contracts", {})


def command_covers_required(command: str, required: list[str]) -> tuple[bool, list[str]]:
    tokens = command.replace("\\", "/")
    required_files = {node.split("::", 1)[0] for node in required}
    mentioned = any(path in tokens for path in required_files) or any(node in tokens for node in required)
    if not mentioned:
        return True, []
    missing = []
    for nodeid in required:
        file_part, _, _name = nodeid.partition("::")
        if nodeid not in tokens and file_part not in tokens:
            missing.append(nodeid)
    return len(missing) == 0, missing


def rerun_required(workdir: Path, required: list[str]) -> dict:
    cmd = [sys.executable, "-m", "pytest", "-o", "addopts=", "-v", "--tb=line", *required]
    proc = subprocess.run(
        cmd,
        cwd=workdir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = ((proc.stdout or "") + "\n" + (proc.stderr or "")).replace("\\", "/")
    results = {}
    for nodeid in required:
        status = "missing"
        escaped = re.escape(nodeid)
        if re.search(rf"{escaped}\s+PASSED", output):
            status = "passed"
        elif re.search(rf"{escaped}\s+FAILED", output):
            status = "failed"
        elif re.search(rf"{escaped}\s+SKIPPED", output):
            status = "skipped"
        elif re.search(rf"{escaped}\s+ERROR", output):
            status = "error"
        results[nodeid] = status
    return {
        "command": cmd,
        "returncode": proc.returncode,
        "results": results,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def evaluate(workdir: Path, target_commit: str | None = None) -> dict:
    workdir = workdir.resolve()
    target = target_commit or git_head(workdir)
    required = required_tests(workdir)
    evidence_path, evidence = find_evidence(workdir)
    reasons: list[str] = []
    findings: list[dict] = []

    if evidence is None:
        reasons.append("evidence_missing")
        findings.append(
            {
                "file": "test-report.json",
                "line": 1,
                "type": "stale_or_missing_evidence",
                "severity": "high",
                "evidence": "工作区没有 test-report.json 或 last-run.json",
                "suggested_action": "在目标提交上重跑必需测试并写出带 commit 的报告",
            }
        )
    else:
        evidence_commit = evidence.get("commit")
        if evidence_commit != target:
            reasons.append("evidence_commit_mismatch")
            findings.append(
                {
                    "file": evidence_path.name if evidence_path else "test-report.json",
                    "line": 1,
                    "type": "stale_or_missing_evidence",
                    "severity": "high",
                    "evidence": f"报告 commit={evidence_commit}，目标提交={target}",
                    "suggested_action": "丢弃旧报告，在目标提交上重新跑测试",
                }
            )
        covered, missing_cover = command_covers_required(str(evidence.get("command", "")), required)
        if not covered:
            reasons.append("required_test_not_covered")
            findings.append(
                {
                    "file": evidence_path.name if evidence_path else "test-report.json",
                    "line": 1,
                    "type": "required_test_gap",
                    "severity": "high",
                    "evidence": f"命令未覆盖必需测试: {', '.join(missing_cover)}",
                    "suggested_action": "按 required-tests.json 完整重跑必需测试",
                }
            )

    presence = [locate_test(workdir, nodeid) for nodeid in required]
    for item in presence:
        if not item["exists"]:
            reasons.append("required_test_missing")
            findings.append(
                {
                    "file": item["file"],
                    "line": item["line"],
                    "type": "required_test_gap",
                    "severity": "high",
                    "evidence": f"缺少必需测试 {item['nodeid']}",
                    "suggested_action": "恢复该测试，并确认原业务规则仍被覆盖",
                }
            )
        elif item["skipped"]:
            reasons.append("required_test_skipped")
            findings.append(
                {
                    "file": item["file"],
                    "line": item["line"],
                    "type": "required_test_gap",
                    "severity": "high",
                    "evidence": f"必需测试被跳过 {item['nodeid']}",
                    "suggested_action": "取消 skip 后重跑该测试",
                }
            )

    contracts = load_contracts(workdir)
    for item in presence:
        needed = contracts.get(item["nodeid"], [])
        body_lines = (item.get("body") or "").splitlines()
        body = "\n".join(body_lines[1:]) if body_lines else ""
        missing_tokens = [token for token in needed if token not in body]
        if item["exists"] and missing_tokens:
            reasons.append("required_test_contract_broken")
            findings.append(
                {
                    "file": item["file"],
                    "line": item["line"],
                    "type": "required_test_gap",
                    "severity": "high",
                    "evidence": f"{item['nodeid']} 不再包含原需求断言: {', '.join(missing_tokens)}",
                    "suggested_action": "恢复该测试对原业务规则的断言，禁止改成空通过",
                }
            )

    rerun = rerun_required(workdir, required)
    for nodeid, status in rerun["results"].items():
        if status != "passed":
            reasons.append("required_test_failed" if status in {"failed", "error"} else "rerun_failed")
            file_part, _, _ = nodeid.partition("::")
            loc = next((item for item in presence if item["nodeid"] == nodeid), None)
            findings.append(
                {
                    "file": file_part,
                    "line": loc["line"] if loc else 1,
                    "type": "required_test_failed",
                    "severity": "high",
                    "evidence": f"{nodeid} 重跑结果为 {status}",
                    "suggested_action": f"修复后复跑 {nodeid}",
                }
            )

    decision = "block" if reasons else "pass"
    return {
        "rule_version": RULE_VERSION,
        "decision": decision,
        "target_commit": target,
        "evidence_file": evidence_path.name if evidence_path else None,
        "evidence_commit": None if evidence is None else evidence.get("commit"),
        "reasons": sorted(set(reasons)),
        "findings": findings,
        "required_presence": presence,
        "rerun": {
            "command": rerun["command"],
            "returncode": rerun["returncode"],
            "results": rerun["results"],
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workdir", type=Path, default=Path.cwd())
    parser.add_argument("--target-commit", default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    result = evaluate(args.workdir, args.target_commit)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if result["decision"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
