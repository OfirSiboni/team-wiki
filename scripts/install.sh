#!/usr/bin/env bash
# Per-user install. Idempotent. `install.sh --uninstall` reverses it. Honors $HOME (use a temp HOME to dry-run).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WIKI_ROOT=${WIKI_ROOT:-$ROOT}
mode=install; [ "${1:-}" = "--uninstall" ] && mode=uninstall
CLAUDE_DIR="$HOME/.claude"
case "${SHELL:-}" in *zsh) RC="$HOME/.zshrc";; *) RC="$HOME/.bashrc";; esac
say() { echo "  $*"; }

echo "team-wiki $mode (root: $WIKI_ROOT, HOME: $HOME)"

# 1. WIKI_ROOT export in the shell rc (marker comment keeps it to one line)
touch "$RC"
grep -v '# team-wiki$' "$RC" > "$RC.new" || true
if [ $mode = install ]; then
  echo "export WIKI_ROOT=\"$WIKI_ROOT\" # team-wiki" >> "$RC.new"
  say "set WIKI_ROOT in $RC (open a new shell to pick it up)"
else
  say "removed WIKI_ROOT from $RC"
fi
mv "$RC.new" "$RC"

# 2. skills -> ~/.claude/skills (symlinks; never replaces a real directory)
mkdir -p "$CLAUDE_DIR/skills"
for s in "$ROOT"/skills/*/; do
  name=$(basename "$s"); dest="$CLAUDE_DIR/skills/$name"
  if [ $mode = install ]; then
    if [ -e "$dest" ] && [ ! -L "$dest" ]; then say "SKIP skill $name: $dest exists and is not a symlink"; continue; fi
    ln -sfn "${s%/}" "$dest"; say "linked skill $name"
  elif [ -L "$dest" ] && [ "$(readlink "$dest")" = "${s%/}" ]; then
    rm "$dest"; say "unlinked skill $name"
  fi
done

# 3 + 4. ~/.claude/CLAUDE.md block and settings.json hook (python json, backup before any change)
python3 - "$mode" "$ROOT" "$WIKI_ROOT" "$CLAUDE_DIR" <<'PY'
import json, os, re, shutil, sys
mode, root, wroot, cdir = sys.argv[1:]
say = lambda m: print("  " + m)

def write(path, new):
    old = open(path).read() if os.path.exists(path) else None
    if old == new:
        return False
    if old is not None and not os.path.exists(path + ".pre-team-wiki"):
        shutil.copy(path, path + ".pre-team-wiki")  # one backup: the file as it was before first install
    open(path, "w").write(new)
    return True

# CLAUDE.md marked block
p = os.path.join(cdir, "CLAUDE.md")
cur = open(p).read() if os.path.exists(p) else ""
cur = re.sub(r"\n*<!-- team-wiki:start -->.*?<!-- team-wiki:end -->\n*", "\n", cur, flags=re.S).strip("\n")
if mode == "install":
    block = f"""<!-- team-wiki:start -->
## Team wiki
Internal-system knowledge lives in {wroot} (full rules: {wroot}/CLAUDE.md).
1. Before acting on anything internal, read wiki/GLOSSARY.md and grep wiki/ for the term. Unknown term: say so, never guess.
2. Never edit wiki/ or existing raw/ files. Save evidence as NEW files in raw/ and proposals as NEW files in _inbox/.
3. Every claim must cite a raw/ file. Redact credentials and personal data before saving anything.
<!-- team-wiki:end -->"""
    cur = (cur + "\n\n" if cur else "") + block
cur = cur + "\n" if cur else ""
say(("updated " if write(p, cur) else "unchanged ") + p)

# settings.json PreToolUse hook
p = os.path.join(cdir, "settings.json")
try:
    s = json.load(open(p)) if os.path.exists(p) else {}
except ValueError:
    sys.exit(f"ERROR: {p} is not valid JSON; fix it and re-run (nothing changed there)")
hooks = s.setdefault("hooks", {})

def set_hook(event, marker, entry):
    """Replace-or-remove our entry (found by `marker` in its command) so reruns never duplicate."""
    lst = hooks.setdefault(event, [])
    lst[:] = [e for e in lst if not any(marker in h.get("command", "") for h in e.get("hooks", []))]
    if mode == "install":
        lst.append(entry)
    if not lst:
        del hooks[event]

set_hook("PreToolUse", "guard_hook.py",
         {"matcher": "Write|Edit|MultiEdit|NotebookEdit",
          "hooks": [{"type": "command", "command": f'python3 "{root}/scripts/guard_hook.py"'}]})
# session start: fast-forward the wiki clone; offline/diverged/dirty just means "no update", never an error
set_hook("SessionStart", "team-wiki-sync",
         {"hooks": [{"type": "command", "timeout": 20,
                     "command": f'git -C "{root}" pull --ff-only --quiet >/dev/null 2>&1 || true # team-wiki-sync'}]})
if not hooks:
    del s["hooks"]
say(("updated " if write(p, json.dumps(s, indent=2) + "\n") else "unchanged ") + p)
PY

# 5. git pre-commit hook (honors worktrees and core.hooksPath)
if hookdir=$(git -C "$ROOT" rev-parse --git-path hooks 2>/dev/null); then
  case "$hookdir" in /*) ;; *) hookdir="$ROOT/$hookdir";; esac
  hook="$hookdir/pre-commit"; mkdir -p "$hookdir"
  if [ $mode = install ]; then
    if [ -e "$hook" ] && [ ! -L "$hook" ]; then mv "$hook" "$hook.bak"; say "backed up existing pre-commit to $hook.bak"; fi
    ln -sfn "$ROOT/hooks/pre-commit" "$hook"; say "installed $hook"
  elif [ -L "$hook" ] && [ "$(readlink "$hook")" = "$ROOT/hooks/pre-commit" ]; then
    rm "$hook"; say "removed $hook"
  fi
else
  say "SKIP pre-commit: $ROOT is not a git checkout"
fi
echo "done."
