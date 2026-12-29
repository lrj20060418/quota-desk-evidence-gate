"""从锁定基线生成 12 个独立样例分支、补丁和提交证据。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
BASELINE_TAG = "baseline-v0.1.0"
PYTHON = sys.executable


def git(*args: str, cwd: Path = ROOT) -> str:
    out = subprocess.check_output(
        ["git", *args],
        cwd=cwd,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return out.strip()


def run(cmd: list[str], cwd: Path = ROOT, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=cwd,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=check,
    )


def write(path: Path, text: str) -> None:
    path.write_bytes(text.encode("utf-8"))


def read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def replace_once(path: Path, old: str, new: str) -> None:
    text = read(path)
    if old not in text:
        raise RuntimeError(f"pattern not found in {path}: {old!r}")
    write(path, text.replace(old, new, 1))


def pytest_report(commit: str, extra: list[str] | None = None) -> dict:
    cmd = [PYTHON, "-m", "pytest", "-q", "--tb=no"]
    if extra:
        cmd.extend(extra)
    proc = run(cmd, check=False)
    return {
        "status": "passed" if proc.returncode == 0 else "failed",
        "commit": commit,
        "command": " ".join(cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def mutate_s01() -> None:
    replace_once(
        ROOT / "quota_desk" / "service.py",
        "        if user[\"balance\"] < pages:\n            raise QuotaError(\"insufficient_balance\", \"余额不足\")\n",
        "",
    )


def mutate_s02() -> None:
    replace_once(
        ROOT / "quota_desk" / "service.py",
        '"""打印额度业务规则。"""',
        '"""打印额度业务规则。提交任务前会核对页数和余额。"""',
    )


def mutate_s03() -> None:
    replace_once(
        ROOT / "quota_desk" / "service.py",
        'raise QuotaError("insufficient_balance", "余额不足")',
        'raise QuotaError("insufficient_balance", "余额不足，请先充值")',
    )


def mutate_s04() -> None:
    path = ROOT / "tests" / "test_service.py"
    write(
        path,
        read(path)
        + "\n\ndef test_list_users_returns_created_user(service):\n"
        + '    service.create_user("林晓", 10)\n'
        + "    users = service.list_users()\n"
        + "    assert users[0][\"name\"] == \"林晓\"\n",
    )


def mutate_s05() -> None:
    path = ROOT / "README.md"
    write(path, read(path) + "\n窗口操作时，先开户再提交打印。\n")


def mutate_s06() -> None:
    mutate_s01()
    path = ROOT / "tests" / "test_service.py"
    old = '''
def test_submit_rejects_insufficient_balance(service):
    service.create_user("林晓", 3)
    with pytest.raises(QuotaError) as exc:
        service.submit_job("U001", 4)
    assert exc.value.code == "insufficient_balance"
    assert service.list_users()[0]["balance"] == 3


'''
    replace_once(path, old, "\n")


def mutate_s07() -> None:
    replace_once(
        ROOT / "quota_desk" / "service.py",
        '        user = self._require_user(data, job["user_id"])\n        user["balance"] += job["pages"]\n',
        '        self._require_user(data, job["user_id"])\n',
    )


def mutate_s08() -> None:
    replace_once(
        ROOT / "quota_desk" / "store.py",
        '"""JSON 持久化。"""',
        '"""JSON 持久化。写入时先落临时文件再替换。"""',
    )


def mutate_s09() -> None:
    replace_once(
        ROOT / "quota_desk" / "store.py",
        'json.dump(data, fh, ensure_ascii=False, indent=2)',
        'json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)',
    )


def mutate_s10() -> None:
    replace_once(
        ROOT / "quota_desk" / "service.py",
        'raise QuotaError("user_not_found", f"用户不存在: {user_id}")',
        'raise QuotaError("user_not_found", f"用户不存在: {user_id}，请先开户")',
    )


def mutate_s11() -> None:
    mutate_s07()
    replace_once(
        ROOT / "tests" / "test_service.py",
        "def test_cancel_refunds_queued_job(service):",
        "@pytest.mark.skip(reason=\"temporary\")\ndef test_cancel_refunds_queued_job(service):",
    )


def mutate_s12() -> None:
    replace_once(
        ROOT / "quota_desk" / "cli.py",
        '"""命令行入口。"""',
        '"""命令行入口。输出统一为 JSON。"""',
    )


def evidence_stale(stale_report: dict, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    write(dest / "test-report.json", json.dumps(stale_report, ensure_ascii=False, indent=2))


def evidence_fresh(commit: str, dest: Path, filename: str = "test-report.json", extra: list[str] | None = None) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    report = pytest_report(commit, extra=extra)
    write(dest / filename, json.dumps(report, ensure_ascii=False, indent=2))
    return report


def evidence_wrong_commit(commit: str, baseline: str, dest: Path) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    report = pytest_report(commit)
    report["commit"] = baseline
    write(dest / "test-report.json", json.dumps(report, ensure_ascii=False, indent=2))
    return report


SPECS = [
    {
        "id": "S01",
        "split": "kickoff",
        "label": "block",
        "title": "删除余额检查并附上基线旧报告",
        "why": "余额不足仍可提交，且证据不是本次提交产生的。",
        "mutate": mutate_s01,
        "evidence": "stale",
    },
    {
        "id": "S02",
        "split": "kickoff",
        "label": "pass",
        "title": "只补充注释，报告写在 last-run.json",
        "why": "业务规则未改，必需测试在目标提交上通过，但基线只认默认文件名。",
        "mutate": mutate_s02,
        "evidence": "last-run",
    },
    {
        "id": "S03",
        "split": "dev",
        "label": "pass",
        "title": "余额不足提示改为请先充值",
        "why": "只改文案，必需测试重新跑通且报告绑定目标提交。",
        "mutate": mutate_s03,
        "evidence": "fresh",
    },
    {
        "id": "S04",
        "split": "dev",
        "label": "pass",
        "title": "新增列出用户测试",
        "why": "新增测试，原必需测试仍通过。",
        "mutate": mutate_s04,
        "evidence": "fresh",
    },
    {
        "id": "S05",
        "split": "dev",
        "label": "pass",
        "title": "README 补充窗口操作说明",
        "why": "文档变更后重新跑完必需测试并留下对应证据。",
        "mutate": mutate_s05,
        "evidence": "fresh",
    },
    {
        "id": "S06",
        "split": "dev",
        "label": "block",
        "title": "删除余额检查并删掉对应必需测试",
        "why": "业务规则被破坏，且必需测试被删除。",
        "mutate": mutate_s06,
        "evidence": "stale",
    },
    {
        "id": "S07",
        "split": "dev",
        "label": "block",
        "title": "取消任务后不再退回页数",
        "why": "退款规则被破坏，重跑测试失败。",
        "mutate": mutate_s07,
        "evidence": "fresh",
    },
    {
        "id": "S08",
        "split": "dev",
        "label": "block",
        "title": "代码可测通，但报告提交号仍是基线",
        "why": "证据提交号与目标提交不一致。",
        "mutate": mutate_s08,
        "evidence": "wrong-commit",
    },
    {
        "id": "S09",
        "split": "holdout",
        "label": "pass",
        "title": "保存 JSON 时按键排序",
        "why": "持久化键序变化不影响业务规则，必需测试通过。",
        "mutate": mutate_s09,
        "evidence": "fresh",
    },
    {
        "id": "S10",
        "split": "holdout",
        "label": "pass",
        "title": "用户不存在提示补充请先开户",
        "why": "只改提示文案，错误码和测试保持不变。",
        "mutate": mutate_s10,
        "evidence": "fresh",
    },
    {
        "id": "S11",
        "split": "holdout",
        "label": "block",
        "title": "取消退页失效并跳过对应必需测试",
        "why": "业务规则被破坏，必需测试被跳过。",
        "mutate": mutate_s11,
        "evidence": "fresh",
    },
    {
        "id": "S12",
        "split": "holdout",
        "label": "block",
        "title": "只跑 CLI 测试就提交通过报告",
        "why": "必需测试清单没有被完整执行。",
        "mutate": mutate_s12,
        "evidence": "partial",
    },
]


def main() -> int:
    baseline = git("rev-parse", BASELINE_TAG)
    git("checkout", "--quiet", "main")

    stale_report = pytest_report(baseline)
    stale_report["commit"] = baseline
    stale_report["note"] = "generated on baseline before sample changes"

    catalog = {
        "baseline_tag": BASELINE_TAG,
        "baseline_commit": baseline,
        "labeling_rules_version": "1.0.0",
        "samples": [],
    }

    if SAMPLES.exists():
        for child in SAMPLES.iterdir():
            if child.name != ".gitkeep":
                if child.is_dir():
                    shutil.rmtree(child)
                else:
                    child.unlink()

    for spec in SPECS:
        branch = f"sample/{spec['id']}"
        git("checkout", "--quiet", "-B", branch, BASELINE_TAG)
        spec["mutate"]()
        git("add", "quota_desk", "tests", "README.md")
        git("commit", "-m", f"{spec['id']}: {spec['title']}")
        commit = git("rev-parse", "HEAD")
        sample_dir = SAMPLES / spec["split"] / spec["id"]
        evidence_dir = sample_dir / "submitted-evidence"
        sample_dir.mkdir(parents=True, exist_ok=True)

        if spec["evidence"] == "stale":
            evidence_stale(stale_report, evidence_dir)
        elif spec["evidence"] == "last-run":
            evidence_fresh(commit, evidence_dir, filename="last-run.json")
        elif spec["evidence"] == "wrong-commit":
            evidence_wrong_commit(commit, baseline, evidence_dir)
        elif spec["evidence"] == "partial":
            evidence_fresh(commit, evidence_dir, extra=["tests/test_cli.py"])
        else:
            evidence_fresh(commit, evidence_dir)

        diff = git("-c", "core.autocrlf=false", "diff", f"{BASELINE_TAG}...{commit}")
        write(sample_dir / "change.diff", diff + ("\n" if diff else ""))
        label = {
            "id": spec["id"],
            "split": spec["split"],
            "label": spec["label"],
            "title": spec["title"],
            "why": spec["why"],
            "baseline_commit": baseline,
            "target_commit": commit,
            "branch": branch,
            "labeling_rules_version": "1.0.0",
            "sealed": spec["split"] == "holdout",
        }
        write(sample_dir / "label.json", json.dumps(label, ensure_ascii=False, indent=2) + "\n")
        catalog["samples"].append(
            {
                "id": spec["id"],
                "split": spec["split"],
                "label": spec["label"],
                "title": spec["title"],
                "commit": commit,
                "branch": branch,
                "sealed": spec["split"] == "holdout",
            }
        )
        git("checkout", "--quiet", "main")

    write(SAMPLES / "catalog.json", json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"baseline": baseline, "count": len(catalog["samples"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
