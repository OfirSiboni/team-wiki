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
5. **No secrets, no personal data.** Never write credentials, tokens, keys, passwords, hostnames that embed secrets, or personal data. Redact (`<redacted>`) *before* saving to `raw/`. Set `redacted: true` only if you actually checked. Classify every path, host, URL and config value first (next section).
6. **One file per contribution.** Never append to a shared file (the only exception is `wiki/log.md` during review). This is what prevents merge conflicts.
7. **Offer to ship what you wrote.** After you create any new `raw/` or `_inbox/` file, list the new files and **ask the user** whether to commit, pull and push them (per the team's git workflow). Do it only on a yes; never push on your own. Typical: `git add raw _inbox && git commit -m "wiki: <slug>" && git pull --rebase && git push`. Remind them to skim the files for secrets and local-only paths first. Headless runs: don't ask, leave the files uncommitted unless your task says otherwise.

## What is worth capturing (significance bar, grouping, cap)
The wiki exists so that the next teammate or agent **works better**, not to record everything we know. Capture a candidate only if it passes this test: *would a new teammate, or an agent starting fresh tomorrow, act differently or avoid a mistake because of it?* Good candidates: how something actually works when that is non-obvious, gotchas and failure modes (with the fix), the correct command or procedure, what a term means, where something lives, a constraint or decision and its reason.
Skip: trivia; one-off state (today's queue counts, a transient error); anything obvious from `--help` or the code in front of you; things already in the wiki; session-specific detail.

- **Group by target page.** One inbox entry per target page; put several related facts as bullets under its "Proposed change". Never one entry per fact.
- **Cap: at most 7 inbox entries per session (or per ingest run).** If you have more candidates, file the 7 most useful and list the rest as one-line bullets in your chat summary, so the user can ask for any of them. Do not save `raw/` evidence for candidates you drop.
- Run the **teammate test** (see `wiki-capture`) before writing anything.

## Paths, hosts and config: classify before you write
Raw evidence is saved verbatim *except* for what follows. Put every path, IP, hostname, URL, username, key and config value into exactly one category:

1. **Local-only**: belongs to one person's own tooling or environment (a personal VM's IP, your venv path, `/home/<you>/...`, your editor or shell config, your scratch dirs). **Leave it out entirely**: not in `raw/`, `_inbox/` or `wiki/`. If it sits inside command output you must save, replace that part with `<local>` (or drop the line).
2. **Single installation of a system**: true for one deployment, not for the system in general (a custom install directory, this site's hostname, an API key, a license or account id). **Redact and generalize**: say what it *is*, not what it was. `/srv/acme-prod-3/` becomes `<install-dir>`; a real key becomes `<generate an API key>`; the site's host becomes `<scheduler-host>`. Keep the placeholder name consistent within a file.
3. **Global**: the same on every installation, or part of the platform (`/etc/passwd`, the vendor's default `/opt/acme/bin`, documented ports, public or standard URLs, default config keys and values). **Keep verbatim**; this is the useful evidence.

Rules of thumb: if a stranger running the same product would see the same string, it's global. If it changes per site, it's category 2. If it only exists because of how *you* work, it's category 1. A default value in a vendor doc is global; the value someone configured is category 2.

**If you cannot tell which category, ask the user**, naming the exact string and the two categories you are torn between. Do not guess and do not save it in the meantime. When no human can answer (headless run): treat it as category 2: replace it with a descriptive placeholder (`<install-dir>`, `<scheduler-host>`) and add a question for the reviewer at the end of the same raw file (next section). Never put the original string in the question.

## Questions for the reviewer (last section of a raw file)
Whenever you are unsure and no human can answer now (path/host/config classification, "is this value the default or site-specific?", "is this claim safe to share?"), end the raw file with:
```
## Questions for reviewer
- Q1: <what you are unsure about, naming the placeholder or line, never the original string>. My guess: <category/answer>.
```
Number questions `Q1`, `Q2`, ...; keep this the **last** section; omit it when you have no questions. If a human is present, ask them instead and do not add a question. Raw files are immutable, so answers are never written into them: wiki-review asks them when it reviews entries that cite the file, and records each answer in `wiki/log.md`. An answer that changes the evidence (e.g. a value turns out to be global) leads to a *new* raw file with the corrected text.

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
