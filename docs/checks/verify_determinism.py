"""Recompute the report hashes and compare them with the recorded table.

    python docs/checks/verify_determinism.py

It runs each mock policy twice, hashes the two reports, and checks that they are
byte-identical and that the hash matches the line recorded in determinism.log.
Nobody has to trust a hash pasted into a document: run this and it recomputes.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORDED = ROOT / "docs" / "checks" / "determinism.log"
POLICIES = ("oracle", "baseline")


def run_once(policy: str) -> str:
    out = Path(tempfile.mkdtemp()) / "report.md"
    proc = subprocess.run(
        [sys.executable, "-m", "evals.plan.runner", "--mode", "mock",
         "--mock-policy", policy, "--report", str(out)],
        cwd=ROOT, capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise SystemExit(policy + ": runner exited " + str(proc.returncode)
                         + "\n" + proc.stderr)
    return hashlib.sha256(out.read_bytes()).hexdigest()


def recorded() -> dict[str, str]:
    table: dict[str, str] = {}
    if not RECORDED.exists():
        return table
    for line in RECORDED.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] == "True":
            table[parts[0]] = parts[2]
    return table


def main() -> int:
    table = recorded()
    print("recorded_entries=%d" % len(table))
    ok = True
    for policy in POLICIES:
        first = run_once(policy)
        second = run_once(policy)
        same = first == second
        match = table.get(policy) == first
        print("  %-9s twice_identical=%-5s matches_log=%-5s sha256=%s"
              % (policy, same, match, first[:16]))
        ok = ok and same and match
    print("-> %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())