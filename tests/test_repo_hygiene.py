"""Repository hygiene: this repo ships no credential and no machine-local path."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_scanner():
    path = ROOT / "docs" / "checks" / "verify_no_secrets.py"
    spec = importlib.util.spec_from_file_location("verify_no_secrets", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_no_credential_or_local_path_in_any_tracked_file():
    scanner = load_scanner()
    hits = scanner.scan(ROOT)
    assert hits == [], hits


def test_scanner_actually_catches_a_planted_token(tmp_path):
    """A clean result must mean the pattern works, not that it never runs."""
    scanner = load_scanner()
    planted = tmp_path / "leak.txt"
    planted.write_text("token = " + "".join(["c", "p", "h", "_"]) + "0" * 32,
                       encoding="utf-8")
    hits = scanner.scan(tmp_path)
    assert [h["pattern"] for h in hits] == ["token_prefix"]


def test_readme_states_the_mock_policy_limits():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "--mock-policy baseline" in text
    assert "不代表任何模型的真实能力" in text or "不代表任何真实模型的表现" in text


def test_reports_carry_their_policy_provenance():
    for name in ("report.md", "report-baseline.md"):
        text = (ROOT / "reports" / name).read_text(encoding="utf-8")
        assert "- 被测策略：" in text, name
        assert "| 指标 | 实测 | 门槛 | 判定 |" in text, name