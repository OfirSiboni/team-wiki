---
name: wiki-lint
description: Run the wiki linter and turn findings (stale pages, orphans, broken links, gaps, contradictions) into inbox entries. Does not edit wiki/.
---

Wiki root: `$WIKI_ROOT`. Write only new `_inbox/` and `raw/` files.

1. `python3 $WIKI_ROOT/scripts/lint.py`. Errors in `raw/` or `_inbox/` files you own: fix by creating a corrected NEW file (raw is immutable; you may fix your own pending inbox entry, never anyone else's).
2. For each finding in `wiki/` (you cannot edit it), draft an inbox entry:
   - stale `last_verified` → `type: update`, target the page, proposal "re-verify"; attach fresh evidence in `raw/` if you can obtain it (e.g. rerun the documented command and save the output).
   - orphan / glossary gap → `type: update` or `glossary` proposing the link or term.
3. Read-through for contradictions between pages, claims without a source, and terms used but missing from GLOSSARY. Report each as `type: contradiction` or `type: question`, citing evidence for both sides.
4. List what you filed. Don't invent evidence: no evidence, file a `question`.
