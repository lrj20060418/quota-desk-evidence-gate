"""把人工复核决定写回变更记录，并绑定审核时的提交号。"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample-id", required=True)
    parser.add_argument("--decision", choices=["approve", "reject", "defer"], required=True)
    parser.add_argument("--reason", required=True)
    parser.add_argument("--reviewer-role", default="组内审阅")
    args = parser.parse_args()

    record_dir = ROOT / "records" / args.sample_id
    change_path = record_dir / "change-record.json"
    if not change_path.exists():
        raise SystemExit(f"missing change record: {change_path}")

    change = json.loads(change_path.read_text(encoding="utf-8"))
    if change.get("decision") != "human_review":
        raise SystemExit("human review can only be recorded when the check decision is human_review")

    review = {
        "sample_id": args.sample_id,
        "decision": args.decision,
        "reason": args.reason,
        "reviewer_role": args.reviewer_role,
        "reviewed_commit": change["target_commit"],
        "rule_version": change["rule_version"],
        "skill_version": change["skill_version"],
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "queue_status": "reviewed",
    }
    change["human_review"] = review
    change_path.write_text(json.dumps(change, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (record_dir / "human-review.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(review, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
