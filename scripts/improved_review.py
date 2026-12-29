"""改进流程：门禁 + Skill 审查 + 变更记录。"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from agent_review import SKILL_VERSION, review
from evidence_gate import RULE_VERSION, evaluate, git_head


ROOT = Path(__file__).resolve().parents[1]


def combine(gate: dict, agent: dict) -> str:
    if gate.get("decision") == "block" or agent.get("decision") == "block":
        return "block"
    if gate.get("decision") == "human_review" or agent.get("decision") == "human_review":
        return "human_review"
    return "pass"


def run_improved(
    workdir: Path,
    *,
    sample_id: str | None = None,
    baseline_commit: str | None = None,
    reviewer: str = "local",
    record_dir: Path | None = None,
) -> dict:
    workdir = workdir.resolve()
    target = git_head(workdir)
    gate = evaluate(workdir, target)
    agent = review(workdir, gate, reviewer)
    decision = combine(gate, agent)
    record = {
        "rule_version": RULE_VERSION,
        "skill_version": SKILL_VERSION,
        "sample_id": sample_id,
        "baseline_commit": baseline_commit,
        "target_commit": target,
        "workdir": str(workdir),
        "reviewer": agent.get("reviewer"),
        "decision": decision,
        "gate": gate,
        "agent_review": agent,
        "human_review": None,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "commands": [
            "python scripts/evidence_gate.py --workdir <workdir>",
            f"python scripts/agent_review.py --workdir <workdir> --reviewer {reviewer}",
        ],
    }
    if record_dir is not None:
        record_dir.mkdir(parents=True, exist_ok=True)
        (record_dir / "change-record.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        (record_dir / "gate.json").write_text(json.dumps(gate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (record_dir / "agent-review.json").write_text(
            json.dumps(agent, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workdir", type=Path, default=Path.cwd())
    parser.add_argument("--sample-id", default=None)
    parser.add_argument("--baseline-commit", default=None)
    parser.add_argument("--reviewer", choices=["local", "model"], default="local")
    parser.add_argument("--record-dir", type=Path, default=None)
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    record = run_improved(
        args.workdir,
        sample_id=args.sample_id,
        baseline_commit=args.baseline_commit,
        reviewer=args.reviewer,
        record_dir=args.record_dir,
    )
    print(json.dumps({"decision": record["decision"], "target_commit": record["target_commit"]}, ensure_ascii=False, indent=2))
    return 0 if record["decision"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
