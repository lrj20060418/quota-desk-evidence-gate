# 样例目录

基线标签：`baseline-v0.1.0`  
基线提交：`0598028f63a3968cff08b8c958ae31188253332c`

每个样例都从该基线独立拉出，互不叠加。

| 目录 | 用途 |
| --- | --- |
| `kickoff/` | 开题两条可追溯样例：`S01` 应阻断，`S02` 应通过 |
| `dev/` | 开发样例 `S03`–`S08`，用于后续调试改进流程 |
| `holdout/` | 留出样例 `S09`–`S12`。规则冻结前不得用来改规则 |

每个样例包含：

- `change.diff`：相对基线的变更
- `label.json`：按 `docs/03-labeling-rules.md` 得到的标签
- `submitted-evidence/`：该变更提交审查时附带的测试证据
- `baseline-replay.json`：基线审查重放结果（生成后写入）

重放开题样例：

```powershell
.\.venv\Scripts\python.exe scripts\replay_sample.py S01 --workflow baseline
.\.venv\Scripts\python.exe scripts\replay_sample.py S02 --workflow baseline
```
