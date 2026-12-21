# team-wiki

A template knowledge base for **undocumented internal systems**, written to by people *and* AI agents (headless Claude Code runs and interactive sessions), with human review before anything counts as true.

```
raw/      immutable evidence (command output, excerpts, docs)      <- anyone adds new files
_inbox/   proposed changes, one file each                          <- anyone adds new files
wiki/     curated truth (glossary, systems, concepts, howto)       <- changed only by human review
```
Three design goals: **provenance** (every claim cites `raw/`), **review** (agents can't edit `wiki/`; a hook enforces it), **no merge conflicts** (every contribution is a new file). No network, no dependencies: bash + python3 stdlib.

The demo content is a fictional system, `acme-scheduler`. Browse `wiki/GLOSSARY.md`, `wiki/systems/acme-scheduler.md`, then `_inbox/` to see the flow. Replace the demo with your own (delete the `acme-*` files in `raw/`, `wiki/`, `_inbox/`, then `python3 scripts/build_index.py`).

## Install (per user, idempotent)
```bash
./scripts/install.sh              # --uninstall reverses it
```
It sets `WIKI_ROOT`, links `skills/*` into `~/.claude/skills/`, adds a marked block to `~/.claude/CLAUDE.md`, merges the guard hook into `~/.claude/settings.json` (backup first), and installs the git pre-commit hook.

## Daily use
- **Everyone:** use Claude normally. It reads the wiki before answering about internals. At the end of a session run `/wiki-capture`; it saves evidence and drafts inbox entries. Commit the new `raw/` + `_inbox/` files and push/PR them.
- **Headless agents:** set `WIKI_AUTHOR=<agent-name>` and tell them to follow `$WIKI_ROOT/CLAUDE.md`.
- **Maintainers:** `WIKI_MAINTAINER=1 claude`, then `/wiki-review`. Walks the inbox one entry at a time; you approve, edit or reject. Run `/wiki-lint` now and then.

## Contribution rules
1. New files only, in `raw/` and `_inbox/`. Never edit `wiki/` or existing `raw/` files.
2. Cite evidence. Observed output beats recollection; `inferred` claims are rejected by default.
3. Redact secrets and personal data *before* saving. Pre-commit runs a secret scan, but it is a net, not a guarantee.
4. Don't append to shared files.

## Checks
```bash
python3 scripts/test_scripts.py   # self-test
python3 scripts/lint.py           # --fast is what pre-commit runs
python3 scripts/build_index.py
```

## Known limits
The guard hook covers the Write/Edit/MultiEdit tools only. A shell redirect (`echo >> wiki/x.md`) bypasses it. Backstops: the pre-commit hook (secrets, lint, raw immutability) and human review of every merge. Treat pull-request review as the real gate.
