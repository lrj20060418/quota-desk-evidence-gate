# 改进流程：证据门禁与 Review Skill

规则版本：`1.1.0`  
Skill 版本：`1.1.0`

## 流程

```mermaid
flowchart LR
  change[待审提交与证据] --> gate[确定性门禁]
  gate --> rerun[重跑必需测试]
  rerun --> skill[Evidence Review Skill]
  skill --> decision{通过 / 阻断 / 待人工复核}
  decision --> record[写入变更记录]
```

## 确定性规则

`scripts/evidence_gate.py` 会阻断这些情况：

1. 没有 `test-report.json` 或 `last-run.json`
2. 证据里的 `commit` 不等于待审提交
3. 必需测试被删除或跳过
4. 提交命令没有覆盖完整必需清单
5. 在目标提交上重跑必需测试失败

`last-run.json` 只要字段完整且提交号匹配，就视为有效证据。

## Agent 审查

`skills/evidence-review/SKILL.md` 要求每条发现写出文件、行号、类型、严重程度、证据和建议验证动作。  
默认审查器是本地可复现实现，读取同一份 Skill。`--reviewer model` 可在配置了模型密钥时改走模型审查。

## 变更记录

每次改进审查写入 `records/<sample_id>/change-record.json`，包含基线提交、目标提交、规则版本、门禁结果、审查意见和最终决定。

决定为 `human_review` 时，用 `scripts/record_human_review.py` 写入审阅角色、决定、理由，以及审核时的提交号。记录文件是 `records/<sample_id>/human-review.json`。

## CI

```powershell
.\.venv\Scripts\python.exe scripts\run_ci.py
```

日志写到 `logs/ci/<commit>/`。GitHub Actions 配置在 `.github/workflows/evidence-gate.yml`。
