"""Ship gate: no credential shape and no local absolute path in any tracked file.

    python docs/checks/verify_no_secrets.py

Scans every file under the repository root (skipping .git and caches) for token
prefixes, private-key headers and machine-local paths, and exits 1 on the first hit.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "node_modules"}
SKIP_SUFFIXES = {".pyc", ".png", ".jpg", ".webp", ".gif", ".zip"}
#: This file lists the prefixes it looks for, so it would always match itself.
SKIP_NAMES = {"verify_no_secrets.py"}

PATTERNS = {
    "token_prefix": re.compile(r"\b(?:cph_|gho_|ghp_|ghu_|ghs_|github_pat_|sk-[A-Za-z0-9]{16})"),
    "aws_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "local_abs_path": re.compile(r"[A-Za-z]:[\\/](?:AI|Users|deepseek)[\\/]"),
    "basic_auth_url": re.compile(r"https?://[^/\s:@]+:[^/\s@]+@"),
}


def iter_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.name in SKIP_NAMES:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        files.append(path)
    return sorted(files)


def scan(root: Path = ROOT) -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    for path in iter_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for name, pattern in PATTERNS.items():
            for match in pattern.finditer(text):
                line = text.count(chr(10), 0, match.start()) + 1
                hits.append({
                    "file": str(path.relative_to(root)).replace(chr(92), "/"),
                    "line": str(line),
                    "pattern": name,
                })
    return hits


def main() -> int:
    hits = scan()
    files = iter_files(ROOT)
    print("scanned_files=%d" % len(files))
    print("patterns=%s" % ",".join(sorted(PATTERNS)))
    if hits:
        for hit in hits:
            print("HIT %(file)s:%(line)s %(pattern)s" % hit)
        print("FAILED: %d hit(s)" % len(hits))
        return 1
    print("OK: 0 hits")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
