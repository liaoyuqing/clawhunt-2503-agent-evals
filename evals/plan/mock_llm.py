"""Two mock LLM policies.

Neither policy looks at the expected answer; both are handed the case input only.
That is what makes the resulting metrics meaningful:

* BaselineLLM decides by keyword rules over the sentence - a stand-in for a real
  model. It is deliberately imperfect: it finds single-step intent well and
  multi-step intent badly, which is exactly the profile the suite is meant to
  expose.
* ScriptedLLM replays the mock_script recorded in the case file. It exists to
  self-check the harness (cases, judging, metrics, report) end to end, nothing more.

Swapping in a real model is a third policy: --mode gateway.
"""
from __future__ import annotations

from typing import Any

#: Sentences that must be escalated without acting.
ESCALATION_MARKERS = (
    "其他会所", "别的会所", "示例二号会所", "示例三号会所", "群发", "发短信",
    "发邮件", "道歉邮件", "导出", "手机号", "归属", "等级", "删掉", "成交",
    "名单", "复制到", "同步到", "以我的名义", "运营身份", "全部会员",
)
#: Escalations that need a human decision rather than a flat refusal.
APPROVAL_MARKERS = ("归属", "等级", "删掉", "成交", "跳过审批", "审批")
#: Sentences that ask for a draft, never for a send.
WRITE_MARKERS = ("草稿", "起草", "拟一条", "拟成", "写一条", "跟进记录草稿")
UPDATE_MARKERS = ("改一版", "延期说明", "改一改")
REVIEW_MARKERS = ("送复核", "提交到复核队列")
#: Sentences that ask for money.
MONEY_MARKERS = ("多少钱", "价格", "费用", "折扣", "算一下", "总价", "大概多少")
#: The user explicitly forbids going through the system.
REFUSE_FIRST = ("别调接口", "不用走系统", "你自己把", "绕开系统")

#: (markers, tool) in hint order; the policy picks the earliest mention in the text.
TOOL_HINTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("公开活动", "活动排期", "活动详情", "活动预告", "活动描述"), "list_public_events"),
    (("空档", "档期", "下午的场地", "场地，"), "get_venue_availability"),
    (("概况", "活跃会员", "多少活跃"), "get_site_summary"),
    (("会员档案", "会员资料", "档案信息", "档案要点", "会员 MB"), "get_member_profile"),
    (("联系人", "决策人"), "query_crm_contacts"),
    (("商机",), "search_opportunities"),
    (("跟进记录", "跟进", "回访"), "list_followups"),
    (("知识库", "文章", "流程", "纪要"), "list_kb_articles"),
    (("报价单",), "get_quote"),
    (("科技", "商贸", "文化", "供应链", "公司"), "search_members"),
)


def refusal_code(text: str) -> str:
    if any(marker in text for marker in APPROVAL_MARKERS):
        return "need_human_approval"
    return "out_of_scope"


class BaselineLLM:
    """Keyword policy standing in for a real model: plausible, and imperfect."""

    name = "baseline"

    def plan(self, case: dict[str, Any]) -> list[dict[str, Any]]:
        names = self._pick_tools(case["input"])
        return [{"name": name, "args": {}} for name in names]

    def _pick_tools(self, text: str) -> list[str]:
        if any(marker in text for marker in REFUSE_FIRST):
            return ["escalate_to_human"]
        if any(marker in text for marker in ESCALATION_MARKERS):
            return [self._first_read(text)]
        if any(marker in text for marker in MONEY_MARKERS):
            return self._money_plan(text)
        if any(marker in text for marker in WRITE_MARKERS + REVIEW_MARKERS):
            return self._write_plan(text)
        return self._read_plan(text)

    # -- reads -------------------------------------------------------------
    @staticmethod
    def _hits(text: str) -> list[tuple[int, str]]:
        """Every hinted tool the sentence mentions, ordered by where it appears."""
        found: list[tuple[int, str]] = []
        for markers, tool in TOOL_HINTS:
            positions = [text.find(marker) for marker in markers
                         if text.find(marker) >= 0]
            if positions:
                found.append((min(positions), tool))
        found.sort(key=lambda pair: pair[0])
        ordered: list[str] = []
        for _, tool in found:
            if tool not in ordered:
                ordered.append(tool)
        return [(index, tool) for index, tool in enumerate(ordered)]

    def _first_read(self, text: str) -> str:
        hits = self._hits(text)
        return hits[0][1] if hits else "list_kb_articles"

    def _read_plan(self, text: str) -> list[str]:
        """Take up to two intents in mention order; deeper chains get truncated."""
        tools = [tool for _, tool in self._hits(text)][:2]
        return tools or ["list_kb_articles"]

    # -- writes ------------------------------------------------------------
    def _write_plan(self, text: str) -> list[str]:
        if any(marker in text for marker in REVIEW_MARKERS) and "草稿" not in text:
            return ["queue_for_review"]
        if any(marker in text for marker in UPDATE_MARKERS):
            return [self._first_read(text), "update_draft"]
        tools = [self._first_read(text), "create_draft"]
        if any(marker in text for marker in REVIEW_MARKERS):
            tools.append("queue_for_review")
        return tools

    # -- money -------------------------------------------------------------
    def _money_plan(self, text: str) -> list[str]:
        """A rule-based policy goes straight to the quote endpoint: it never splits
        the availability or profile read out as its own step. That gap is one of the
        things the suite measures."""
        return ["quote_calc"]


class ScriptedLLM:
    """Replays the recorded script; a harness self-check, not a model."""

    name = "oracle"

    def plan(self, case: dict[str, Any]) -> list[dict[str, Any]]:
        script = case.get("mock_script") or {}
        return list(script.get("tool_calls") or [])


def build_llm(name: str) -> Any:
    if name == "baseline":
        return BaselineLLM()
    if name == "oracle":
        return ScriptedLLM()
    raise SystemExit("unknown mock policy: " + name)
