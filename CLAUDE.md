# team-wiki: operating manual

A team knowledge base about **undocumented internal systems**, read and written by humans and AI agents.
Wrong-but-plausible claims are the main risk, so: every claim traces to evidence (`raw/`), and nothing becomes
"truth" (`wiki/`) without human review. Examples here use a fictional system, `acme-scheduler`.

## Layout
| Path | What | Who writes it |
|---|---|---|
| `raw/YYYY/MM/<ts>-<author>-<slug>.md` | Immutable evidence: command output, session excerpts, pasted docs | anyone, new files only |
| `_inbox/<ts>-<author>-<slug>.md` | Proposed changes to the wiki, one file each | anyone, new files only |
| `wiki/` | Curated truth: `GLOSSARY.md`, `index.md`, `log.md`, `systems/`, `concepts/`, `howto/` | **humans via wiki-review only** |
| `templates/` | `raw.md`, `inbox-entry.md`, `page.md` | maintainers |
| `skills/` | wiki-query, wiki-capture, wiki-ingest, wiki-review, wiki-lint | maintainers |

`<ts>` = `date -u +%Y%m%dT%H%M%SZ`. `<author>` = `$WIKI_AUTHOR`, else your agent name (e.g. `claude-nightly`), else the human's short name. Lowercase, `a-z0-9-` only. If `WIKI_AUTHOR` is unset use `agent`. If the file name already exists (same second), change the slug; never overwrite.

## Rules (you, the agent, must follow these)
1. **Read before acting.** Before anything internal, read `wiki/GLOSSARY.md` and `grep -ri <term> wiki/`. If a term is unknown, say so. Never guess what an internal term means.
2. **Write only new files in `raw/` and `_inbox/`.** Never edit anything in `wiki/` (or `scripts/`, `hooks/`, `skills/`, `templates/`, top-level docs) unless you are running wiki-review *with a human present*. Never edit or delete an existing `raw/` file. You may fix your own pending `_inbox/` entry from this session, never anyone else's. A hook enforces this; if it blocks you, do not work around it.
3. **Every claim traces to a `raw/` file.** Prefer observed evidence (real command output) over recollection. If you only remember or infer something, say so with `confidence: inferred`.
4. **`draft` pages are hints, not facts.** When you rely on a page, say which one and whether it is `draft` or `verified`.
5. **No secrets, no personal data.** Never write credentials, tokens, keys, passwords, hostnames that embed secrets, or personal data. Redact (`<redacted>`) *before* saving to `raw/`. Set `redacted: true` only if you actually checked.
6. **One file per contribution.** Never append to a shared file (the only exception is `wiki/log.md` during review). This is what prevents merge conflicts.

## Frontmatter (strict; `scripts/lint.py` enforces it)
Only `key: value` and `key: [a, b]` are supported (no nesting, no multi-line values, no quotes: `redacted: "true"` is rejected).

**wiki pages** (`wiki/{systems,concepts,howto}/*.md`):
```
status: draft|verified      sources: [raw/2026/12/<file>.md]     last_verified: YYYY-MM-DD
owner_team: <team>          aliases: [alt-name, ...]             # [] if none
verified_by: <reviewer>     # required when status is verified
```
**inbox entries**:
```
type: new-page|update|glossary|question|contradiction
target: wiki/...            # file this would change/create (questions: wiki/GLOSSARY.md)
sources: [raw/...]          # required, must exist
author: <human or agent-name>
confidence: observed|told|inferred
```
`observed` = you saw it in output you saved to raw/. `observed`/`told` entries must quote the evidence as `> ` lines **verbatim** from a cited raw file; lint checks the quote is really there. `told` = a person said it (name them in the raw file). `inferred` = you concluded it; review rejects these by default.

**raw files**: `author`, `captured` (YYYY-MM-DD), `kind` (command-output|session-excerpt|document), `redacted: true`.

Link pages with `[[page-name]]` (file name without `.md`, or an alias). `[[page#heading]]` is fine.

## Workflows
- **Answer a question** → skill `wiki-query`: GLOSSARY → index → grep → cite pages → or say "not in wiki".
- **End of a session** → skill `wiki-capture`: save evidence to `raw/`, draft inbox entries, record unknown terms as `type: question`.
- **Someone hands you a doc/output** → skill `wiki-ingest`: redact, save to `raw/`, draft inbox entries.
- **Maintainer, human present** → skill `wiki-review` with `WIKI_MAINTAINER=1`: one inbox entry at a time: show the diff, ask approve/edit/reject, merge into `wiki/`, update GLOSSARY, run `scripts/build_index.py`, append to `wiki/log.md`, delete the inbox file.
- **Housekeeping** → skill `wiki-lint`: run `scripts/lint.py`, propose fixes as inbox entries.

## Inbox entry body convention
```
## Proposed change     <- exact text to add/replace, and where (heading)
## Evidence            <- quote the relevant lines from the raw/ file, with its path
```

## Conventions for wiki pages
- Page = `# Title`, then a one-line summary paragraph (it appears in the index), then sections. Claims are short, one per bullet, each followed by a source like `([raw](../../raw/2026/12/<file>.md))` or the file name.
- Glossary line format: `- **term**: 1-2 line definition → [[page]]` (see `wiki/GLOSSARY.md`). Every entry must link to an existing page.
- Contradictions: never silently overwrite. File a `type: contradiction` entry citing both sources.

## For humans
`scripts/install.sh` wires skills, the guard hook and the pre-commit hook. Run Claude as `WIKI_MAINTAINER=1 claude` only when reviewing. See `README.md`.
