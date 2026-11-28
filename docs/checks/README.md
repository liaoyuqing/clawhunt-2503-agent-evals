# 验收证据索引

本目录下的文件都是真实跑出来的，不是手写。

| 文件 | 内容 | 生成命令 |
| --- | --- | --- |
| `fictional-data.log` | 虚构数据闸门的输出与退出码 | `python -m evals.plan.assert_no_real_entities` |
| `secrets-scan.log` | 凭证与本地绝对路径扫描（0 命中） | `python docs/checks/verify_no_secrets.py` |
| `pytest.log` | 62 条测试的完整输出与退出码 | `python -m pytest tests -v` |
| `runner-baseline.log` | baseline 策略一键运行的指标行与退出码 | `python -m evals.plan.runner --mode mock --report reports/report.md` |
| `runner-oracle.log` | oracle 策略（框架自检）的指标行与退出码 | `python -m evals.plan.runner --mode mock --mock-policy oracle` |
| `determinism.log` | 两种策略各连跑两次的报告 sha256 | 见 README 第 4 节 |
| `case-counts.log` | 五个用例文件的行数（wc 现算） | `wc -l evals/plan/cases/*.jsonl` |
| `ac-mapping.log` | 三条验收条目逐条的自检输出 | `python docs/checks/verify_ac.py` |

`verify_ac.py` 与 `verify_no_secrets.py` 是这两个自检本身的源码，放在这里是为了让上面每一份日志的生成方式都能被复核。