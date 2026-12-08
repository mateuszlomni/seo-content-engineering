#!/usr/bin/env bash
# Installs the SEO Content Engineering skill into a Claude Code project (or ~/.claude with --user).
#   ./install.sh /path/to/project          -> /path/to/project/.claude/{skills,agents,commands}
#   ./install.sh --user                    -> ~/.claude/{skills,agents,commands}
# Options: --no-venv (skip Python venv), --force (overwrite existing agent/command files)
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET=""; VENV=1; FORCE=0
for a in "$@"; do
  case "$a" in
    --user) TARGET="$HOME" ;;
    --no-venv) VENV=0 ;;
    --force) FORCE=1 ;;
    -h|--help) sed -n 2,5p "$0"; exit 0 ;;
    *) TARGET="$a" ;;
  esac
done
[ -n "$TARGET" ] || { echo "usage: $0 <project-dir> | --user [--no-venv] [--force]" >&2; exit 64; }
CLAUDE="$TARGET/.claude"
SKILL="$CLAUDE/skills/seo-content-engineering"
mkdir -p "$SKILL" "$CLAUDE/agents" "$CLAUDE/commands"

# 1) skill payload (no venv, no caches, no tests output, never .env)
for d in SKILL.md README.md README.pl.md LICENSE requirements.txt .env.example scripts configs schemas references workflows templates examples tests; do
  [ -e "$SRC/$d" ] || continue
  rm -rf "$SKILL/$d"
  cp -R "$SRC/$d" "$SKILL/$d"
done
find "$SKILL" -name "__pycache__" -type d -prune -exec rm -rf {} +
find "$SKILL" -name ".env" -type f -delete

# 2) subagents + commands (do not clobber user edits unless --force)
copy_md() {  # src_dir dst_dir
  for f in "$1"/*.md; do
    dst="$2/$(basename "$f")"
    if [ -e "$dst" ] && [ "$FORCE" -eq 0 ] && ! cmp -s "$f" "$dst"; then
      echo "skip (exists, differs): $dst  — use --force to overwrite"
    else
      cp "$f" "$dst"
    fi
  done
}
copy_md "$SRC/agents" "$CLAUDE/agents"
copy_md "$SRC/claude-code/commands" "$CLAUDE/commands"

# 3) Python venv with PyYAML (optional anthropic SDK for cross-model audit is NOT installed by default)
if [ "$VENV" -eq 1 ]; then
  python3 -m venv "$SKILL/.venv"
  "$SKILL/.venv/bin/python" -m pip install -q -r "$SKILL/requirements.txt"
  "$SKILL/.venv/bin/python" "$SKILL/scripts/seo.py" validate-config "$SKILL/configs/project.config.template.yaml" >/dev/null
  echo "venv: $SKILL/.venv (PyYAML installed, template config validates)"
fi

cat <<EOF
Installed:
  skill    -> $SKILL
  agents   -> $CLAUDE/agents (17)
  commands -> $CLAUDE/commands (/seo-new-article, /seo-content-audit, ...)
Next:
  1. Copy $SKILL/configs/project.config.template.yaml to seo/projects/<id>/project.config.yaml and fill it in.
  2. Optional API keys: copy $SKILL/.env.example to a private .env OUTSIDE version control (add .env to .gitignore).
  3. In Claude Code: /seo-new-article "<fraza>" --project <id>
EOF
