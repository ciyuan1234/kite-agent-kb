#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
KB_DIR=""
RESUME_PATH="（未配置，按需自行填入）"

usage() {
  echo "Usage: ./install.sh --kb <path-to-your-kb> [--resume <path-to-resume-data>]"
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --kb) KB_DIR="$2"; shift 2 ;;
    --resume) RESUME_PATH="$2"; shift 2 ;;
    -h|--help) usage ;;
    *) echo "Unknown option: $1"; usage ;;
  esac
done

[[ -n "$KB_DIR" ]] || usage

NOTES_DIR="${KB_DIR%/}/notes"
mkdir -p "$NOTES_DIR/works" "$NOTES_DIR/experience" "$NOTES_DIR/learning" "$NOTES_DIR/templates"

copy_if_missing() {
  local src="$1" dst="$2"
  if [[ ! -e "$dst" ]]; then
    cp "$src" "$dst"
    echo "Created: $dst"
  else
    echo "Skipped (exists): $dst"
  fi
}

copy_if_missing "$SCRIPT_DIR/templates/INDEX.md" "$NOTES_DIR/INDEX.md"
copy_if_missing "$SCRIPT_DIR/templates/work.md" "$NOTES_DIR/templates/work.md"
copy_if_missing "$SCRIPT_DIR/templates/experience.md" "$NOTES_DIR/templates/experience.md"
copy_if_missing "$SCRIPT_DIR/templates/learning.md" "$NOTES_DIR/templates/learning.md"

SHARED_ROOT="$HOME/.agents"
SHARED_SKILLS="$SHARED_ROOT/skills"
mkdir -p "$SHARED_SKILLS/kb-use" "$SHARED_SKILLS/kb-grow"

render_template() {
  local src="$1" dst="$2"
  NOTES_DIR_ENV="$NOTES_DIR" RESUME_PATH_ENV="$RESUME_PATH" python3 - "$src" "$dst" <<'PY'
import os, sys
src, dst = sys.argv[1], sys.argv[2]
with open(src, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("<YOUR_KB_NOTES_PATH>", os.environ["NOTES_DIR_ENV"])
text = text.replace("<YOUR_RESUME_DATA_PATH>", os.environ["RESUME_PATH_ENV"])
with open(dst, "w", encoding="utf-8") as f:
    f.write(text)
PY
}

render_template "$SCRIPT_DIR/skills/kb-use/SKILL.md" "$SHARED_SKILLS/kb-use/SKILL.md"
render_template "$SCRIPT_DIR/skills/kb-grow/SKILL.md" "$SHARED_SKILLS/kb-grow/SKILL.md"
render_template "$SCRIPT_DIR/templates/KB_RULE.md" "$SHARED_ROOT/KB_RULE.md"
echo "Installed canonical skills & L0 global rule into $SHARED_ROOT"

link_target() {
  local dir="$1"
  mkdir -p "$dir"
  ln -sfn "$SHARED_SKILLS/kb-use" "$dir/kb-use"
  ln -sfn "$SHARED_SKILLS/kb-grow" "$dir/kb-grow"
  echo "Linked skills -> $dir"
}

link_global_rule() {
  local dst="$1"
  local parent
  parent="$(dirname "$dst")"
  [[ -d "$parent" ]] || return 0
  if [[ -L "$dst" || ! -e "$dst" || ! -s "$dst" ]]; then
    ln -sfn "$SHARED_ROOT/KB_RULE.md" "$dst"
    echo "Linked L0 rule -> $dst"
  else
    echo "Skipped non-empty global rule (please append $SHARED_ROOT/KB_RULE.md manually): $dst"
  fi
}

[[ -d "$HOME/.gemini/config" ]] && link_target "$HOME/.gemini/config/skills"
[[ -d "$HOME/.claude" ]] && link_target "$HOME/.claude/skills"
[[ -d "$HOME/.codex" ]] && link_target "$HOME/.codex/skills"
[[ -d "$HOME/.config/muse" ]] && link_target "$HOME/.config/muse/skills"
[[ -d "$KB_DIR/.agents" ]] && link_target "$KB_DIR/.agents/skills"

link_global_rule "$HOME/.gemini/config/GEMINI.md"
link_global_rule "$HOME/.gemini/GEMINI.md"
link_global_rule "$HOME/.claude/CLAUDE.md"
link_global_rule "$HOME/.codex/AGENTS.md"

echo "Done! Start by opening $NOTES_DIR/INDEX.md"
