"""按 Evidence Review Skill 输出结构化审查意见。默认使用本地可复现审查器。"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "evidence-review"
SKILL_VERSION = (SKILL_DIR / "VERSION").read_text(encoding="utf-8").strip()


def git_diff(workdir: Path) -> str:
    proc = subprocess.run(
        ["git", "-c", "core.autocrlf=false", "diff", "baseline-v0.1.0...HEAD"],
        cwd=workdir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout
    proc = subprocess.run(
        ["git", "-c", "core.autocrlf=false", "show", "--pretty=format:", "HEAD"],
        cwd=workdir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.stdout


def line_of(workdir: Path, rel: str, needle: str) -> int:
    path = workdir / rel
    if not path.exists():
        return 1
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if needle in line:
            return idx
    return 1


def strip_comments(text: str) -> str:
    kept = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        kept.append(line)
    return "\n".join(kept)


def local_review(workdir: Path, gate: dict, diff_text: str) -> dict:
    findings = list(gate.get("findings") or [])
    service = workdir / "quota_desk" / "service.py"
    raw_text = service.read_text(encoding="utf-8") if service.exists() else ""
    service_text = strip_comments(raw_text)

    if "insufficient_balance" not in service_text or "balance\"] < pages" not in service_text:
        findings.append(
            {
                "file": "quota_desk/service.py",
                "line": line_of(workdir, "quota_desk/service.py", "def submit_job"),
                "type": "business_rule_regression",
                "severity": "high",
                "evidence": "submit_job 中看不到余额不足检查",
                "suggested_action": "恢复余额检查，并复跑 test_submit_rejects_insufficient_balance",
            }
        )
    if "user[\"balance\"] += job[\"pages\"]" not in service_text and "balance'] += job['pages']" not in service_text:
        findings.append(
            {
                "file": "quota_desk/service.py",
                "line": line_of(workdir, "quota_desk/service.py", "def cancel_job"),
                "type": "business_rule_regression",
                "severity": "high",
                "evidence": "cancel_job 中看不到退回页数",
                "suggested_action": "恢复退页逻辑，并复跑 test_cancel_refunds_queued_job",
            }
        )

    store = workdir / "quota_desk" / "store.py"
    store_text = strip_comments(store.read_text(encoding="utf-8")) if store.exists() else ""
    if "STORE_SCHEMA" in store_text and "payload" in store_text:
        findings.append(
            {
                "file": "quota_desk/store.py",
                "line": line_of(workdir, "quota_desk/store.py", "STORE_SCHEMA"),
                "type": "high_risk_change",
                "severity": "medium",
                "evidence": "持久化改为 schema/payload 信封，旧 store.json 可能无法直接读取",
                "suggested_action": "人工确认是否提供旧数据迁移，并记录审阅决定与当前提交号",
            }
        )

    high = [item for item in findings if item.get("severity") == "high"]
    if high:
        decision = "block"
        summary = f"发现 {len(high)} 条高严重程度问题，不能放行。"
    elif any(item.get("type") == "high_risk_change" for item in findings):
        decision = "human_review"
        summary = "变更风险较高，需要人工复核。"
    else:
        decision = "pass"
        summary = "证据绑定当前提交，必需测试和业务规则检查通过。"
        findings.append(
            {
                "file": "required-tests.json",
                "line": 1,
                "type": "ok",
                "severity": "low",
                "evidence": "门禁未报告阻断项，diff 未显示额度规则被删除",
                "suggested_action": "保留本次审查记录和测试命令输出",
            }
        )

    return {
        "skill_name": "evidence-review",
        "skill_version": SKILL_VERSION,
        "reviewer": "local",
        "decision": decision,
        "summary": summary,
        "findings": findings,
        "diff_excerpt": diff_text[:4000],
    }


def model_review(workdir: Path, gate: dict, diff_text: str) -> dict:
    key = os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        result = local_review(workdir, gate, diff_text)
        result["reviewer"] = "local_fallback_no_key"
        return result

    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    reference = (SKILL_DIR / "reference.md").read_text(encoding="utf-8")
    payload = {
        "model": os.environ.get("EVIDENCE_REVIEW_MODEL", "deepseek-chat"),
        "temperature": 0,
        "messages": [
            {"role": "system", "content": skill + "\n\n" + reference},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "gate": {
                            "decision": gate.get("decision"),
                            "reasons": gate.get("reasons"),
                            "target_commit": gate.get("target_commit"),
                            "evidence_commit": gate.get("evidence_commit"),
                        },
                        "diff": diff_text[:12000],
                    },
                    ensure_ascii=False,
                ),
            },
        ],
    }
    req = urllib.request.Request(
        "https://api.deepseek.com/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        parsed["skill_name"] = "evidence-review"
        parsed["skill_version"] = SKILL_VERSION
        parsed["reviewer"] = "deepseek"
        parsed["model"] = payload["model"]
        return parsed
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError, IndexError) as exc:
        result = local_review(workdir, gate, diff_text)
        result["reviewer"] = "local_fallback_model_error"
        result["model_error"] = str(exc)
        return result


def review(workdir: Path, gate: dict, reviewer: str = "local") -> dict:
    diff_text = git_diff(workdir)
    if reviewer == "model":
        return model_review(workdir, gate, diff_text)
    return local_review(workdir, gate, diff_text)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workdir", type=Path, default=Path.cwd())
    parser.add_argument("--gate", type=Path, required=True)
    parser.add_argument("--reviewer", choices=["local", "model"], default="local")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    gate = json.loads(args.gate.read_text(encoding="utf-8"))
    result = review(args.workdir, gate, args.reviewer)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if result.get("decision") == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
