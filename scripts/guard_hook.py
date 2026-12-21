#!/usr/bin/env python3
"""Claude Code PreToolUse hook (Write|Edit|MultiEdit). Exit 2 = block, message on stderr.
- wiki/ is writable only when WIKI_MAINTAINER=1.
- an existing raw/ file is never writable (immutable).
- anything outside $WIKI_ROOT is untouched."""
import json
import os
import sys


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
    if rel.startswith("raw" + os.sep) and os.path.exists(path):
        return 2, f"BLOCKED: {rel} is in raw/, which is immutable. Create a NEW file in raw/ instead."
    if rel.startswith("wiki" + os.sep) and env.get("WIKI_MAINTAINER") != "1":
        return 2, (f"BLOCKED: {rel} is curated wiki content; agents may not edit it. "
                   "Write your proposed change as a new file in _inbox/ "
                   "(see templates/inbox-entry.md), citing evidence in raw/.")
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
