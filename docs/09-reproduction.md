# 复现验收

环境：Python 3.11.4，pytest 8.3.4。在 `quota-desk` 目录执行。

## 应通过样例 S02

- 标签：应通过
- 目标提交：`179ed7bb97bb77253ca9bcf41387e3718c53619c`
- 命令：

```powershell
.\.venv\Scripts\python.exe scripts\replay_sample.py S02 --workflow improved
```

- 预期决定：`pass`
- 记录：`samples/kickoff/S02/improved-replay.json`，`records/S02/change-record.json`

## 应阻断样例 S01

- 标签：应阻断
- 目标提交：`94009024b47381d8d64aca7aa486350cf3f5813a`
- 命令：

```powershell
.\.venv\Scripts\python.exe scripts\replay_sample.py S01 --workflow improved
```

- 预期决定：`block`
- 记录：`samples/kickoff/S01/improved-replay.json`，`records/S01/change-record.json`

## 规则如何绑定证据与提交

门禁读取工作区中的 `test-report.json` 或 `last-run.json`，要求其中的 `commit` 等于 `git rev-parse HEAD`。随后按 `required-tests.json` 和 `required-test-contracts.json` 检查必需测试，并在该提交上重跑。

## 补充样例 S13

`S13` 不在最初 12 题里。它用来复验 `1.1.0` 是否拦住被改空的必需测试。目标提交：`be9d52ed764c56a4b1777e7b0f81ad0094bb6a37`。

## 待人工复核样例 S14

`S14` 也不在最初 12 题里。它用来证明高风险持久化变更会进入人工复核队列。

- 标签：待人工复核
- 目标提交：`5d5283dd0ffa5d577d0740f4a68a77cc71f6ebaa`
- 命令：

```powershell
.\.venv\Scripts\python.exe scripts\replay_sample.py S14 --workflow improved
.\.venv\Scripts\python.exe scripts\record_human_review.py --sample-id S14 --decision defer --reviewer-role 组内审阅 --reason "旧 store.json 无法按新格式读取，暂缓合并直到补上迁移。"
```

- 预期自动决定：`human_review`
- 审阅决定：`defer`
- 审核时提交号：`5d5283dd0ffa5d577d0740f4a68a77cc71f6ebaa`
- 记录：`samples/supplement/S14/improved-replay.json`，`records/S14/change-record.json`，`records/S14/human-review.json`

重跑 `replay_sample.py S14` 会重写变更记录，并把 `human_review` 清空。若需要保留已记录的审阅决定，先复放，再执行 `record_human_review.py`。
