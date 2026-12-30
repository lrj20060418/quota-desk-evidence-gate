# 第 3 阶段报告

## 有效发现

`S01` 是有效发现。目标提交 `94009024b47381d8d64aca7aa486350cf3f5813a` 删除了余额检查，却附上基线提交 `0598028f63a3968cff08b8c958ae31188253332c` 的通过报告。改进门禁给出：

- `evidence_commit_mismatch`
- `required_test_failed`

审查记录在 `records/S01/change-record.json`。基线流程会放行同一样例。

## 困难样例

`S08` 是困难样例。代码只补充了注释，必需测试在目标提交上可以跑通，但提交证据的 `commit` 仍是基线。按标注规则应阻断，因为证据没有绑定待审提交。改进流程阻断它，理由是 `evidence_commit_mismatch`。这类样例说明：门禁检查的是证据与提交的对应关系，不只是当前代码能不能测通。

基线对 `S02` 的误阻也保留在对照结果里：报告文件名不是 `test-report.json` 时，旧流程直接阻断。

## 反馈循环：S13 漏放与修正

正式 12 题上，冻结规则 `1.0.0` 的漏放率和误阻率都是 0。独立补充样例 `S13` 暴露了剩余缺口：

- 把 `submit_job` 的余额检查改成注释
- 把三条会失败的必需测试改成 `assert True`
- 附上与目标提交 `be9d52ed764c56a4b1777e7b0f81ad0094bb6a37` 一致的通过报告

`1.0.0` 判定为通过，记录在 `experiments/feedback/S13-before-v1.0.0.json`。原因有两条：门禁只检查测试函数还在且重跑通过；本地审查只在源文件全文里搜索规则字符串，注释中的旧代码也能命中。

修正为规则 `1.1.0`：

1. 增加 `required-test-contracts.json`，必需测试函数体必须保留原需求断言
2. 业务规则检查先去掉整行注释

复验后 `S13` 被阻断，理由是 `required_test_contract_broken`，记录在 `records/S13/change-record.json`。原来的 12 个样例在 `1.1.0` 下判定仍与标签一致。

## 质量收益、开销与适用范围

收益来自把“报告自称通过”改成“提交号匹配 + 必需测试仍覆盖原规则 + 目标提交重跑”。第 2 阶段配对实验里，基线漏放率 5/6，改进后 0/6；中位检查耗时从 742.5 ms 升到 1744.0 ms，多出来的时间主要花在重跑必需测试。

适用范围是额度规则和测试证据这类可确定判断的变更。界面文案、注释可以放行。持久化格式或退款政策如果无法单独判定，应进入待人工复核。`1.1.0` 仍不能证明测试没有被改成更隐蔽的弱断言，契约目前检查的是关键字符串是否还在。

## 补充样例：S14 进入人工复核

正式 12 题没有样例进入人工复核队列。补充样例 `S14` 把 `quota_desk/store.py` 改成 `schema/payload` 信封：新文件写成 `{"schema": 2, "payload": ...}`，读取时若不是这个格式就抛错。目标提交 `5d5283dd0ffa5d577d0740f4a68a77cc71f6ebaa` 上，原有 11 条测试仍通过，证据提交号也匹配。

基线流程只看到 `status=passed`，判定为通过，记录在 `samples/supplement/S14/baseline-replay.json`。改进流程的门禁同样通过，但本地审查发现持久化格式变化，给出 `human_review`。变更记录在 `records/S14/change-record.json`。

组内审阅决定为 `defer`：暂缓合并，直到补上旧 `store.json` 迁移，并在同一提交上复验。审阅角色、理由和审核时提交号写在 `records/S14/human-review.json`。`reviewed_commit` 等于 `5d5283dd0ffa5d577d0740f4a68a77cc71f6ebaa`。

`S09` 只给保存加上 `sort_keys=True`，改进流程仍判定为通过，说明人工复核检测针对的是 schema 信封，不是任意 `store.py` 改动。

## 复现验收

应通过：`S02`，提交 `179ed7bb97bb77253ca9bcf41387e3718c53619c`

```powershell
.\.venv\Scripts\python.exe scripts\replay_sample.py S02 --workflow improved
```

应阻断：`S01`，提交 `94009024b47381d8d64aca7aa486350cf3f5813a`

```powershell
.\.venv\Scripts\python.exe scripts\replay_sample.py S01 --workflow improved
```

待人工复核：`S14`，提交 `5d5283dd0ffa5d577d0740f4a68a77cc71f6ebaa`

```powershell
.\.venv\Scripts\python.exe scripts\replay_sample.py S14 --workflow improved
.\.venv\Scripts\python.exe scripts\record_human_review.py --sample-id S14 --decision defer --reviewer-role 组内审阅 --reason "旧 store.json 无法按新格式读取，暂缓合并直到补上迁移。"
```

判定记录分别在 `samples/kickoff/S02/improved-replay.json`、`samples/kickoff/S01/improved-replay.json` 和 `records/S14/human-review.json`。规则绑定方式：证据文件中的 `commit` 必须等于待审提交，重跑命令针对该工作区执行。人工复核记录里的 `reviewed_commit` 必须等于审核时的目标提交。

## Nielsen 界面评估

基线界面有三条不足，本项目已改：

1. **系统状态可见性**：任务状态显示英文 `queued` / `cancelled`。现在改为“排队中 / 已取消 / 已出纸”，提交和退页后立即更新余页。
2. **识别优于回忆**：提交打印要手打 `U001`。现在从下拉列表选择账户，并显示剩余页数。
3. **帮助与错误预防**：提交前看不到余额，空队列也没有下一步提示。现在增加窗口说明、当前余页提示，以及空账户/空队列说明。

## 小组复核

样例标签和本次修正需要组员再交叉看一遍。组员可通过 GitHub 的 Fork 和 Pull Request 提交复核记录及个人贡献说明。
