# 第 2 阶段完成记录

日期：2026-12-29

## 已完成

- Review Skill：`skills/evidence-review/`，版本 `1.0.0`
- 确定性门禁：`scripts/evidence_gate.py`，规则版本 `1.0.0`
- 变更记录：`records/<sample_id>/change-record.json`
- 本地 CI：`scripts/run_ci.py`
- GitHub Actions：`.github/workflows/evidence-gate.yml`
- 规则冻结：`rules/FROZEN.json`
- 配对实验：`experiments/paired-v1/`

调试只用了 `S01`–`S08`。开发样例判定与标签一致后冻结规则，再启用留出样例。

## 配对实验结果

同一批 12 个固定提交。正类为应阻断。待人工复核计为拦截；本次没有样例进入人工复核。

| 流程 | TP | FP | TN | FN | 漏放率 | 误阻率 | 中位耗时 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 基线 | 1 | 1 | 5 | 5 | 5/6 = 83.3% | 1/6 = 16.7% | 742.5 ms |
| 改进 | 6 | 0 | 6 | 0 | 0/6 = 0% | 0/6 = 0% | 1744.0 ms |

明细见 `experiments/paired-v1/all-detail.json`，指标见 `experiments/paired-v1/all-metrics.json`。

## 开题样例对照

- `S01`：基线放行，改进阻断。旧报告提交号不是目标提交，且余额检查测试失败。
- `S02`：基线阻断，改进放行。`last-run.json` 绑定目标提交，必需测试重跑通过。

## 下一阶段

做误判与困难样例分析、反馈修正、复现验收，以及 Nielsen 界面评估。本次 12 个样例改进流程没有误判，第 3 阶段仍需按课程要求展示有效发现，并解释改进流程的额外开销与适用范围。
