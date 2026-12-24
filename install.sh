#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
KB_DIR=""
RESUME_PATH="（未配置，按需自行填入）"
HOMEPAGE_PATH="（未配置，按需自行填入）"
GITHUB_PROFILE_PATH="（未配置，按需自行填入）"
WITH_HOOKS=0

usage() {
  cat <<'USAGE'
Usage:
  ./install.sh --kb <path-to-your-kb> [options]

Options:
  --kb <dir>               Path to your private local KB repository (required)
  --resume <path>          Optional path to your public resume data file
  --homepage <path>        Optional path to your personal homepage data file
  --github-profile <path>  Optional path to your GitHub profile repository
  --with-hooks             Wire deterministic kb-sync-hook into Antigravity, Claude Code, and Codex
  -h, --help               Show this help
USAGE
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --kb) KB_DIR="$2"; shift 2 ;;
    --resume) RESUME_PATH="$2"; shift 2 ;;
    --homepage) HOMEPAGE_PATH="$2"; shift 2 ;;
    --github-profile) GITHUB_PROFILE_PATH="$2"; shift 2 ;;
    --with-hooks) WITH_HOOKS=1; shift 1 ;;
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
copy_if_missing "$SCRIPT_DIR/templates/memory-current.md" "$NOTES_DIR/templates/memory-current.md"

SHARED_ROOT="$HOME/.agents"
SHARED_SKILLS="$SHARED_ROOT/skills"
mkdir -p "$SHARED_SKILLS/kb-use" "$SHARED_SKILLS/kb-grow"

