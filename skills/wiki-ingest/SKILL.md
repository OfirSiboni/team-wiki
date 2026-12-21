---
name: wiki-ingest
description: Turn a dropped document, pasted text, or command output into a raw/ evidence file plus draft inbox entries.
---

Wiki root: `$WIKI_ROOT`. Write only new files in `raw/` and `_inbox/`.

1. Read the material. Redact secrets and personal data (`<redacted>`) and classify every path/host/URL/config value per "Paths, hosts and config" in `$WIKI_ROOT/CLAUDE.md` (local-only: leave out; single installation: generalize to a placeholder; global: keep; unsure: ask the user; if nobody can answer, generalize to a placeholder and add a `## Questions for reviewer` item at the end of the raw file (per CLAUDE.md; never include the original string)). Then save it as `raw/YYYY/MM/<ts>-<author>-<slug>.md` from `templates/raw.md`. Keep the content verbatim apart from redaction; large docs: keep the relevant sections, say what was cut in the Context line.
2. Apply the significance bar, grouping and cap from "What is worth capturing" in `$WIKI_ROOT/CLAUDE.md`: a document is not a reason to file everything in it. Keep only what would help a new teammate or agent work better; one entry per target page (max 7 per run); mention the rest in your summary.
3. Compare with the wiki (`GLOSSARY.md`, grep `wiki/`). For each kept target page, draft ONE inbox entry (facts as bullets) (`new-page`, `update`, `glossary`, or `contradiction`) per `templates/inbox-entry.md`, citing the raw file you just created. Unknown terms become `type: question` entries.
4. `confidence: observed` for what the document literally shows, `told` for second-hand statements. Do not add your own inferences.
5. Run `scripts/lint.py --fast` and `scripts/secret_scan.py` on the new files. List what you created, then ask the user whether to commit, pull and push (rule 7 in `$WIKI_ROOT/CLAUDE.md`); only on a yes, run `git add raw _inbox && git commit -m "wiki: <slug>" && git pull --rebase && git push` in `$WIKI_ROOT`. Headless: leave them uncommitted.
