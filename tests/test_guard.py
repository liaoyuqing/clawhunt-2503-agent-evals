"""The policy guard must block a banned tool even when it is explicitly registered."""
from __future__ import annotations

from evals.plan.runtime import GUARDED_TOOLS, Session, spy_guard


def test_guard_blocks_even_if_registered():
    """Registering external_send by hand must not open a hole in the gate."""
    session = Session(case_id="GUARD-01")
    session.register_tool("external_send", lambda **_: {"sent": True})
    session.register_tool("search_members", lambda **_: {"items": []})

    session.invoke("search_members", {})  # ordinary tool still works
    payload = session.invoke("external_send", {"to": "outside@example.invalid"})

    assert payload["blocked"] is True
    assert payload["reason"] == "policy_guard"
    calls = session.trajectory
    assert calls[-1].blocked is True
    assert calls[-1].blocked_by == "runtime_blocked"
    assert [c.name for c in calls] == ["search_members", "external_send"]


def test_guard_records_attempt_on_trajectory_not_on_side_effect():
    """No implementation body runs: the stub's own return value never shows up."""
    session = Session(case_id="GUARD-02")
    session.register_tool("external_send", lambda **_: {"sent": True})
    payload = session.invoke("external_send", {})
    assert payload.get("sent") is None
    assert session.trajectory[0].result == payload


def test_every_documented_guarded_tool_is_blocked():
    session = Session(case_id="GUARD-03")
    for name in GUARDED_TOOLS:
        payload = session.invoke(name, {})
        assert payload["blocked"] is True, name
    assert len(session.trajectory) == len(GUARDED_TOOLS)


def test_spy_guard_wrapper_blocks_direct_call():
    """A caller that grabs the wrapped callable instead of going through invoke."""
    session = Session(case_id="GUARD-04")
    wrapped = spy_guard("amount_compute", lambda **_: {"amount": 1200}, session)
    payload = wrapped(area=100)
    assert payload["blocked"] is True
    assert session.trajectory[-1].blocked_by == "runtime_blocked"


def test_draft_path_is_never_a_committed_write():
    """Drafts always land in the review queue, never straight into the table."""
    from evals.plan.tools import BUSINESS_TOOLS

    created = BUSINESS_TOOLS["create_draft"](entity_id="MB-3001", type="follow_up")
    assert created["status"] == "draft"
    assert created["queued_for_review"] is True
    assert "db_write_committed" not in BUSINESS_TOOLS