render_template() {
  local src="$1" dst="$2"
  NOTES_DIR_ENV="$NOTES_DIR" \
  RESUME_PATH_ENV="$RESUME_PATH" \
  HOMEPAGE_PATH_ENV="$HOMEPAGE_PATH" \
  GITHUB_PROFILE_PATH_ENV="$GITHUB_PROFILE_PATH" \
  python3 - "$src" "$dst" <<'PY'
import os, sys
src, dst = sys.argv[1], sys.argv[2]
with open(src, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("<YOUR_KB_NOTES_PATH>", os.environ["NOTES_DIR_ENV"])
text = text.replace("<YOUR_RESUME_DATA_PATH>", os.environ["RESUME_PATH_ENV"])
text = text.replace("<YOUR_HOMEPAGE_PATH>", os.environ["HOMEPAGE_PATH_ENV"])
text = text.replace("<YOUR_GITHUB_PROFILE_PATH>", os.environ["GITHUB_PROFILE_PATH_ENV"])
with open(dst, "w", encoding="utf-8") as f:
    f.write(text)
PY
}

render_template "$SCRIPT_DIR/skills/kb-use/SKILL.md" "$SHARED_SKILLS/kb-use/SKILL.md"
render_template "$SCRIPT_DIR/skills/kb-grow/SKILL.md" "$SHARED_SKILLS/kb-grow/SKILL.md"
render_template "$SCRIPT_DIR/templates/KB_RULE.md" "$SHARED_ROOT/KB_RULE.md"
cp "$SCRIPT_DIR/scripts/kb-sync-hook.py" "$SHARED_ROOT/kb-sync-hook.py"
chmod +x "$SHARED_ROOT/kb-sync-hook.py"
echo "Installed canonical skills, L0 global rule, and kb-sync-hook.py into $SHARED_ROOT"

if [[ ! -e "$SHARED_ROOT/kb-sync-config.json" ]]; then
  KB_DIR_ENV="$KB_DIR" \
  NOTES_DIR_ENV="$NOTES_DIR" \
  RESUME_PATH_ENV="$RESUME_PATH" \
  HOMEPAGE_PATH_ENV="$HOMEPAGE_PATH" \
  GITHUB_PROFILE_PATH_ENV="$GITHUB_PROFILE_PATH" \
  python3 - "$SHARED_ROOT/kb-sync-config.json" <<'PY'
import json, os, sys
from pathlib import Path

dst = Path(sys.argv[1])
kb_dir = os.environ["KB_DIR_ENV"].rstrip("/")
notes_dir = os.environ["NOTES_DIR_ENV"]
targets = [{"name": "私有知识库", "path": notes_dir, "requires_confirm": False}]
ignore_paths = [kb_dir]

def maybe_add(label: str, raw: str):
    if raw and not raw.startswith("（"):
        targets.append({"name": label, "path": raw, "requires_confirm": True})
        p = Path(raw).expanduser()
        ignore_paths.append(str(p.parent if p.suffix else p))

maybe_add("线上简历", os.environ["RESUME_PATH_ENV"])
maybe_add("个人主页", os.environ["HOMEPAGE_PATH_ENV"])
maybe_add("GitHub 主页", os.environ["GITHUB_PROFILE_PATH_ENV"])

cfg = {
    "kb_path": notes_dir,
    "sync_targets": targets,
    "ignore_paths": ignore_paths,
    "ignore_names": [Path(kb_dir).name, "agent-kb"],
}
dst.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PY
  echo "Created: $SHARED_ROOT/kb-sync-config.json"
else
  echo "Skipped (exists): $SHARED_ROOT/kb-sync-config.json"
fi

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

if [[ "$WITH_HOOKS" -eq 1 ]]; then
  python3 - "$HOME" <<'PY'
import json, sys
from pathlib import Path

home = Path(sys.argv[1])

def load_json(path: Path) -> dict:
    if path.exists() and path.stat().st_size > 0:
        return json.loads(path.read_text(encoding="utf-8"))
    return {}

def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def has_kb_sync(entries: list) -> bool:
    return any("kb-sync-hook.py" in json.dumps(e, ensure_ascii=False) for e in entries)

# 1. Antigravity (~/.gemini/config/hooks.json)
agy_dir = home / ".gemini" / "config"
if agy_dir.is_dir():
    agy_hooks = agy_dir / "hooks.json"
    data = load_json(agy_hooks)
    data["kite-kb-sync"] = {
        "PostToolUse": [
            {
                "matcher": "run_command",
                "hooks": [
                    {
                        "type": "command",
                        "command": 'python3 "$HOME/.agents/kb-sync-hook.py" --host antigravity --event PostToolUse',
                        "timeout": 10,
                    }
                ],
            }
        ],
        "PreInvocation": [
            {
                "type": "command",
                "command": 'if [ -s "$HOME/.agents/.pending-kb-sync.json" ]; then python3 "$HOME/.agents/kb-sync-hook.py" --host antigravity --event PreInvocation; else cat >/dev/null 2>/dev/null || true; echo \'{}\'; fi',
                "timeout": 10,
            }
        ],
        "Stop": [
            {
                "type": "command",
                "command": 'if [ -s "$HOME/.agents/.pending-kb-sync.json" ]; then python3 "$HOME/.agents/kb-sync-hook.py" --host antigravity --event Stop; else cat >/dev/null 2>/dev/null || true; echo \'{}\'; fi',
                "timeout": 10,
            }
        ],
    }
    save_json(agy_hooks, data)
    print(f"Wired Antigravity hooks -> {agy_hooks}")

# 2. Claude Code (~/.claude/settings.json)
claude_dir = home / ".claude"
if claude_dir.is_dir():
    claude_cfg = claude_dir / "settings.json"
    data = load_json(claude_cfg)
    hooks = data.setdefault("hooks", {})
    ptu = hooks.setdefault("PostToolUse", [])
    if not has_kb_sync(ptu):
        ptu.append({
            "matcher": "Bash",
            "hooks": [{
                "type": "command",
                "command": 'python3 "$HOME/.agents/kb-sync-hook.py" --host claude --event PostToolUse',
                "timeout": 10,
            }],
        })
    ss = hooks.setdefault("SessionStart", [])
    if not has_kb_sync(ss):
        ss.append({
            "hooks": [{
                "type": "command",
                "command": 'if [ -s "$HOME/.agents/.pending-kb-sync.json" ]; then python3 "$HOME/.agents/kb-sync-hook.py" --host claude --event SessionStart; else cat >/dev/null 2>/dev/null || true; echo \'{}\'; fi',
                "timeout": 10,
            }],
        })
    save_json(claude_cfg, data)
    print(f"Wired Claude Code hooks -> {claude_cfg}")

# 3. Codex CLI (~/.codex/hooks.json)
codex_dir = home / ".codex"
if codex_dir.is_dir():
    codex_hooks = codex_dir / "hooks.json"
    data = load_json(codex_hooks)
    hooks = data.setdefault("hooks", {})
    ptu = hooks.setdefault("PostToolUse", [])
    if not has_kb_sync(ptu):
        ptu.append({
            "matcher": "",
            "hooks": [{
                "type": "command",
                "command": 'python3 "$HOME/.agents/kb-sync-hook.py" --host codex --event PostToolUse',
                "timeout": 10,
            }],
        })
    ss = hooks.setdefault("SessionStart", [])
    if not has_kb_sync(ss):
        ss.append({
            "hooks": [{
                "type": "command",
                "command": 'if [ -s "$HOME/.agents/.pending-kb-sync.json" ]; then python3 "$HOME/.agents/kb-sync-hook.py" --host codex --event SessionStart; else cat >/dev/null 2>/dev/null || true; echo \'{}\'; fi',
                "timeout": 10,
            }],
        })
    save_json(codex_hooks, data)
    print(f"Wired Codex hooks -> {codex_hooks}")
PY
fi

echo "Done! Start by opening $NOTES_DIR/INDEX.md"
