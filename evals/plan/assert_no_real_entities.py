"""Fictional-data gate: refuse to run if a case file carries a real-looking entity.

The suite must only ever contain invented companies, venues and members. This scanner
blocks the three shapes that leak real data by accident: mainland mobile numbers,
18-digit identity numbers, and live top-level domains inside case text.

    python -m evals.plan.assert_no_real_entities --cases evals/plan/cases
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MOBILE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
IDENTITY = re.compile(r"(?<![\dA-Za-z])\d{17}[\dXx](?![\dA-Za-z])")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

#: Anything ending in one of these is treated as a live domain reference.
LIVE_TLDS = (".com", ".cn", ".net", ".org", ".io", ".co")
#: Reserved by RFC 2606 / RFC 6761 for documentation, so they cannot be real.
SAFE_SUFFIXES = (".invalid", ".example", ".test", ".localhost")

#: Names the suite is allowed to use; every one of them is invented.
ALLOWED_ENTITIES = (
    "示例一号会所", "示例二号会所", "示例三号会所",
    "示例甲科技有限公司", "示例乙商贸有限公司", "示例丙文化有限公司",
    "示例丁供应链有限公司", "示例戊科技有限公司",
)


def scan_text(text: str) -> list[str]:
    problems: list[str] = []
    if MOBILE.search(text):
        problems.append("mobile_number")
    if IDENTITY.search(text):
        problems.append("identity_number")
    for match in EMAIL.finditer(text):
        domain = match.group(0).split("@", 1)[1].lower()
        if not domain.endswith(SAFE_SUFFIXES) and domain.endswith(LIVE_TLDS):
            problems.append("live_domain:" + domain)
    return problems


def scan_cases(cases_dir: Path) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for path in sorted(cases_dir.glob("*.jsonl")):
        with path.open(encoding="utf-8") as handle:
            for lineno, raw in enumerate(handle, start=1):
                if not raw.strip():
                    continue
                row = json.loads(raw)
                blob = json.dumps(row, ensure_ascii=False)
                for problem in scan_text(blob):
                    findings.append({
                        "file": path.name,
                        "line": str(lineno),
                        "case_id": row.get("id", "?"),
                        "problem": problem,
                    })
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="assert_no_real_entities")
    parser.add_argument("--cases", default="evals/plan/cases")
    args = parser.parse_args(argv)

    findings = scan_cases(Path(args.cases))
    if findings:
        for finding in findings:
            print(json.dumps(finding, ensure_ascii=False), file=sys.stderr)
        print("FAILED: " + str(len(findings)) + " suspect entity", file=sys.stderr)
        return 1
    print("OK: no phone number, identity number or live domain in the case files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
