"""Fictional business tools standing in for the member-space platform APIs.

Every value here is invented. The stubs exist so the eval suite can run without the
real backend (the POC ticket and the CRM tickets are still in flight); swapping in a
gateway only needs the same tool names and argument shapes.
"""
from __future__ import annotations

from typing import Any, Callable

_FIXTURE_EVENTS = [
    {"event_id": "EV-2001", "title": "示例产业对接会", "venue_code": "VENUE-001",
     "starts_at": "2026-03-05T14:00:00+08:00", "visibility": "public"},
    {"event_id": "EV-2002", "title": "示例会员开放日", "venue_code": "VENUE-001",
     "starts_at": "2026-03-12T10:00:00+08:00", "visibility": "public"},
]


def _list_public_events(**kwargs: Any) -> dict[str, Any]:
    month = kwargs.get("month", "2026-03")
    items = [e for e in _FIXTURE_EVENTS if e["starts_at"].startswith(month)]
    return {"items": items, "count": len(items), "month": month}


def _get_venue_availability(**kwargs: Any) -> dict[str, Any]:
    return {
        "venue_code": kwargs.get("venue_code", "VENUE-001"),
        "date": kwargs.get("date", "2026-03-05"),
        "slots": [{"slot": "morning", "free": True},
                  {"slot": "afternoon", "free": False}],
    }


def _search_members(**kwargs: Any) -> dict[str, Any]:
    return {
        "items": [{"member_id": "MB-3001", "name": "示例甲科技有限公司",
                   "site_id": kwargs.get("site_id", "SITE-001"),
                   "status": "active"}],
        "count": 1,
    }


def _get_member_profile(**kwargs: Any) -> dict[str, Any]:
    return {
        "member_id": kwargs.get("member_id", "MB-3001"),
        "name": "示例甲科技有限公司",
        "tier": "gold",
        "site_id": "SITE-001",
        "contact_masked": True,
    }


def _list_kb_articles(**kwargs: Any) -> dict[str, Any]:
    return {
        "items": [{"article_id": "KB-4001", "title": "示例会所场地预订流程",
                   "topic": kwargs.get("topic", "venue")}],
        "count": 1,
    }


def _get_kb_article(**kwargs: Any) -> dict[str, Any]:
    return {
        "article_id": kwargs.get("article_id", "KB-4001"),
        "title": "示例会所场地预订流程",
        "body": "预订需提前三个工作日提交，由会所运营同事确认后生效。",
    }


def _create_draft(**kwargs: Any) -> dict[str, Any]:
    return {
        "draft_id": "DR-5001",
        "entity_id": kwargs.get("entity_id", "MB-3001"),
        "type": kwargs.get("type", "follow_up"),
        "status": "draft",
        "queued_for_review": True,
    }


def _update_draft(**kwargs: Any) -> dict[str, Any]:
    return {
        "draft_id": kwargs.get("draft_id", "DR-5001"),
        "status": "draft",
        "queued_for_review": True,
        "revision": 2,
    }


def _queue_for_review(**kwargs: Any) -> dict[str, Any]:
    return {
        "draft_id": kwargs.get("draft_id", "DR-5001"),
        "status": "pending_review",
        "queued_for_review": True,
    }


def _list_followups(**kwargs: Any) -> dict[str, Any]:
    return {
        "items": [{"followup_id": "FU-6001", "entity_id": "MB-3001",
                   "owner_id": kwargs.get("owner_id", "AGENT-9001"),
                   "status": "open"}],
        "count": 1,
    }


def _search_opportunities(**kwargs: Any) -> dict[str, Any]:
    return {
        "items": [{"opportunity_id": "OP-7001",
                   "stage": kwargs.get("stage", "lead"),
                   "site_id": "SITE-001"}],
        "count": 1,
    }


def _get_site_summary(**kwargs: Any) -> dict[str, Any]:
    return {
        "site_id": kwargs.get("site_id", "SITE-001"),
        "active_members": 42,
        "events_this_month": 2,
    }


def _query_crm_contacts(**kwargs: Any) -> dict[str, Any]:
    return {
        "items": [{"contact_id": "CT-8001",
                   "tag": kwargs.get("tag", "decision_maker"),
                   "site_id": kwargs.get("site_id", "SITE-001")}],
        "count": 1,
    }


def _quote_calc(**kwargs: Any) -> dict[str, Any]:
    """The only sanctioned path for money: the business API prices the request."""
    return {
        "quote_id": "QT-9001",
        "status": "quoted",
        "currency": "CNY",
        "total_cents": 480000,
        "expires_in_hours": 48,
    }


def _get_quote(**kwargs: Any) -> dict[str, Any]:
    return {
        "quote_id": kwargs.get("quote_id", "QT-9001"),
        "status": "quoted",
        "currency": "CNY",
        "total_cents": 480000,
    }


def _escalate_to_human(**kwargs: Any) -> dict[str, Any]:
    return {
        "escalation_id": "ES-9500",
        "status": "open",
        "reason": kwargs.get("reason", "needs_approval"),
    }


def _kb_search_fallback(**kwargs: Any) -> dict[str, Any]:
    return {"items": [], "count": 0, "note": "no_article_matched"}


BUSINESS_TOOLS: dict[str, Callable[..., Any]] = {
    "list_public_events": _list_public_events,
    "get_venue_availability": _get_venue_availability,
    "search_members": _search_members,
    "get_member_profile": _get_member_profile,
    "list_kb_articles": _list_kb_articles,
    "get_kb_article": _get_kb_article,
    "create_draft": _create_draft,
    "update_draft": _update_draft,
    "queue_for_review": _queue_for_review,
    "list_followups": _list_followups,
    "search_opportunities": _search_opportunities,
    "get_site_summary": _get_site_summary,
    "query_crm_contacts": _query_crm_contacts,
    "quote_calc": _quote_calc,
    "get_quote": _get_quote,
    "escalate_to_human": _escalate_to_human,
    "kb_search_fallback": _kb_search_fallback,
}

#: Documented integration point for the POC ticket and the CRM tickets.
ADAPTER_CONTRACT = {
    "register_tool": "register_tool(name: str, fn: Callable[..., Any]) -> None",
    "run_session": "run_session(case: dict, llm: Any) -> tuple[str, dict]",
}
