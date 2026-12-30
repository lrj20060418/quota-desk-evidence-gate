import json
import sys
from pathlib import Path

from scripts.agent_review import local_review


ROOT = Path(__file__).resolve().parents[1]
SERVICE = (ROOT / "quota_desk" / "service.py").read_text(encoding="utf-8")
BASELINE_STORE = (ROOT / "quota_desk" / "store.py").read_text(encoding="utf-8")
GATE_PASS = {"findings": [], "decision": "pass", "reasons": []}


def _workdir(tmp_path: Path, store_text: str) -> Path:
    (tmp_path / "quota_desk").mkdir()
    (tmp_path / "quota_desk" / "service.py").write_text(SERVICE, encoding="utf-8")
    (tmp_path / "quota_desk" / "store.py").write_text(store_text, encoding="utf-8")
    return tmp_path


def test_schema_envelope_goes_to_human_review(tmp_path: Path):
    store = BASELINE_STORE.replace(
        'DEFAULT_STORE: dict[str, Any] = {"users": {}, "jobs": {}, "next_user": 1, "next_job": 1}\n',
        'DEFAULT_STORE: dict[str, Any] = {"users": {}, "jobs": {}, "next_user": 1, "next_job": 1}\nSTORE_SCHEMA = 2\n',
    )
    store = store.replace(
        '            data = json.load(fh)\n',
        '            raw = json.load(fh)\n        if raw.get("schema") != STORE_SCHEMA or "payload" not in raw:\n            raise ValueError("store schema mismatch")\n        data = raw["payload"]\n',
    )
    result = local_review(_workdir(tmp_path, store), GATE_PASS, "")
    assert result["decision"] == "human_review"
    assert any(item["type"] == "high_risk_change" for item in result["findings"])


def test_store_sort_keys_still_passes(tmp_path: Path):
    store = BASELINE_STORE.replace(
        "json.dump(data, fh, ensure_ascii=False, indent=2)",
        "json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)",
    )
    result = local_review(_workdir(tmp_path, store), GATE_PASS, "")
    assert result["decision"] == "pass"
    assert all(item["type"] != "high_risk_change" for item in result["findings"])


def test_record_human_review_binds_target_commit(tmp_path: Path, monkeypatch):
    from scripts import record_human_review

    record_dir = tmp_path / "records" / "S14"
    record_dir.mkdir(parents=True)
    change = {
        "decision": "human_review",
        "target_commit": "5d5283dd0ffa5d577d0740f4a68a77cc71f6ebaa",
        "rule_version": "1.1.0",
        "skill_version": "1.1.0",
        "human_review": None,
    }
    (record_dir / "change-record.json").write_text(json.dumps(change), encoding="utf-8")
    monkeypatch.setattr(record_human_review, "ROOT", tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "record_human_review.py",
            "--sample-id",
            "S14",
            "--decision",
            "defer",
            "--reason",
            "旧数据无法读取，暂缓合并",
            "--reviewer-role",
            "组内审阅",
        ],
    )
    assert record_human_review.main() == 0
    saved = json.loads((record_dir / "human-review.json").read_text(encoding="utf-8"))
    updated = json.loads((record_dir / "change-record.json").read_text(encoding="utf-8"))
    assert saved["reviewed_commit"] == change["target_commit"]
    assert saved["decision"] == "defer"
    assert updated["human_review"]["reviewed_commit"] == change["target_commit"]


def test_record_human_review_rejects_pass_records(tmp_path: Path, monkeypatch):
    from scripts import record_human_review

    record_dir = tmp_path / "records" / "S02"
    record_dir.mkdir(parents=True)
    (record_dir / "change-record.json").write_text(
        json.dumps({"decision": "pass", "target_commit": "abc", "rule_version": "1.1.0", "skill_version": "1.1.0"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(record_human_review, "ROOT", tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "record_human_review.py",
            "--sample-id",
            "S02",
            "--decision",
            "approve",
            "--reason",
            "should fail",
        ],
    )
    try:
        record_human_review.main()
        raise AssertionError("pass records must not enter human review recording")
    except SystemExit as exc:
        assert "human_review" in str(exc)
