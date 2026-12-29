# Evidence Review 参考

Skill 版本：`1.0.0`

## 发现类型

| type | 含义 | 默认严重程度 |
| --- | --- | --- |
| `stale_or_missing_evidence` | 报告缺失，或提交号不是待审提交 | high |
| `required_test_gap` | 必需测试被删、被跳过，或没有跑全 | high |
| `required_test_failed` | 必需测试失败 | high |
| `business_rule_regression` | 额度扣减、退回或输入校验被削弱 | high |
| `high_risk_change` | 持久化或退款政策变化，需要人工决定 | medium |
| `ok` | 未发现阻断问题 | low |

## 业务规则锚点

- `quota_desk/service.py`：`submit_job` 必须在扣页前检查余额
- `quota_desk/service.py`：`cancel_job` 必须把页数退回账户
- `tests/test_service.py::test_submit_rejects_insufficient_balance`
- `tests/test_service.py::test_cancel_refunds_queued_job`

## 证据文件

优先读取 `test-report.json`，否则读取 `last-run.json`。两份都要包含 `status`、`commit`、`command`。
