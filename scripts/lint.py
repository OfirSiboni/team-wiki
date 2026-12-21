#!/usr/bin/env python3
"""Lint the wiki. Errors -> exit 1; warnings don't. --fast skips staleness/orphan checks."""
import datetime
import posixpath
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
            fm[k] = v
    return fm, m.group(2)


def read(path, errs, rel):
    try:
        return parse(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:
        errs.append(f"{rel}: {e}")
        return None


def check_sources(root, fm, rel, errs):
    """Validate sources: every entry must resolve to a file inside raw/. Returns the existing paths."""
    src = fm.get("sources")
    if not isinstance(src, list) or not src:
        errs.append(f"{rel}: sources must be a non-empty list of raw/ paths")
        return []
    raw, ok = (root / "raw").resolve(), []
    for x in src:
        p = (root / x).resolve()
        if x.startswith("raw/") and raw in p.parents and p.is_file():
            ok.append(p)
        else:
            errs.append(f"{rel}: source not found (must be a file inside raw/): {x}")
    return ok


def slug(h):
    return re.sub(r"[^a-z0-9 -]", "", h.lower()).strip().replace(" ", "-")


def lint(root=ROOT, fast=False, today=None):
    root, today = Path(root), today or datetime.date.today()
    errs, warns = [], []
    wiki = root / "wiki"
    rp = lambda p: p.relative_to(root).as_posix()

    for f in ("GLOSSARY.md", "index.md", "log.md"):
        if not (wiki / f).is_file():
            errs.append(f"wiki/{f}: missing")

    # --- nothing may hide in wiki/ outside the known layout
    for p in sorted(wiki.rglob("*")):
        parts = p.relative_to(wiki).parts
        known = (len(parts) == 1 and p.name in ("GLOSSARY.md", "index.md", "log.md")) or \
                (len(parts) == 2 and parts[0] in PAGE_DIRS and p.suffix == ".md")
        if p.is_file() and not known and p.name != ".gitkeep":
            errs.append(f"{rp(p)}: unexpected file in wiki/ (allowed: GLOSSARY/index/log + {'/'.join(PAGE_DIRS)}/*.md)")

    # --- wiki pages
    pages, names, bodies, heads = {}, {}, {}, {}  # names: stem|alias (lower) -> stem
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
            heads[p.stem] = {slug(h) for h in re.findall(r"^#{1,6}\s+(.*)$", body, re.M)}
            names[p.stem.lower()] = p.stem
            if fm.get("status") not in STATUS:
                errs.append(f"{r}: status must be one of {sorted(STATUS)}")
            if not fm.get("owner_team"):
                errs.append(f"{r}: owner_team required")
            if not isinstance(fm.get("aliases"), list):
                errs.append(f"{r}: aliases must be a list (may be empty: [])")
            else:
                for a in fm["aliases"]:
                    if names.setdefault(a.lower(), p.stem) != p.stem:
                        errs.append(f"{r}: alias '{a}' already used by [[{names[a.lower()]}]]")
            if fm.get("status") == "verified" and not fm.get("verified_by"):
                errs.append(f"{r}: verified pages need verified_by (the human reviewer)")
            check_sources(root, fm, r, errs)
            try:
                lv = datetime.date.fromisoformat(fm.get("last_verified", ""))
                if lv > today:
                    errs.append(f"{r}: last_verified {lv} is in the future")
                if not fast and (today - lv).days > STALE_DAYS:
                    warns.append(f"{r}: last_verified {lv} is over {STALE_DAYS} days old")
            except ValueError:
                errs.append(f"{r}: last_verified must be YYYY-MM-DD")

    # --- links + orphans
    def resolve(tgt):
        """-> (stem or None, error or None). Special pages resolve to (None, None)."""
        t, _, frag = tgt.split("|")[0].partition("#")
        t = t.strip()
        if t in SPECIAL:
            return None, None
        stem = names.get(t.lower())
        if not stem:
            return None, "broken link"
        if frag and slug(frag) not in heads[stem]:
            return stem, f"no heading '#{frag}'"
        return stem, None

    inbound = {s: 0 for s in pages}
    gloss = wiki / "GLOSSARY.md"
    sources = dict(bodies)
    for f in ("GLOSSARY", "index", "log"):
        if (wiki / f"{f}.md").is_file():
            sources[f] = (wiki / f"{f}.md").read_text(encoding="utf-8")
    for src, text in sources.items():
        for tgt in LINK.findall(text):
            stem, err = resolve(tgt)
            if err:
                errs.append(f"{src}: {err} [[{tgt}]]")
            elif stem and src not in ("index", "log") and stem != src:
                inbound[stem] += 1
    if not fast:
        for s, n in inbound.items():
            if n == 0:
                warns.append(f"{rp(pages[s])}: orphan (nothing links to it)")

    # --- glossary: every entry needs links that resolve to existing pages (and headings)
    if gloss.is_file():
        for i, ln in enumerate(gloss.read_text(encoding="utf-8").splitlines(), 1):
            if ln.startswith("- **"):
                rs = [resolve(x) for x in LINK.findall(ln)]
                if not rs or any(e or not st for st, e in rs):
                    errs.append(f"wiki/GLOSSARY.md:{i}: entry needs [[links]] to existing pages/headings")

    # --- inbox
    for p in sorted((root / "_inbox").glob("*.md")):
        r = rp(p)
        if not FNAME.match(p.name):
            errs.append(f"{r}: filename must be <YYYYMMDDTHHMMSSZ>-<author>-<slug>.md")
        got = read(p, errs, r)
        if not got:
            continue
        fm, body = got
        if fm.get("type") not in TYPES:
            errs.append(f"{r}: type must be one of {sorted(TYPES)}")
        if not posixpath.normpath(fm.get("target", "")).startswith("wiki/"):
            errs.append(f"{r}: target must be inside wiki/")
        if not fm.get("author"):
            errs.append(f"{r}: author required")
        if fm.get("confidence") not in CONF:
            errs.append(f"{r}: confidence must be one of {sorted(CONF)}")
        elif fm["confidence"] == "inferred":
            warns.append(f"{r}: confidence=inferred (review rejects by default)")
        cited = check_sources(root, fm, r, errs)
        if fm.get("confidence") in ("observed", "told"):  # evidence must be quoted verbatim
            quotes = [x[2:].strip() for x in body.splitlines() if x.startswith("> ")]
            hay = [" ".join(c.read_text(encoding="utf-8").split()) for c in cited]
            if not quotes:
                errs.append(f"{r}: observed/told entries must quote evidence as '> ...' lines")
            for q in quotes:
                if not any(" ".join(q.split()) in h for h in hay):
                    errs.append(f"{r}: quoted evidence not found verbatim in cited sources: {q[:60]!r}")

    # --- raw
    for p in sorted(x for x in (root / "raw").rglob("*") if x.is_file()):
        r = rp(p)
        if p.suffix != ".md":
            if p.name != ".gitkeep":
                errs.append(f"{r}: raw/ holds .md files only")
            continue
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
