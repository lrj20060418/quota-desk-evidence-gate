---
name: evidence-review
description: Reviews quota-desk changes for test-evidence binding, required tests, and business-rule regressions. Use when checking a pull request, sample diff, or CI evidence for the print-quota desk.
---

# Evidence Review Skill v1.0.0

审查 `quota-desk` 变更时使用本 Skill。先看提交证据和必需测试，再看业务规则。每条发现必须能定位到文件和行。

完整规则见仓库内 `skills/evidence-review/SKILL.md` 与 `skills/evidence-review/reference.md`。

## 必须输出的字段

每条发现都要包含：

- `file`：相对仓库根目录的路径
- `line`：从 1 开始的行号；整份证据问题可写 `1`
- `type`：发现类型，使用 `reference.md` 中的取值
- `severity`：`high` / `medium` / `low`
- `evidence`：引用的报告字段、测试名、diff 片段或命令
- `suggested_action`：下一步验证动作，例如复跑哪条测试、补哪份报告

最后给出：

- `decision`：`pass` / `block` / `human_review`
- `summary`：一两句说明
