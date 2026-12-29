# 基线行为：Coding Agent、测试与审查

## 当前流程

```mermaid
flowchart LR
  issue[需求或缺陷] --> agent[Coding Agent 或开发者改代码]
  agent --> maybeTest{是否运行测试}
  maybeTest -->|有时运行| report[写出 test-report.json]
  maybeTest -->|经常不跑| stale[沿用旧报告或口头说已测]
  report --> review[审查者或 Agent 看 diff 和报告]
  stale --> review
  review --> gate{报告写着 passed?}
  gate -->|是| merge[放行]
  gate -->|否或缺失| block[阻断]
```

基线审查实现是 `scripts/baseline_review.py`。它只检查：

1. 工作区是否存在 `test-report.json`
2. 其中 `status` 是否为 `passed`

它不核对提交号，不复跑测试，不检查必需测试是否还在，也不保存与当前提交绑定的审查记录。

## 受影响的人

- 窗口工作人员：余额检查失效后，账户可能被扣成错误页数，或超额打印。
- 后续开发者：看到“测试通过”却无法判断那次运行对应哪次提交。
- 审查者：缺少可复验命令和提交标识，只能凭印象合并。

## 可复现缺陷

### 漏放

`S01` 删除 `submit_job` 的余额检查。账户只有 3 页时仍能提交 4 页任务。样例附带基线阶段生成的通过报告。基线审查放行。

复现：

```powershell
.\.venv\Scripts\python.exe scripts\replay_sample.py S01 --workflow baseline
```

### 误阻

`S02` 只补充注释，完整测试通过，报告写在 `last-run.json`。基线审查因为默认文件名不存在而阻断。

### 证据无法保留

基线报告使用 `--omit-commit`，不写提交号。即使后来代码又改了一次，同一份 `passed` 报告仍可被拿来过审。`S08` 用来固定这个问题。

## 现有流程为何失败

- 放行条件是“有一份自称通过的报告”，与当前工作区是否测过无关。
- 阻断条件是“默认文件不存在”，与测试是否真的失败无关。
- 审查结束后只留下一个容易被复制的 JSON，没有基线提交、目标提交、命令和必需测试结果。
