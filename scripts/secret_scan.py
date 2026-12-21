#!/usr/bin/env python3
"""Regex scan for secrets. `secret_scan.py FILE...`, `--staged` (git index) or `--all` (tracked files); the last two cover raw/ _inbox/ wiki/ only.
Escape hatch for a false positive: put `secret-scan: allow` on the same line."""
import re
import subprocess
import sys

KEY = r"[A-Za-z_-]*(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key)[A-Za-z_-]*"
PATTERNS = {
    "aws-key": r"\bAKIA[0-9A-Z]{16}\b",
    "private-key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "token": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}|sk[-_][A-Za-z0-9_-]{20,}|glpat-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35})",
    "jwt": r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.",
    "bearer": r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{20,}",
    "url-credentials": r"://[^/\s:@]+:[^/\s@]+@",
}
# `<key-ish name> = value`; placeholders ($VAR, <x>, [x], {x}) and prose words are skipped
ASSIGN = re.compile(r"(?i)" + KEY + r"[\"']?\s*[:=]\s*(?:\"([^\"]{6,})\"|'([^']{6,})'|([^\s\"'<>\[\]{}$,;)][^\s\"',;)]{5,}))")
PROSE = {"required", "optional", "redacted", "none", "null", "true", "false", "string", "secret", "password", "token", "empty", "hidden"}
PREFIXES = ("raw/", "_inbox/", "wiki/")


def assigned_secret(line):
    for m in ASSIGN.finditer(line):
        v = next(g for g in m.groups() if g)
        if v.lower() in PROSE or v[0] in "<[{$" or "redacted" in v.lower():
            continue
        quoted = m.group(1) or m.group(2)
        if quoted or re.search(r"[\d!@#$%^&*]", v) or (len(v) >= 8 and re.fullmatch(r"[A-Za-z_-]+", v)):
            return True
    return False


def scan(text):
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if "secret-scan: allow" in line:
            continue
        hits += [(n, name) for name, rx in PATTERNS.items() if re.search(rx, line)]
        if assigned_secret(line):
            hits.append((n, "assigned-secret"))
    return hits


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, check=True).stdout


def names(*a):
    return [x.decode("utf-8", "replace") for x in git(*a, "-z").split(b"\0") if x]


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--staged"]:
        files = {f: git("show", f":{f}") for f in names("diff", "--cached", "--name-only", "--diff-filter=AM") if f.startswith(PREFIXES)}
    elif args == ["--all"]:  # periodic full scan of everything tracked under raw/ _inbox/ wiki/
        files = {f: open(f, "rb").read() for f in names("ls-files") if f.startswith(PREFIXES)}
    else:
        files = {f: open(f, "rb").read() for f in args}
    bad = [(f, n, k) for f, t in files.items() for n, k in scan(t.decode("utf-8", "replace"))]
    for f, n, k in bad:
        print(f"SECRET? {f}:{n} ({k}); redact it, or add 'secret-scan: allow' to the line if it is a false positive")
    sys.exit(1 if bad else 0)
