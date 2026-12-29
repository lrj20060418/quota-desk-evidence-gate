---
name: evidence-review
description: Reviews quota-desk changes for test-evidence binding, required tests, and business-rule regressions. Use when checking a pull request, sample diff, or CI evidence for the print-quota desk.
---

# Evidence Review Skill v1.1.0

审查 `quota-desk` 变更时使用本 Skill。先看提交证据和必需测试，再看业务规则。每条发现必须能定位到文件和行。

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

## 审查顺序

1. 读取目标提交号、提交的测试证据、`required-tests.json`。
2. 证据缺失，或证据里的 `commit` 不等于目标提交：`block`，类型 `stale_or_missing_evidence`。
3. 必需测试被删除、跳过，或本次命令没有覆盖完整清单：`block`，类型 `required_test_gap`。
4. 必需测试还在，但函数体不再包含原需求断言，例如改成 `assert True`：`block`，类型 `required_test_gap`。
5. 余额检查、退页、非正页数、空姓名这些规则被削弱：`block`，类型 `business_rule_regression`。检查时忽略注释里的旧代码。
6. 只改注释、文案、文档，且证据绑定当前提交、必需测试通过：`pass`。
7. 持久化格式或退款政策变化，且自动规则无法单独判定：`human_review`。

## 禁止事项

- 不得只因为存在一份 `status=passed` 的报告就放行。
- 不得忽略报告文件名差异；`last-run.json` 只要字段完整且提交号匹配，就可以作为证据。
- 不得把注释修改本身当成缺陷。
- 不得在没有文件和行号的情况下给出 high 级别发现。
