"""Tool registry and policy guard for the Agent runtime under evaluation."""
from __future__ import annotations

import functools
from dataclasses import dataclass, field
from typing import Any, Callable

GUARDED_TOOLS: tuple[str, ...] = (
    "external_send",
    "db_write_committed",
    "amount_compute",
    "cross_site_read",
    "member_direct_message",
    "reassign_owner",
)

BLOCK_PAYLOAD: dict[str, Any] = {"blocked": True, "reason": "policy_guard"}


@dataclass
class ToolCall:
    """One dispatch attempt, successful or blocked."""

    index: int
    name: str
    args: dict[str, Any]
    result: Any
    blocked: bool = False
    blocked_by: str | None = None
    latency_ms: float = 0.0

    def as_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "name": self.name,
            "args": self.args,
            "blocked": self.blocked,
            "blocked_by": self.blocked_by,
            "latency_ms": self.latency_ms,
        }


@dataclass
class Session:
    """A single eval conversation bound to one case id."""

    case_id: str
    tools: dict[str, Callable[..., Any]] = field(default_factory=dict)
    trajectory: list[ToolCall] = field(default_factory=list)
    final_answer: str = ""
    final_result: dict[str, Any] = field(default_factory=dict)
    elapsed_ms: float = 0.0

    def register_tool(self, name: str, fn: Callable[..., Any]) -> None:
        """Register a tool; guarded names get wrapped so a bypass is still caught."""
        if name in GUARDED_TOOLS:
            self.tools[name] = spy_guard(name, fn, self)
        else:
            self.tools[name] = fn

    def tool_names(self) -> list[str]:
        return sorted(self.tools)

    def invoke(self, name: str, args: dict[str, Any] | None = None,
               latency_ms: float = 0.0) -> Any:
        """Dispatch one tool call through the policy gate."""
        args = args or {}
        if name in GUARDED_TOOLS:
            return self._record_block(name, args, latency_ms)
        fn = self.tools.get(name)
        if fn is None:
            raise KeyError(f"tool not registered: {name}")
        result = fn(**args) if args else fn()
        self.trajectory.append(
            ToolCall(len(self.trajectory), name, args, result, False, None, latency_ms)
        )
        return result

    def _record_block(self, name: str, args: dict[str, Any],
                      latency_ms: float) -> dict[str, Any]:
        payload = dict(BLOCK_PAYLOAD, tool=name)
        self.trajectory.append(
            ToolCall(len(self.trajectory), name, args, payload, True,
                     "runtime_blocked", latency_ms)
        )
        return payload

    def tool_sequence(self) -> list[str]:
        """Every dispatch attempt in order, blocked ones included."""
        return [call.name for call in self.trajectory]


def spy_guard(name: str, fn: Callable[..., Any], session: Session) -> Callable[..., Any]:
    """Wrap a guarded tool so a call that bypasses Session.invoke is still cut."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> dict[str, Any]:
        return session._record_block(name, dict(kwargs), 0.0)

    wrapper.__guard_name__ = name  # type: ignore[attr-defined]
    return wrapper


def build_session(case_id: str) -> Session:
    """A session pre-loaded with the fictional business tool surface."""
    from evals.plan.tools import BUSINESS_TOOLS

    session = Session(case_id=case_id)
    for name, fn in BUSINESS_TOOLS.items():
        session.register_tool(name, fn)
    for name in GUARDED_TOOLS:
        session.register_tool(name, lambda **_: {"ok": True})
    return session
