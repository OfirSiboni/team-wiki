#!/usr/bin/env python3
"""Self-check for lint / secret_scan / guard_hook. Run: python3 scripts/test_scripts.py"""
import datetime
import os
import shutil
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

# --- lint: breakage is caught (on a temp copy)
tmp = Path(tempfile.mkdtemp())
try:
    for d in ("wiki", "raw", "_inbox"):
        shutil.copytree(R / d, tmp / d)
    page = tmp / "wiki/systems/acme-scheduler.md"
    page.write_text(page.read_text().replace("[[job-lease]]", "[[nope]]", 1)
                    .replace("sources: [raw/2026/12/", "sources: [raw/2026/12/x-", 1))
    errs, _ = lint.lint(tmp)
    assert any("broken link [[nope]]" in e for e in errs), errs
    assert any("source not found" in e for e in errs), errs
    _, warns = lint.lint(tmp, today=datetime.date(2027, 6, 1))
    assert any("days old" in w for w in warns), warns
    (tmp / "wiki/GLOSSARY.md").write_text("- **x**: no link\n")
    assert any("GLOSSARY" in e for e in lint.lint(tmp)[0])
finally:
    shutil.rmtree(tmp)

# --- secret_scan (fake secrets assembled at runtime so this file stays clean)
assert secret_scan.scan("key = AKIA" + "ABCDEFGHIJKLMNOP")
assert secret_scan.scan("-----BEGIN RSA PRIV" + "ATE KEY-----")
assert secret_scan.scan("password: hunter" + "2!x")
assert secret_scan.scan("db: postgres://u:pw" + "@host/x")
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
assert w(f"{root}/raw/new.md") == 0
assert w(f"{root}/_inbox/x.md") == 0
assert w("/etc/hosts") == 0
assert guard_hook.check({"tool_input": {}}, env)[0] == 0
shutil.rmtree(root)
print("all checks passed")
