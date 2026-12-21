#!/usr/bin/env python3
"""Claude Code PreToolUse hook (Write|Edit|MultiEdit|NotebookEdit). Exit 2 = block, message on stderr.
- an existing raw/ file is never writable (immutable), even for maintainers.
- wiki/, scripts/, hooks/, skills/, templates/ and the top-level docs are writable only when WIKI_MAINTAINER=1.
- an existing _inbox/ file may only be edited by its own author (frontmatter author == $WIKI_AUTHOR), unless maintainer.
- anything outside $WIKI_ROOT is untouched."""
import json
import os
import re
import sys

PROTECTED = {"wiki", "scripts", "hooks", "skills", "templates", "CLAUDE.md", "AGENTS.md", "README.md"}


def check(payload, env):
    """Return (exit_code, message)."""
    root = os.path.realpath(env.get("WIKI_ROOT") or os.path.join(os.path.dirname(__file__), ".."))
    ti = payload.get("tool_input") or {}
    path = ti.get("file_path") or ti.get("notebook_path")
    if not path:
        return 0, ""
    path = os.path.realpath(os.path.join(payload.get("cwd") or os.getcwd(), path))
    if path != root and not path.startswith(root + os.sep):
        return 0, ""
    rel = os.path.relpath(path, root)
    top, maint = rel.split(os.sep)[0], env.get("WIKI_MAINTAINER") == "1"
    if top == "raw" and os.path.exists(path):
        return 2, f"BLOCKED: {rel} is in raw/, which is immutable. Create a NEW file in raw/ instead."
    if top in PROTECTED and not maint:
        return 2, (f"BLOCKED: {rel} is curated/maintained content; agents may not edit it. "
                   "Write your proposed change as a new file in _inbox/ "
                   "(see templates/inbox-entry.md), citing evidence in raw/.")
    if top == "_inbox" and os.path.isfile(path) and not maint:
        m = re.search(r"^author:\s*(.+?)\s*$", open(path, encoding="utf-8", errors="replace").read(), re.M)
        if env.get("WIKI_AUTHOR") and (not m or m.group(1) != env["WIKI_AUTHOR"]):
            return 2, f"BLOCKED: {rel} belongs to another author. Create your own _inbox/ file instead."
    return 0, ""


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        sys.exit(0)  # not hook JSON; don't break the tool call
    code, msg = check(payload, os.environ)
    if msg:
        print(msg, file=sys.stderr)
    sys.exit(code)
