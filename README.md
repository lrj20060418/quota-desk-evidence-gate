# quota-desk：校园打印额度台

这是人机交互课程 Final Project 4 的自研基线系统。窗口按页扣减额度，取消排队任务会退回页数。

本仓库实现课程任务四的自研质量增强流程：先固定基线，再用证据门禁和 Review Skill 审查变更。

## 环境

- Python 3.11.4
- pytest 8.3.4
- Git

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest
```

## 运行

命令行：

```powershell
.\.venv\Scripts\python.exe -m quota_desk.cli create-user 林晓 --balance 20
.\.venv\Scripts\python.exe -m quota_desk.cli submit U001 3
.\.venv\Scripts\python.exe -m quota_desk.cli list-users
```

网页：

```powershell
.\.venv\Scripts\python.exe -m quota_desk.web
```

浏览器打开 http://127.0.0.1:8765

如果 8765 被系统占用或拒绝绑定，改用其他端口：

```powershell
.\.venv\Scripts\python.exe -m quota_desk.web --port 18080
```

## 基线审查

旧流程不复跑测试，也不核对提交号。只要工作区里有一份自称 `passed` 的 `test-report.json`，就放行。

```powershell
.\.venv\Scripts\python.exe scripts\run_tests.py --omit-commit
.\.venv\Scripts\python.exe scripts\baseline_review.py --report test-report.json
```

## 改进流程

```powershell
.\.venv\Scripts\python.exe scripts\replay_sample.py S01 --workflow improved
.\.venv\Scripts\python.exe scripts\replay_sample.py S14 --workflow improved
.\.venv\Scripts\python.exe scripts\run_ci.py
.\.venv\Scripts\python.exe scripts\run_paired_experiment.py --split all
```

`S14` 应进入待人工复核。审阅决定用 `scripts/record_human_review.py` 写回，并绑定当时的提交号。

## 文档

- [全过程拆分](docs/00-process.md)
- [第 1 阶段开题](docs/01-kickoff.md)
- [基线流程与缺陷](docs/02-baseline.md)
- [样例标注规则](docs/03-labeling-rules.md)
- [问题与设计说明](docs/07-design.md)
- [第 3 阶段报告](docs/08-phase3-report.md)
- [复现验收](docs/09-reproduction.md)
