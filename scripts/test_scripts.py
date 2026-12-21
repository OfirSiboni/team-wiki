#!/usr/bin/env python3
"""Self-check for lint / secret_scan / guard_hook. Run: python3 scripts/test_scripts.py"""
import datetime
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import guard_hook
import lint
import secret_scan

R = lint.ROOT

# --- lint: demo repo is clean; frontmatter parser
errs, warns = lint.lint(R)
assert errs == [], errs
assert any("inferred" in w for w in warns), "demo should warn about the inferred entry"
fm, body = lint.parse("---\na: x\nb: [p, q]\n---\nhi\n")
assert fm == {"a": "x", "b": ["p", "q"]} and body == "hi\n"

def broken(edit, today=None):
    """Copy the demo, apply edit(tmp), return lint errors."""
    t = Path(tempfile.mkdtemp())
    try:
        for d in ("wiki", "raw", "_inbox"):
            shutil.copytree(R / d, t / d)
        edit(t)
        return lint.lint(t, today=today)[0]
    finally:
        shutil.rmtree(t)


def rep(rel, a, b):
    def f(t):
        p = t / rel
        assert a in p.read_text(), (rel, a)
        p.write_text(p.read_text().replace(a, b, 1))
    return f

SYS = "wiki/systems/acme-scheduler.md"
INB = "_inbox/20261215T091000Z-claude-nightly-lease-heartbeat.md"
cases = {
    "broken link": (rep(SYS, "[[job-lease]]", "[[nope]]"), "broken link"),
    "bad anchor": (rep(SYS, "[[job-lease]]", "[[job-lease#nope]]"), "no heading"),
    "missing source": (rep(SYS, "sources: [raw/2026/12/", "sources: [raw/2026/12/x-"), "source not found"),
    "source traversal": (rep(SYS, "sources: [raw/2026/12/", "sources: [raw/../README.md, raw/2026/12/"), "source not found"),
    "verified w/o reviewer": (rep(SYS, "verified_by: dana\n", ""), "verified_by"),
    "future date": (rep(SYS, "2026-12-12", "2999-01-01"), "future"),
    "alias collision": (rep("wiki/concepts/job-lease.md", "aliases: [lease]", "aliases: [scheduler]"), "alias"),
    "quoted bool": (rep("raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md", "redacted: true", 'redacted: "true"'), "redacted"),
    "stray wiki file": (lambda t: (t / "wiki/random.md").write_text("---\nstatus: verified\n---\n"), "unexpected file"),
    "stray raw file": (lambda t: (t / "raw/2026/12/x.txt").write_text("x"), ".md files only"),
    "inbox target escape": (rep(INB, "target: wiki/", "target: wiki/../scripts/"), "inside wiki/"),
    "fabricated quote": (rep(INB, "> lease renewed", "> lease NEVER renewed"), "verbatim"),
    "observed w/o quote": (rep(INB, "> lease renewed", "lease renewed"), "must quote"),
}
for name, (edit, want) in cases.items():
    errs = broken(edit)
    assert any(want in e for e in errs), (name, errs)
assert any("days old" in w for w in lint.lint(R, today=datetime.date(2027, 6, 1))[1])
assert any("GLOSSARY" in e for e in broken(lambda t: (t / "wiki/GLOSSARY.md").write_text("- **x**: no link\n")))

# --- secret_scan (fake secrets assembled at runtime so this file stays clean)
assert secret_scan.scan("key = AKIA" + "ABCDEFGHIJKLMNOP")
assert secret_scan.scan("-----BEGIN RSA PRIV" + "ATE KEY-----")
assert secret_scan.scan("password: hunter" + "2!x")
assert secret_scan.scan("db: postgres://u:pw" + "@host/x")
for bad in ("DB_PASSWORD=s3cretvalue", "client_secret: abcdefghij", "aws_secret_access_key=wJalrXUtnFEMI", "password = \"correct horse battery\"",
            "password: abcdefgh", '"api_key": "abcd-efgh-ijkl"', "x-api-key: abcdefghijklmnop",
            "Authorization: Bearer " + "a" * 24, "sk_live_" + "a1" * 12, "glpat-" + "a1" * 12):
    assert secret_scan.scan(bad), bad
for ok in ("password: <redacted>", "token: $API_TOKEN", "the token is required", "secret: REDACTED", "api_key: [REDACTED]"):
    assert not secret_scan.scan(ok), ok
assert not secret_scan.scan("password: <redacted>")
assert not secret_scan.scan("password: required")
assert not secret_scan.scan("token = abc123xyz  # secret-scan: allow")

# --- guard_hook
root = tempfile.mkdtemp()
os.makedirs(f"{root}/wiki"), os.makedirs(f"{root}/raw")
open(f"{root}/raw/old.md", "w").close()
os.symlink(f"{root}/wiki", f"{root}/raw/sneaky")
env = {"WIKI_ROOT": root}
w = lambda p, e=env: guard_hook.check({"tool_input": {"file_path": p}}, e)[0]
assert w(f"{root}/wiki/a.md") == 2
assert w(f"{root}/wiki/../wiki/a.md") == 2
assert w(f"{root}/raw/sneaky/a.md") == 2          # symlink into wiki
assert w(f"{root}/wiki/a.md", {**env, "WIKI_MAINTAINER": "1"}) == 0
assert w(f"{root}/raw/old.md", {**env, "WIKI_MAINTAINER": "1"}) == 2   # raw immutable even for maintainers
assert w(f"{root}/scripts/guard_hook.py") == 2 and w(f"{root}/CLAUDE.md") == 2
assert guard_hook.check({"tool_input": {"notebook_path": f"{root}/wiki/n.ipynb"}}, env)[0] == 2
os.makedirs(f"{root}/_inbox")
open(f"{root}/_inbox/mine.md", "w").write("---\nauthor: bot-a\n---\n")
assert w(f"{root}/_inbox/mine.md", {**env, "WIKI_AUTHOR": "bot-a"}) == 0
assert w(f"{root}/_inbox/mine.md", {**env, "WIKI_AUTHOR": "bot-b"}) == 2
assert w(f"{root}/raw/new.md") == 0
assert w(f"{root}/_inbox/x.md") == 0
assert w("/etc/hosts") == 0
assert guard_hook.check({"tool_input": {}}, env)[0] == 0
shutil.rmtree(root)

# --- pre-commit: wiki/ gate, in a throwaway git repo
g = Path(tempfile.mkdtemp())
shutil.copytree(R, g / "r", ignore=shutil.ignore_patterns(".git", "__pycache__"))
sh = lambda *c, **e: subprocess.run(c, cwd=g / "r", env={**os.environ, **e}, capture_output=True, text=True)
sh("git", "init", "-q"), sh("git", "add", "-A")
(g / "r/wiki/log.md").write_text((g / "r/wiki/log.md").read_text() + "- x\n")
sh("git", "add", "wiki/log.md")
assert sh("bash", "hooks/pre-commit").returncode == 1
assert sh("bash", "hooks/pre-commit", WIKI_MAINTAINER="1").returncode == 0
shutil.rmtree(g)
print("all checks passed")
