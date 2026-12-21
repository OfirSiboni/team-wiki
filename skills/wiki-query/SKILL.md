---
name: wiki-query
description: Answer questions about internal systems from the team wiki, citing pages, and say "not in wiki" instead of guessing. Use before acting on or explaining any internal system, tool, or term.
---

Wiki root: `$WIKI_ROOT` (read `$WIKI_ROOT/CLAUDE.md` if you haven't this session).

1. Read `$WIKI_ROOT/wiki/GLOSSARY.md` and `$WIKI_ROOT/wiki/index.md`.
2. `grep -ril <term> $WIKI_ROOT/wiki/` for each key term and alias; read the matching pages.
3. Answer only from what the pages say. Cite each page you used and its `status`. A `draft` page is a hint: say "per draft page X (unverified)".
4. If the wiki doesn't cover it, say **"not in wiki"**. Do not fill the gap from memory or guesswork. Offer to run `wiki-capture` if you learn the answer during this session.
5. If a page looks wrong or two pages disagree, say so; propose a `type: contradiction` inbox entry (wiki-capture). Never edit `wiki/`.
