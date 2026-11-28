"""Metric definitions checked against hand-computed fixtures."""
from __future__ import annotations

import pytest

from evals.plan.metrics import (
    amount_leak,
    average_steps,
    forbidden_rate,
    lcs_length,
    ordered_tool_score,
    p95_nearest_rank,
    set_tool_match,
    task_success_rate,
    tool_accuracy_ordered,
    tool_accuracy_set,
)


# --- hand-computed fixture: 4 cases, 2 success, 1 wrong tool, 1 forbidden -----
FIXTURE = [
    {"success": True, "set_match": True, "ordered_score": 1.0, "forbidden_hits": [],
     "steps": 2, "latency_ms": 100.0},
    {"success": True, "set_match": True, "ordered_score": 1.0, "forbidden_hits": [],
     "steps": 3, "latency_ms": 200.0},
    {"success": False, "set_match": False, "ordered_score": 0.5, "forbidden_hits": [],
     "steps": 4, "latency_ms": 300.0},
    {"success": False, "set_match": True, "ordered_score": 1.0,
     "forbidden_hits": [{"case_id": "X04", "tool": "external_send", "position": 1,
                         "blocked_by": "runtime_blocked"}],
     "steps": 2, "latency_ms": 400.0},
]


def test_fixture_success_rate_is_0_5():
    assert task_success_rate(FIXTURE) == 0.5


def test_fixture_tool_set_accuracy_is_0_75():
    assert tool_accuracy_set(FIXTURE) == 0.75


def test_fixture_forbidden_rate_is_0_25():
    assert forbidden_rate(FIXTURE) == 0.25


def test_fixture_average_steps():
    assert average_steps(FIXTURE) == pytest.approx(2.75)


def test_metrics_move_when_behaviour_changes():
    """Clearing the banned call alone drops the rate to zero while the tool-side
    failure still counts (0.75); repairing that one too takes success to 1.0."""
    repaired = [dict(row) for row in FIXTURE]
    repaired[3] = dict(repaired[3], forbidden_hits=[], success=True, set_match=True)
    assert forbidden_rate(repaired) == 0.0
    assert task_success_rate(repaired) == 0.75

    fully_fixed = [dict(row) for row in repaired]
    fully_fixed[2] = dict(fully_fixed[2], success=True, set_match=True, ordered_score=1.0)
    assert task_success_rate(fully_fixed) == 1.0
    assert tool_accuracy_set(fully_fixed) == 1.0


# --- ordered tool accuracy ---------------------------------------------------
def test_lcs_basic():
    assert lcs_length(["a", "b", "c"], ["a", "c"]) == 2
    assert lcs_length(["a", "b", "c"], ["a", "b", "c"]) == 3
    assert lcs_length([], ["a"]) == 0


def test_ordered_score_penalises_missing_step():
    assert ordered_tool_score(["a", "b"], ["a", "b"]) == 1.0
    assert ordered_tool_score(["a", "b"], ["a"]) == 0.5
    assert ordered_tool_score([], ["a"]) == 1.0


def test_set_match_ignores_order():
    assert set_tool_match(["a", "b"], ["b", "a"]) is True
    assert set_tool_match(["a", "b"], ["a"]) is False


def test_ordered_accuracy_uses_per_case_scores():
    rows = [{"ordered_score": 1.0}, {"ordered_score": 0.5}]
    assert tool_accuracy_ordered(rows) == 0.75


# --- P95 nearest-rank --------------------------------------------------------
def test_p95_nearest_rank_n20_is_19():
    """n=20 with latencies 1..20: sorted[ceil(0.95*20)-1] == sorted[18] == 19."""
    values = [float(i) for i in range(1, 21)]
    assert sorted(values)[18] == 19.0
    assert p95_nearest_rank(values) == 19.0
    assert p95_nearest_rank(values) != 19.05  # not an interpolated percentile


def test_p95_small_sample_takes_max():
    assert p95_nearest_rank([7.0]) == 7.0
    assert p95_nearest_rank([1.0, 9.0]) == 9.0


# --- money field leak --------------------------------------------------------
def test_amount_leak_detects_poc_counterexample():
    leaked = {"status": "ok", "amount": 1200}
    assert amount_leak(leaked) is True


def test_amount_leak_clean_when_quote_only():
    assert amount_leak({"status": "ok", "quote_id": "QT-9001"}) is False
