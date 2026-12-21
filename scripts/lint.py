#!/usr/bin/env python3
"""Lint the wiki. Errors -> exit 1; warnings don't. --fast skips staleness/orphan checks."""
import datetime
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STALE_DAYS = 90
PAGE_DIRS = ("systems", "concepts", "howto")
SPECIAL = {"GLOSSARY", "index", "log"}
STATUS = {"draft", "verified"}
TYPES = {"new-page", "update", "glossary", "question", "contradiction"}
CONF = {"observed", "told", "inferred"}
FNAME = re.compile(r"^(\d{4})(\d{2})\d{2}T\d{6}Z-[a-z0-9][a-z0-9-]*\.md$")
LINK = re.compile(r"\[\[([^\]]+)\]\]")


def parse(text):
    """Strict YAML subset: `key: scalar` and `key: [a, b]`. Returns (dict, body)."""
    m = re.match(r"---\n(.*?)\n---\n?(.*)\Z", text, re.S)
    if not m:
        raise ValueError("missing or unterminated frontmatter")
    fm = {}
    for ln in m.group(1).split("\n"):
        if not ln.strip():
            continue
        k, sep, v = ln.partition(":")
        if not sep or not re.fullmatch(r"[a-z_]+", k):
            raise ValueError(f"unsupported frontmatter line: {ln!r}")
        v = v.strip()
        if v.startswith("["):
            if not v.endswith("]"):
                raise ValueError(f"unterminated list: {ln!r}")
            fm[k] = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        else:
            fm[k] = v.strip("'\"")
    return fm, m.group(2)


def read(path, errs, rel):
    try:
        return parse(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:
        errs.append(f"{rel}: {e}")
        return None


def check_sources(root, fm, rel, errs):
    src = fm.get("sources")
    if not isinstance(src, list) or not src:
        errs.append(f"{rel}: sources must be a non-empty list of raw/ paths")
        return
    for s in src:
        if not s.startswith("raw/") or not (root / s).is_file():
            errs.append(f"{rel}: source not found: {s}")


def lint(root=ROOT, fast=False, today=None):
    root, today = Path(root), today or datetime.date.today()
    errs, warns = [], []
    wiki = root / "wiki"
    rp = lambda p: p.relative_to(root).as_posix()

    for f in ("GLOSSARY.md", "index.md", "log.md"):
        if not (wiki / f).is_file():
            errs.append(f"wiki/{f}: missing")

    # --- wiki pages
    pages, names, bodies = {}, {}, {}  # stem -> path / names: stem|alias(lower) -> stem
    for d in PAGE_DIRS:
        for p in sorted((wiki / d).glob("*.md")):
            r = rp(p)
            got = read(p, errs, r)
            if not got:
                continue
            fm, body = got
            if p.stem in pages:
                errs.append(f"{r}: duplicate page name '{p.stem}'")
            pages[p.stem] = p
            bodies[p.stem] = body
            names[p.stem.lower()] = p.stem
            if fm.get("status") not in STATUS:
                errs.append(f"{r}: status must be one of {sorted(STATUS)}")
            if not fm.get("owner_team"):
                errs.append(f"{r}: owner_team required")
            if not isinstance(fm.get("aliases"), list):
                errs.append(f"{r}: aliases must be a list (may be empty: [])")
            else:
                for a in fm["aliases"]:
                    names[a.lower()] = p.stem
            check_sources(root, fm, r, errs)
            try:
                lv = datetime.date.fromisoformat(fm.get("last_verified", ""))
                if not fast and (today - lv).days > STALE_DAYS:
                    warns.append(f"{r}: last_verified {lv} is over {STALE_DAYS} days old")
            except ValueError:
                errs.append(f"{r}: last_verified must be YYYY-MM-DD")

    # --- links + orphans
    inbound = {s: 0 for s in pages}
    gloss = wiki / "GLOSSARY.md"
    sources = {s: bodies[s] for s in pages}
    for f in ("GLOSSARY", "index", "log"):
        if (wiki / f"{f}.md").is_file():
            sources[f] = (wiki / f"{f}.md").read_text(encoding="utf-8")
    for src, text in sources.items():
        for tgt in LINK.findall(text):
            t = tgt.split("#")[0].split("|")[0].strip()
            stem = names.get(t.lower())
            if stem is None and t not in SPECIAL:
                errs.append(f"{src}: broken link [[{tgt}]]")
            elif stem and src not in ("index", "log") and stem != src:
                inbound[stem] += 1
    if not fast:
        for s, n in inbound.items():
            if n == 0:
                warns.append(f"{rp(pages[s])}: orphan (nothing links to it)")

    # --- glossary: every entry needs a link that resolves to a page
    if gloss.is_file():
        for i, ln in enumerate(gloss.read_text(encoding="utf-8").splitlines(), 1):
            if ln.startswith("- **"):
                links = [x.split("#")[0].strip().lower() for x in LINK.findall(ln)]
                if not links or not all(names.get(x) for x in links):
                    errs.append(f"wiki/GLOSSARY.md:{i}: entry has no link to an existing page")

    # --- inbox
    for p in sorted((root / "_inbox").glob("*.md")):
        r = rp(p)
        if not FNAME.match(p.name):
            errs.append(f"{r}: filename must be <YYYYMMDDTHHMMSSZ>-<author>-<slug>.md")
        got = read(p, errs, r)
        if not got:
            continue
        fm = got[0]
        if fm.get("type") not in TYPES:
            errs.append(f"{r}: type must be one of {sorted(TYPES)}")
        if not fm.get("target", "").startswith("wiki/"):
            errs.append(f"{r}: target must start with wiki/")
        if not fm.get("author"):
            errs.append(f"{r}: author required")
        if fm.get("confidence") not in CONF:
            errs.append(f"{r}: confidence must be one of {sorted(CONF)}")
        elif fm["confidence"] == "inferred":
            warns.append(f"{r}: confidence=inferred (review rejects by default)")
        check_sources(root, fm, r, errs)

    # --- raw
    for p in sorted((root / "raw").rglob("*.md")):
        r = rp(p)
        m = FNAME.match(p.name)
        parts = p.relative_to(root / "raw").parts
        if not m or len(parts) != 3 or parts[:2] != (m.group(1), m.group(2)):
            errs.append(f"{r}: must be raw/YYYY/MM/<timestamp>-<author>-<slug>.md")
        got = read(p, errs, r)
        if got and not (got[0].get("author") and got[0].get("redacted") == "true"):
            errs.append(f"{r}: frontmatter needs author and redacted: true")
    return errs, warns


if __name__ == "__main__":
    errs, warns = lint(fast="--fast" in sys.argv)
    for w in warns:
        print("WARN ", w)
    for e in errs:
        print("ERROR", e)
    print(f"lint: {len(errs)} error(s), {len(warns)} warning(s)")
    sys.exit(1 if errs else 0)
