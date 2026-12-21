#!/usr/bin/env python3
"""Regex scan for secrets. `secret_scan.py FILE...` or `--staged` (git index, raw/ _inbox/ wiki/ only).
Escape hatch for a false positive: put `secret-scan: allow` on the same line."""
import re
import subprocess
import sys

PATTERNS = {
    "aws-key": r"\bAKIA[0-9A-Z]{16}\b",
    "private-key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "token": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35})",
    "jwt": r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.",
    "url-credentials": r"://[^/\s:@]+:[^/\s@]+@",
    # value must contain a digit or symbol, so prose like "password: required" passes
    "assigned-secret": r"(?i)\b(?:password|passwd|pwd|secret|token|api[_-]?key)\b[\"']?\s*[:=]\s*[\"']?(?=[^\s\"'<>\[]*[\d!@#$%^&*])[^\s\"'<>\[]{6,}",
}
PREFIXES = ("raw/", "_inbox/", "wiki/")


def scan(text):
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if "secret-scan: allow" in line:
            continue
        hits += [(n, name) for name, rx in PATTERNS.items() if re.search(rx, line)]
    return hits


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--staged"]:
        names = git("diff", "--cached", "--name-only", "--diff-filter=AM").split("\n")
        files = {f: git("show", f":{f}") for f in names if f.startswith(PREFIXES)}
    else:
        files = {f: open(f, encoding="utf-8", errors="replace").read() for f in args}
    bad = [(f, n, k) for f, t in files.items() for n, k in scan(t)]
    for f, n, k in bad:
        print(f"SECRET? {f}:{n} ({k}); redact it, or add 'secret-scan: allow' to the line if it is a false positive")
    sys.exit(1 if bad else 0)
