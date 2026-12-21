---
name: wiki-capture
description: End-of-session capture. Find what was learned about internal systems that is not in the wiki, save the evidence to raw/, and draft inbox entries. Also records unknown terms as questions.
---

Wiki root: `$WIKI_ROOT`. You write ONLY new files in `raw/` and `_inbox/`. Never touch `wiki/`.

1. Ask yourself: *what did we learn this session about internal systems that is not in the wiki?* Check with `grep -ri` in `wiki/` first; skip what is already there and correct.
2. For each fact, save the **evidence** as a new file `raw/YYYY/MM/<ts>-<author>-<slug>.md` using `templates/raw.md`. Prefer verbatim command output over a summary. **Redact first**: secrets and personal data, and classify every path/host/URL/config value per "Paths, hosts and config" in `$WIKI_ROOT/CLAUDE.md` (local-only: leave out; single installation: generalize to a placeholder such as `<install-dir>` or `<generate an API key>`; global: keep verbatim; unsure: ask the user; if nobody can answer, generalize it to a placeholder and add a `## Questions for reviewer` item at the end of the raw file (per CLAUDE.md; never include the original string)). Only then set `redacted: true`. `<ts>` from `date -u +%Y%m%dT%H%M%SZ`; create `YYYY/MM/` if needed.
3. For each fact, draft `_inbox/<ts>-<author>-<slug>.md` from `templates/inbox-entry.md`: one claim-set per file, exact proposed text, quote the evidence. `confidence`: `observed` (it is in the raw output), `told` (a person said it; name them in the raw file), `inferred` (you concluded it; avoid, label honestly).
4. Terms you or the user did not understand that GLOSSARY lacks: write `type: question`, `target: wiki/GLOSSARY.md`, with the context in which the term appeared (as raw evidence). Do not invent a definition.
5. Anything that contradicts an existing page: `type: contradiction`, cite both the page and your evidence.
6. Run `python3 $WIKI_ROOT/scripts/lint.py --fast` and `python3 $WIKI_ROOT/scripts/secret_scan.py $(cd $WIKI_ROOT && git ls-files --others --exclude-standard raw _inbox)` (your new files); fix what they report. Observed/told entries need verbatim `> ` quotes from the raw file. List the files you created, then ask the user whether to commit, pull and push them (rule 7 in `$WIKI_ROOT/CLAUDE.md`); only on a yes, run `git add raw _inbox && git commit -m "wiki: <slug>" && git pull --rebase && git push` in `$WIKI_ROOT`. Headless: leave them uncommitted.
