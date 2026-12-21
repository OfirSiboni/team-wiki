---
name: wiki-review
description: HUMAN-RUN maintainer flow. Walk _inbox/ one entry at a time, show the proposed diff, ask approve/edit/reject, merge into wiki/, update GLOSSARY, index and log.
---

**Requires a human present and `WIKI_MAINTAINER=1`** (they launched `WIKI_MAINTAINER=1 claude`). If `echo $WIKI_MAINTAINER` is not `1`, or no human is answering, stop and say so. Never run this headless.

For each file in `$WIKI_ROOT/_inbox/` (oldest first), one at a time:
1. Show: summary, `type`, `target`, `author`, `confidence`, and the **cited raw file** (read it; confirm the quoted evidence is really there and says what the entry claims).
1a. Read the cited raw file's `## Questions for reviewer` section, if any. Skip questions already answered in `wiki/log.md` (`answered | <raw path>#Qn`). Ask the human each open question *before* the approve/edit/reject decision, showing the guess. Record each answer with one log line: `- YYYY-MM-DD | answered | <raw path>#Qn | reviewer: <name> | <answer in one line>`. If an answer changes the evidence (value is local-only, or global and was wrongly generalized), do not merge; offer to save a corrected new raw file and re-point the entry at it.
1b. If the raw file's `author` equals the entry's `author`, the evidence is self-attested: tell the human, and for important claims offer to re-run the command and save fresh output as a new raw file.
1c. Check the raw file and the proposed text for leaks: local-only paths/hosts (category 1) or site-specific values left unredacted (category 2). If found, do not merge; ask the human whether to reject or have the text generalized (raw files are immutable, so a fixed copy goes in as a new raw file).
2. `confidence: inferred` → recommend **reject** by default. Only continue if the human explicitly insists.
3. Show the exact diff the merge would make to the target (use `diff -u` against a temp copy; don't write yet). New page: use `templates/page.md`, `status: draft` unless the human says the evidence justifies `verified`.
4. Ask: **approve / edit / reject**. Never batch; never decide for the human.
   - approve → apply to `wiki/`. Set `status: verified`, `last_verified` (today) and `verified_by` (the human's name) only if the human confirms it was verified against the evidence; keep `sources:` listing the raw files.
   - edit → apply the human's wording, then show the diff again.
   - reject → change nothing in `wiki/`.
5. After an approve: update `wiki/GLOSSARY.md` for new/changed terms (every entry links to a page), add `[[links]]` so no page is an orphan, run `python3 scripts/build_index.py`, append one line to `wiki/log.md`: `- YYYY-MM-DD | <type> | <target> | reviewer: <name> | sources: <raw paths>` (rejections: `rejected | <target> | reviewer | reason`).
6. Delete the inbox file (approved or rejected). Raw files are never deleted.
7. At the end: `python3 scripts/lint.py`, fix errors, then summarize; remind the human to commit.
