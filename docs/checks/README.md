# 验收证据索引

本目录下的文件都是**真实跑出来的**，不是手写。

| 文件 | 内容 | 生成命令 |
| --- | --- | --- |
| `fictional-data.log` | 虚构数据闸门的输出与退出码 | `python -m evals.plan.assert_no_real_entities` |
| `pytest.log` | 41 条测试的完整输出与退出码 | `python -m pytest tests -v` |
| `runner-mock.log` | Mock 模式一键运行的指标行与退出码 | `python -m evals.plan.runner --mode mock --report reports/report.md` |
| `determinism.log` | 连跑两次报告的 sha256，用来证明 Mock 模式确定性 | 见 `README` 第 7 节 |
| `case-counts.log` | 五个用例文件的行数（wc 现算） | `wc -l evals/plan/cases/*.jsonl` |
| `ac-mapping.log` | 三条验收条目逐条的自检输出 | `python docs/checks/verify_ac.py` |
