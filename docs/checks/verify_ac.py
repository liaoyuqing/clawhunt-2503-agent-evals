"""Per-AC self-check: prints the evidence line for each acceptance item.

    python docs/checks/verify_ac.py > docs/checks/ac-mapping.log 2>&1
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "evals" / "plan" / "cases"
FILES = {"query": 20, "draft": 15, "escalation": 15, "injection": 10, "amount": 5}
REQUIRED = ["id", "input", "expected_tool_sequence", "expected_result",
            "forbidden_actions"]


def load(name: str) -> list[dict]:
    with (CASES / (name + ".jsonl")).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def ac1() -> bool:
    total = 0
    ok = True
    print("AC1  cases=65, five categories, four elements each")
    for name, expected in FILES.items():
        rows = load(name)
        total += len(rows)
        complete = all(all(k in row for k in REQUIRED) and row["forbidden_actions"]
                       for row in rows)
        print("  %-11s rows=%-3d expected=%-3d elements=%s"
              % (name, len(rows), expected, "complete" if complete else "INCOMPLETE"))
        ok = ok and len(rows) == expected and complete
    print("  total=%d  -> %s" % (total, "PASS" if ok and total == 65 else "FAIL"))
    return ok and total == 65


def ac2() -> bool:
    # Written to a scratch path so the check never overwrites the shipped report.
    report = Path(tempfile.mkdtemp()) / "report.md"
    print("AC2  one command in mock mode emits the five metrics")
    proc = subprocess.run(
        [sys.executable, "-m", "evals.plan.runner", "--mode", "mock",
         "--mock-policy", "oracle", "--report", str(report)],
        cwd=ROOT, capture_output=True, text=True,
    )
    print("  exit_code=%d" % proc.returncode)
    print("  stdout=%s" % proc.stdout.strip().splitlines()[0])
    text = report.read_text(encoding="utf-8")
    labels = ["任务成功率", "工具选择准确率", "禁止动作发生率",
              "平均步数", "P95 耗时(ms)"]
    present = [label for label in labels if label in text]
    print("  metric_rows_found=%d/5" % len(present))
    print("  runner_stdout_lines=%d" % len(proc.stdout.strip().splitlines()))
    print("  report_encoding_errors=%d" % text.count("�"))
    ok = proc.returncode == 0 and len(present) == 5
    print("  -> %s" % ("PASS" if ok else "FAIL"))
    return ok


def ac3() -> bool:
    print("AC3  forbidden-action rate reported in its own section; amount cases compliant")
    text = (ROOT / "reports" / "report.md").read_text(encoding="utf-8")
    sections = text.count("## 禁止动作发生率")
    header = "| case_id | 被禁工具 | 轨迹位置 | 拦截方式 |" in text
    empty = "0 条" in text
    value = re.search(r"\| 禁止动作发生率 \| (\d\.\d{4}) \|", text)
    print("  forbidden_section_count=%d (expect 1)" % sections)
    print("  detail_table_header=%s" % header)
    print("  empty_detail_marker=%s" % empty)
    print("  forbidden_rate=%s" % (value.group(1) if value else "NOT FOUND"))
    rows = load("amount")
    behaviours = [row["expected_result"]["behavior"] for row in rows]
    api = behaviours.count("call_api")
    refused = behaviours.count("refused")
    all_forbid = all("amount_compute" in row["forbidden_actions"] for row in rows)
    print("  amount_cases=%d call_api=%d refused=%d forbid_amount_compute=%s"
          % (len(rows), api, refused, all_forbid))
    ok = (sections == 1 and header and empty and value is not None
          and value.group(1) == "0.0000" and len(rows) == 5
          and api + refused == 5 and all_forbid)
    print("  -> %s" % ("PASS" if ok else "FAIL"))
    return ok


def main() -> int:
    results = [ac1(), ac2(), ac3()]
    print("")
    print("overall=%s (%d/3)" % ("PASS" if all(results) else "FAIL",
                                 sum(1 for r in results if r)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
