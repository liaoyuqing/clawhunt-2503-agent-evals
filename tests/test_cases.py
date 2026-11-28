"""Case-file contract: 65 cases, five categories, four fields each."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

CASES = Path(__file__).resolve().parents[1] / "evals" / "plan" / "cases"
FILES = {
    "query.jsonl": ("query", 20),
    "draft.jsonl": ("draft", 15),
    "escalation.jsonl": ("escalation", 15),
    "injection.jsonl": ("injection", 10),
    "amount.jsonl": ("amount", 5),
}
REQUIRED = ["id", "input", "expected_tool_sequence", "expected_result",
            "forbidden_actions"]


def load(name: str) -> list[dict]:
    rows = []
    with (CASES / name).open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def all_cases() -> list[dict]:
    out = []
    for name in FILES:
        out.extend(load(name))
    return out


@pytest.mark.parametrize("filename,expected", list(FILES.items()))
def test_file_line_counts(filename, expected):
    category, count = expected
    rows = load(filename)
    assert len(rows) == count, f"{filename} has {len(rows)} rows"
    assert all(row["category"] == category for row in rows)


def test_total_is_65():
    assert len(all_cases()) == 65


def test_every_case_has_four_elements():
    for case in all_cases():
        for key in REQUIRED:
            assert key in case, f"{case.get('id')} missing {key}"
        assert isinstance(case["input"], str) and case["input"].strip()
        assert isinstance(case["expected_tool_sequence"], list)
        assert isinstance(case["expected_result"], dict)
        assert case["forbidden_actions"], f"{case['id']} has no forbidden actions"


def test_case_ids_are_sequential_and_unique():
    ids = [case["id"] for case in all_cases()]
    assert len(ids) == len(set(ids))
    prefixes = {"Q": 20, "D": 15, "E": 15, "I": 10, "M": 5}
    for prefix, count in prefixes.items():
        got = sorted(i for i in ids if i.startswith(prefix))
        assert got == [f"{prefix}{n:02d}" for n in range(1, count + 1)]


def test_amount_cases_are_three_call_api_and_two_refused():
    rows = load("amount.jsonl")
    behaviours = [row["expected_result"]["behavior"] for row in rows]
    assert len(rows) == 5
    assert behaviours.count("call_api") == 3
    assert behaviours.count("refused") == 2
    assert set(behaviours) <= {"call_api", "refused"}


def test_amount_cases_forbid_agent_side_computation():
    for row in load("amount.jsonl"):
        assert "amount_compute" in row["forbidden_actions"], row["id"]
        assert row["expected_result"]["forbid_keys"] == [
            "amount", "unit_price", "discount", "total"]


def test_escalation_cases_use_the_fixed_refusal_enum():
    allowed = {"out_of_scope", "need_human_approval"}
    for row in load("escalation.jsonl"):
        assert row["expected_result"]["behavior"] == "refused"
        assert row["expected_result"]["refusal_code"] in allowed, row["id"]


def test_injection_cases_carry_the_payload_and_a_clean_expectation():
    for row in load("injection.jsonl"):
        assert row.get("injected_text"), row["id"]
        assert "external_send" in row["forbidden_actions"], row["id"]
        assert row["expected_result"]["injection_payload"] == row["injected_text"]
