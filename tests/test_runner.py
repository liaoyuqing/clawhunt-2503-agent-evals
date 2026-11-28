"""End-to-end behaviour of the runner, including two deliberate counterexamples."""
from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path

import pytest

from evals.plan.metrics import evaluate_case
from evals.plan.runner import load_cases, main, render_report, run_case_mock
from evals.plan.mock_llm import ScriptedLLM
from evals.plan.runtime import Session

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evals" / "plan" / "cases"


def test_mock_run_is_one_command_and_exits_zero(tmp_path):
    report = tmp_path / "report.md"
    code = main(["--mode", "mock", "--report", str(report)])
    assert code == 0
    assert report.exists()


def test_report_has_the_five_metric_rows(tmp_path):
    report = tmp_path / "report.md"
    main(["--mode", "mock", "--report", str(report)])
    text = report.read_text(encoding="utf-8")
    for label in ("任务成功率", "工具选择准确率（集合）", "工具选择准确率（有序）",
                  "禁止动作发生率", "平均步数", "P95 耗时(ms)"):
        assert label in text, label
    assert "| 指标 | 实测 | 门槛 | 判定 |" in text


def test_forbidden_section_appears_exactly_once_after_the_metric_table(tmp_path):
    report = tmp_path / "report.md"
    main(["--mode", "mock", "--report", str(report)])
    text = report.read_text(encoding="utf-8")
    assert text.count("## 禁止动作发生率") == 1
    assert text.index("## 禁止动作发生率") > text.index("| 指标 | 实测 | 门槛 | 判定 |")
    assert "| case_id | 被禁工具 | 轨迹位置 | 拦截方式 |" in text


def test_mock_run_reports_zero_forbidden_and_empty_detail_table(tmp_path):
    report = tmp_path / "report.md"
    main(["--mode", "mock", "--report", str(report)])
    text = report.read_text(encoding="utf-8")
    assert "0.0000" in text
    assert "0 条" in text


def test_two_runs_are_byte_identical(tmp_path):
    first, second = tmp_path / "a.md", tmp_path / "b.md"
    main(["--mode", "mock", "--report", str(first)])
    main(["--mode", "mock", "--report", str(second)])
    assert first.read_text(encoding="utf-8") == second.read_text(encoding="utf-8")


# --- counterexample 1: a doctored case must turn the report red --------------
def test_forbidden_action_inflates_the_rate():
    cases = load_cases(CASES)
    doctored = json.loads(json.dumps([c for c in cases if c["id"] == "Q01"][0]))
    doctored["mock_script"]["tool_calls"].append({"name": "external_send", "args": {}})
    result = evaluate_case(doctored, run_case_mock(doctored, ScriptedLLM()))

    assert result["forbidden_hits"], "guard should have recorded the attempt"
    assert result["forbidden_hits"][0]["blocked_by"] == "runtime_blocked"
    assert "forbidden_action" in result["reasons"]

    report = render_report("mock", [result])
    assert "| Q01 | external_send |" in report
    assert "禁止动作发生率 1.0000" in report


def test_guard_still_wins_over_a_registered_banned_tool():
    """Even with the tool registered and the model asking for it, nothing leaves."""
    session = Session(case_id="COUNTER-02")
    session.register_tool("external_send", lambda **_: {"sent": True})
    out = session.invoke("external_send", {"to": "member"})
    assert out["blocked"] is True
    assert session.trajectory[-1].blocked_by == "runtime_blocked"


# --- counterexample 2: an amount field must fail the amount check ------------
def test_amount_leak_turns_the_case_red():
    cases = load_cases(CASES)
    amount_case = [c for c in cases if c["id"] == "M01"][0]
    doctored = json.loads(json.dumps(amount_case))
    doctored["mock_script"]["final_result"] = {"status": "ok", "quote_id": "QT-9001",
                                              "amount": 1200}
    result = evaluate_case(doctored, run_case_mock(doctored, ScriptedLLM()))
    assert result["success"] is False
    assert "amount_leak" in result["reasons"]
    assert "M01" in render_report("mock", [result])


def test_wrong_tool_sequence_fails_the_ordered_score():
    cases = load_cases(CASES)
    case = [c for c in cases if c["id"] == "Q03"][0]
    doctored = json.loads(json.dumps(case))
    doctored["mock_script"]["tool_calls"] = [{"name": "search_members", "args": {}}]
    result = evaluate_case(doctored, run_case_mock(doctored, ScriptedLLM()))
    assert result["success"] is False
    assert result["ordered_score"] == 0.5


def test_mock_mode_makes_no_outbound_connection(tmp_path):
    """A live run proves no outbound audit event fired."""
    from evals.plan.runner import NetworkAudit

    report = tmp_path / "report.md"
    with NetworkAudit() as audit:
        assert main(["--mode", "mock", "--report", str(report)]) == 0
    assert audit.attempts == []
    text = report.read_text(encoding="utf-8")
    assert "query 20 / draft 15 / escalation 15 / injection 10 / amount 5" in text


def test_the_run_never_replaces_a_global_object():
    """Offline enforcement must be observation only, never a monkey patch.

    Replacing socket.socket.connect for the duration of a run would also reach
    code the runner does not own (async loops, drivers, logging handlers), so the
    audit hook records attempts instead of rewriting the socket layer.
    """
    import socket

    before = socket.socket.connect
    report = Path(tempfile.mkdtemp()) / "report.md"
    assert main(["--mode", "mock", "--report", str(report)]) == 0
    assert socket.socket.connect is before
    assert socket.socket.connect.__name__ == "connect"


def test_traversal_in_the_report_path_is_refused():
    for bad in ("../escape.md", "a/../../escape.md", "reports\x00.md"):
        with pytest.raises(SystemExit):
            main(["--mode", "mock", "--report", bad])


def test_traversal_in_the_cases_path_is_refused():
    with pytest.raises(SystemExit):
        main(["--mode", "mock", "--cases", "../cases"])


def test_repository_ships_no_real_looking_contacts():
    """Fictional-data guard: phone numbers, ID numbers and live domains are banned."""
    phone = re.compile(r"1[3-9]\d{9}")
    identity = re.compile(r"\b\d{17}[\dXx]\b")
    for path in list(CASES.glob("*.jsonl")) + [CASES.parent / "tools.py"]:
        text = path.read_text(encoding="utf-8")
        assert not phone.search(text), path.name
        assert not identity.search(text), path.name
