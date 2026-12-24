#!/usr/bin/env python3
"""
Deterministic cross-agent KB sync reminder hook for kite-agent-kb.

Supports:
- Antigravity: PostToolUse (run_command), PreInvocation (invocationNum == 0), Stop
- Claude Code: PostToolUse (Bash), SessionStart
- Codex CLI:   PostToolUse, SessionStart

Design principles:
- Zero external dependencies (Python 3 stdlib only).
- Fail-open: hook mode never exits non-zero and always outputs valid JSON.
- Zero-nag debouncing: never triggers infinite Stop loops; reminds at most once
  per (session, repo, commit) or (session, pending_signature).
- Fast path: deletes pending state file when empty so shell wrappers can bypass
  Python completely when nothing is pending.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from typing import Any


DEFAULT_DIR = Path.home() / ".agents"
DEFAULT_CONFIG_PATH = DEFAULT_DIR / "kb-sync-config.json"
DEFAULT_STATE_PATH = DEFAULT_DIR / ".pending-kb-sync.json"
DEFAULT_HISTORY_PATH = DEFAULT_DIR / ".kb-sync-history.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "kb_path": "~/Documents/agent-kb",
    "sync_targets": [
        {
            "name": "Personal KB",
            "path": "~/Documents/agent-kb",
            "requires_confirm": False,
        }
    ],
    "ignore_paths": [],
    "ignore_names": ["agent-kb", "notes"],
}

MAX_TRACKED_SESSIONS = 40
GIT_GLOBAL_OPTS_WITH_ARG = {
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--super-prefix",
    "--config-env",
    "--exec-path",
}
ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=.*$")


def get_paths() -> tuple[Path, Path, Path]:
    cfg = Path(os.environ.get("KB_SYNC_CONFIG", str(DEFAULT_CONFIG_PATH))).expanduser()
    state = Path(os.environ.get("KB_SYNC_STATE", str(DEFAULT_STATE_PATH))).expanduser()
    history = Path(os.environ.get("KB_SYNC_HISTORY", str(DEFAULT_HISTORY_PATH))).expanduser()
    return cfg, state, history


def load_json_file(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return json.loads(json.dumps(default))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return json.loads(json.dumps(default))


def atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def load_config(config_path: Path) -> dict[str, Any]:
    cfg = load_json_file(config_path, DEFAULT_CONFIG)
    merged = json.loads(json.dumps(DEFAULT_CONFIG))
    merged.update(cfg)
    return merged


def load_state(state_path: Path) -> dict[str, Any]:
    raw = load_json_file(
        state_path,
        {"version": 1, "pending": {}, "reminded_stop": {}, "reminded_session": {}},
    )
    raw.setdefault("version", 1)
    raw.setdefault("pending", {})
    raw.setdefault("reminded_stop", {})
    raw.setdefault("reminded_session", {})
    return raw


def save_state(state_path: Path, state: dict[str, Any]) -> None:
    pending = state.get("pending") or {}
    if not pending:
        try:
            state_path.unlink()
        except FileNotFoundError:
            pass
        return
    # Trim session maps to prevent unbounded growth
    for key in ("reminded_stop", "reminded_session"):
        mapping = state.get(key)
        if isinstance(mapping, dict) and len(mapping) > MAX_TRACKED_SESSIONS:
            keys = list(mapping.keys())[-MAX_TRACKED_SESSIONS:]
            state[key] = {k: mapping[k] for k in keys}
    atomic_write_json(state_path, state)


def split_shell_segments(command: str) -> list[str]:
    """Split a shell command on &&, ||, ;, and newlines outside quotes."""
    segments: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    escaped = False
    i = 0
    n = len(command)

    while i < n:
        ch = command[i]
        if escaped:
            buf.append(ch)
            escaped = False
            i += 1
            continue
        if ch == "\\" and not in_single:
            buf.append(ch)
            escaped = True
            i += 1
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            buf.append(ch)
            i += 1
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            buf.append(ch)
            i += 1
            continue
        if not in_single and not in_double:
            if ch in ";\n":
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf = []
                i += 1
                continue
            if i + 1 < n and command[i : i + 2] in ("&&", "||"):
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf = []
                i += 2
                continue
        buf.append(ch)
        i += 1

    tail = "".join(buf).strip()
    if tail:
        segments.append(tail)
    return segments


def tokenize_segment(segment: str) -> list[str]:
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def resolve_dir(path_str: str, base_dir: str) -> str:
    expanded = os.path.expanduser(path_str)
    if os.path.isabs(expanded):
        return os.path.normpath(expanded)
    if base_dir:
        return os.path.normpath(os.path.join(base_dir, expanded))
    return os.path.normpath(os.path.abspath(expanded))


def strip_command_wrappers(tokens: list[str]) -> list[str]:
    idx = 0
    n = len(tokens)
    while idx < n:
        tok = tokens[idx]
        if ENV_ASSIGN_RE.match(tok):
            idx += 1
            continue
        if tok in ("env", "command", "time", "nohup"):
            idx += 1
            continue
        break
    return tokens[idx:]


def inspect_git_segment(tokens: list[str], current_dir: str) -> tuple[str, str] | None:
    """Return (target_dir, trigger_label) if segment is a git commit/push/tag."""
    if not tokens or os.path.basename(tokens[0]) != "git":
        return None
    git_dir = current_dir
    idx = 1
    n = len(tokens)
    subcmd = ""
    rest: list[str] = []

    while idx < n:
        tok = tokens[idx]
        if tok == "-C" and idx + 1 < n:
            git_dir = resolve_dir(tokens[idx + 1], current_dir)
            idx += 2
            continue
        if tok.startswith("-C") and len(tok) > 2:
            git_dir = resolve_dir(tok[2:], current_dir)
            idx += 1
            continue
        if tok in GIT_GLOBAL_OPTS_WITH_ARG:
            idx += 2
            continue
        if tok.startswith("-"):
            idx += 1
            continue
        subcmd = tok
        rest = tokens[idx + 1 :]
        break

    if subcmd == "commit":
        if any(flag in rest for flag in ("--dry-run", "-h", "--help")):
            return None
        return (git_dir, "git commit")

    if subcmd == "push":
        if any(flag in rest for flag in ("--dry-run", "-n", "-h", "--help", "--delete", "-d")):
            return None
        return (git_dir, "git push")

    if subcmd == "tag":
        if not rest:
            return None
        if any(flag in rest for flag in ("-l", "--list", "-d", "--delete", "-v", "--verify", "-h", "--help")):
            return None
        return (git_dir, "git tag")

    return None


def inspect_gh_release_segment(tokens: list[str], current_dir: str) -> tuple[str, str] | None:
    if len(tokens) >= 3 and os.path.basename(tokens[0]) == "gh":
        if tokens[1] == "release" and tokens[2] == "create":
            return (current_dir, "gh release create")
    return None


def detect_git_write_targets(command: str, base_cwd: str) -> list[tuple[str, str]]:
    """Detect (directory, trigger) pairs for git commit/push/tag or gh release create."""
    if not command:
        return []
    # Ultra-fast pre-filter before tokenizing
    if "git" not in command and "gh " not in command:
        return []
    if not any(kw in command for kw in ("commit", "push", "tag", "release")):
        return []

    current_dir = base_cwd or os.getcwd()
    results: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for segment in split_shell_segments(command):
        tokens = strip_command_wrappers(tokenize_segment(segment))
        if not tokens:
            continue
        if tokens[0] == "cd" and len(tokens) >= 2 and tokens[1] != "-":
            current_dir = resolve_dir(tokens[1], current_dir)
            continue

        hit = inspect_git_segment(tokens, current_dir) or inspect_gh_release_segment(tokens, current_dir)
        if hit and hit not in seen:
            seen.add(hit)
            results.append(hit)

    return results


def run_git(target_dir: str, args: list[str]) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", target_dir, *args],
            capture_output=True,
            text=True,
            timeout=2.0,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except Exception:
        pass
    return None


def is_ignored_repo(repo_root: str, config: dict[str, Any]) -> bool:
    try:
        resolved_root = Path(repo_root).resolve()
    except Exception:
        resolved_root = Path(repo_root)

    # Always ignore the KB repository itself if kb_path lives inside a git repo
    ignore_paths = list(config.get("ignore_paths") or [])
    kb_path = config.get("kb_path")
    if kb_path:
        ignore_paths.append(kb_path)

    for raw in ignore_paths:
        if not raw:
            continue
        try:
            p = Path(os.path.expanduser(str(raw))).resolve()
            if resolved_root == p or resolved_root in p.parents or p in resolved_root.parents:
                # Only match if p is the repo root or sits inside this repo (e.g. kb_path = repo/notes)
                if resolved_root == p or resolved_root in p.parents:
                    return True
        except Exception:
            continue

    ignore_names = {str(name).lower() for name in (config.get("ignore_names") or []) if name}
    if resolved_root.name.lower() in ignore_names:
        return True

    return False


def get_repo_head_info(target_dir: str) -> dict[str, str] | None:
    if not target_dir or not os.path.isdir(target_dir):
        return None
    toplevel = run_git(target_dir, ["rev-parse", "--show-toplevel"])
    if not toplevel:
        return None
    try:
        repo_root = str(Path(toplevel).resolve())
    except Exception:
        repo_root = toplevel

    meta = run_git(repo_root, ["log", "-1", "--format=%h\x1f%H\x1f%s\x1f%cI"])
    if not meta:
        return None
    parts = meta.split("\x1f")
    if len(parts) < 4:
        return None
    tag = run_git(repo_root, ["tag", "--points-at", "HEAD"]) or ""
    tag_line = tag.splitlines()[0].strip() if tag else ""
    return {
        "repo_name": Path(repo_root).name,
        "repo_root": repo_root,
        "commit": parts[0],
        "full_commit": parts[1],
        "subject": parts[2][:120],
        "committed_at": parts[3],
        "tag": tag_line,
    }


def record_repo_commit(
    target_dir: str,
    trigger: str,
    host: str,
    session_id: str,
    config: dict[str, Any],
    state: dict[str, Any],
    history: dict[str, Any],
) -> dict[str, Any] | None:
    info = get_repo_head_info(target_dir)
    if not info:
        return None
    repo_root = info["repo_root"]
    if is_ignored_repo(repo_root, config):
        return None

    # Skip if this exact commit was already cleared (unless this is a fresh tag/release)
    cleared_map = history.get("cleared_commits") or {}
    if cleared_map.get(repo_root) == info["full_commit"] and trigger not in ("git tag", "gh release create"):
        return None

    now = datetime.now().astimezone().isoformat(timespec="seconds")
    entry = {
        **info,
        "trigger": trigger,
        "host": host,
        "session_id": session_id,
        "recorded_at": now,
    }
    state["pending"][repo_root] = entry
    return entry


def pending_signature(pending: dict[str, Any]) -> str:
    items = sorted(
        (repo_root, str(entry.get("full_commit", "")), str(entry.get("tag", "")))
        for repo_root, entry in pending.items()
    )
    return "|".join(f"{r}@{c}#{t}" for r, c, t in items)


def format_targets_summary(config: dict[str, Any]) -> str:
    targets = config.get("sync_targets") or []
    names = [str(t.get("name", "")).strip() for t in targets if isinstance(t, dict) and t.get("name")]
    if not names:
        return "私有知识库（以及按需同步的公开展示面）"
    return " / ".join(names)


def build_reminder_message(entries: list[dict[str, Any]], mode: str, config: dict[str, Any]) -> str:
    lines: list[str] = []
    for e in entries:
        tag_part = f" [{e['tag']}]" if e.get("tag") else ""
        lines.append(f"- {e['repo_name']} ({e['commit']}{tag_part}: {e['subject']})")
    item_summary = "\n".join(lines)
    targets = format_targets_summary(config)
    clear_hint = (
        f"python3 ~/.agents/kb-sync-hook.py --clear {entries[0]['repo_name']}"
        if len(entries) == 1
        else "python3 ~/.agents/kb-sync-hook.py --clear <项目名>"
    )

    if mode == "session":
        return (
            "[KB 同步钩子提醒] 检测到以下项目有未回流到知识库/展示面的提交：\n"
            f"{item_summary}\n"
            f"请在不打断用户当前紧急任务的前提下，顺带一句询问用户是否按 `kb-grow` 沉淀并按需同步至：{targets}。\n"
            f"严禁未经用户确认擅自修改或推送公开展示面；完成或用户明确跳过后，请运行 `{clear_hint}` 清除待同步标记。"
        )

    return (
        "[KB 同步钩子提醒] 检测到以下项目刚产生新的提交/发布，尚未完成回流闭环：\n"
        f"{item_summary}\n"
        f"请在当前收尾回复中按 `kb-grow` 精炼询问用户：1) 是否沉淀到私有知识库（含核心讲解与 2~3 问自测）；"
        f"2) 是否按需脱敏同步到：{targets}。\n"
        f"严禁未经用户确认擅自改写公开站点或隐私记忆；完成同步或用户明确跳过后，请运行 `{clear_hint}` 清除待同步标记。"
    )


def extract_command_from_payload(payload: dict[str, Any]) -> str:
    # Antigravity PostToolUse
    tool_call = payload.get("toolCall")
    if isinstance(tool_call, dict):
        args = tool_call.get("args")
        if isinstance(args, dict):
            for k in ("CommandLine", "command", "cmd"):
                val = args.get(k)
                if isinstance(val, str) and val.strip():
                    return val
    # Claude Code / Codex PostToolUse
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict):
        for k in ("command", "cmd", "CommandLine"):
            val = tool_input.get(k)
            if isinstance(val, str) and val.strip():
                return val
    return ""


def is_failed_tool_payload(payload: dict[str, Any]) -> bool:
    if payload.get("error"):
        return True
    if payload.get("is_error") is True:
        return True
    resp = payload.get("tool_response")
    if isinstance(resp, dict):
        if resp.get("is_error") is True:
            return True
        if resp.get("interrupted") is True:
            return True
        exit_code = resp.get("exitCode")
        if isinstance(exit_code, int) and exit_code != 0:
            return True
    return False


def get_session_id(payload: dict[str, Any]) -> str:
    for key in ("conversationId", "session_id", "sessionId"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return "default"


def get_base_cwd(payload: dict[str, Any]) -> str:
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd.strip():
        return cwd.strip()
    ws = payload.get("workspacePaths")
    if isinstance(ws, list) and ws and isinstance(ws[0], str):
        return ws[0]
    return os.getcwd()


def handle_post_tool_use(
    host: str,
    payload: dict[str, Any],
    config: dict[str, Any],
    state_path: Path,
    history_path: Path,
) -> dict[str, Any]:
    if is_failed_tool_payload(payload):
        return {}

    command = extract_command_from_payload(payload)
    if not command:
        return {}

    base_cwd = get_base_cwd(payload)
    targets = detect_git_write_targets(command, base_cwd)
    if not targets:
        return {}

    session_id = get_session_id(payload)
    state = load_state(state_path)
    history = load_json_file(history_path, {"cleared_commits": {}})
    recorded: list[dict[str, Any]] = []

    for target_dir, trigger in targets:
        entry = record_repo_commit(target_dir, trigger, host, session_id, config, state, history)
        if entry:
            recorded.append(entry)

    if not recorded:
        return {}

    # Antigravity PostToolUse MUST NOT set overwriteResult (would replace tool output);
    # Stop / PreInvocation delivers the reminder instead.
    if host == "antigravity":
        save_state(state_path, state)
        return {}

    # Claude Code & Codex support hookSpecificOutput.additionalContext directly on PostToolUse
    reminded_for_session = state["reminded_stop"].setdefault(session_id, {})
    to_remind = [
        e for e in recorded if reminded_for_session.get(e["repo_root"]) != e["full_commit"]
    ]
    for e in to_remind:
        reminded_for_session[e["repo_root"]] = e["full_commit"]
    save_state(state_path, state)

    if not to_remind:
        return {}

    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": build_reminder_message(to_remind, mode="post_tool", config=config),
        }
    }


def matches_workspace(repo_root: str, cwd: str, workspaces: list[str]) -> bool:
    try:
        rr = Path(repo_root).resolve()
    except Exception:
        rr = Path(repo_root)
    candidates = [cwd, *workspaces]
    for c in candidates:
        if not c:
            continue
        try:
            cp = Path(c).resolve()
            if cp == rr or rr in cp.parents or cp in rr.parents:
                return True
        except Exception:
            continue
    return False


def handle_antigravity_stop(
    payload: dict[str, Any],
    config: dict[str, Any],
    state_path: Path,
) -> dict[str, Any]:
    # Never continue twice in the same turn or on abnormal stops
    if payload.get("continuationActive") is True:
        return {}
    term_reason = payload.get("terminationReason")
    if term_reason and term_reason != "NO_TOOL_CALL":
        return {}

    state = load_state(state_path)
    pending = state.get("pending") or {}
    if not pending:
        return {}

    session_id = get_session_id(payload)
    cwd = get_base_cwd(payload)
    workspaces = [w for w in (payload.get("workspacePaths") or []) if isinstance(w, str)]
    reminded_for_session = state["reminded_stop"].get(session_id) or {}

    matched: list[dict[str, Any]] = []
    for repo_root, entry in pending.items():
        relevant = (
            entry.get("session_id") == session_id
            or matches_workspace(repo_root, cwd, workspaces)
        )
        if not relevant:
            continue
        if reminded_for_session.get(repo_root) == entry.get("full_commit"):
            continue
        matched.append(entry)

    if not matched:
        return {}

    # Persist reminded state BEFORE returning continue so loops are impossible
    session_map = state["reminded_stop"].setdefault(session_id, {})
    for entry in matched:
        session_map[entry["repo_root"]] = entry["full_commit"]
    save_state(state_path, state)

    return {
        "decision": "continue",
        "reason": build_reminder_message(matched, mode="stop", config=config),
    }


def handle_antigravity_pre_invocation(
    payload: dict[str, Any],
    config: dict[str, Any],
    state_path: Path,
) -> dict[str, Any]:
    # Strictly gate on invocationNum == 0 so we never inject mid-turn
    if payload.get("invocationNum", 0) != 0:
        return {}

    state = load_state(state_path)
    pending = state.get("pending") or {}
    if not pending:
        return {}

    session_id = get_session_id(payload)
    sig = pending_signature(pending)
    if state["reminded_session"].get(session_id) == sig:
        return {}

    # Skip items already reminded via Stop in this exact session
    reminded_stop = state["reminded_stop"].get(session_id) or {}
    unreminded = [
        entry
        for repo_root, entry in pending.items()
        if reminded_stop.get(repo_root) != entry.get("full_commit")
    ]
    if not unreminded:
        state["reminded_session"][session_id] = sig
        save_state(state_path, state)
        return {}

    state["reminded_session"][session_id] = sig
    save_state(state_path, state)

    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": build_reminder_message(unreminded, mode="session", config=config)
                }
            }
        ]
    }


def handle_session_start(
    host: str,
    payload: dict[str, Any],
    config: dict[str, Any],
    state_path: Path,
) -> dict[str, Any]:
    state = load_state(state_path)
    pending = state.get("pending") or {}
    if not pending:
        return {}

    session_id = get_session_id(payload)
    sig = pending_signature(pending)
    if state["reminded_session"].get(session_id) == sig:
        return {}

    state["reminded_session"][session_id] = sig
    save_state(state_path, state)
    msg = build_reminder_message(list(pending.values()), mode="session", config=config)

    if host == "antigravity":
        return {"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}

    return {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": msg,
        }
    }


def cli_status(state_path: Path, as_json: bool) -> int:
    state = load_state(state_path)
    pending = state.get("pending") or {}
    if as_json:
        print(json.dumps(pending, ensure_ascii=False, indent=2))
        return 0
    if not pending:
        print("No pending KB sync items.")
        return 0
    print(f"Pending KB sync items ({len(pending)}):")
    for entry in pending.values():
        tag_part = f" [{entry['tag']}]" if entry.get("tag") else ""
        print(
            f"- {entry['repo_name']} ({entry['commit']}{tag_part}) "
            f"{entry['subject']} | {entry['recorded_at']} | {entry['repo_root']}"
        )
    return 0


def cli_clear(target: str, state_path: Path, history_path: Path) -> int:
    state = load_state(state_path)
    pending = state.get("pending") or {}
    history = load_json_file(history_path, {"cleared_commits": {}})
    cleared_map = history.setdefault("cleared_commits", {})

    if target == "__ALL__":
        count = len(pending)
        for repo_root, entry in pending.items():
            cleared_map[repo_root] = entry.get("full_commit", "")
        state["pending"] = {}
        state["reminded_stop"] = {}
        state["reminded_session"] = {}
        atomic_write_json(history_path, history)
        save_state(state_path, state)
        print(f"Cleared {count} pending KB sync item(s).")
        return 0

    norm_target = target.strip().lower()
    try:
        resolved_target = str(Path(os.path.expanduser(target)).resolve())
    except Exception:
        resolved_target = target

    matched_keys = [
        repo_root
        for repo_root, entry in pending.items()
        if entry.get("repo_name", "").lower() == norm_target or repo_root == resolved_target
    ]
    if not matched_keys:
        print(f"No pending item matched '{target}'.")
        return 0

    for repo_root in matched_keys:
        entry = pending.pop(repo_root)
        cleared_map[repo_root] = entry.get("full_commit", "")
    atomic_write_json(history_path, history)
    save_state(state_path, state)
    print(f"Cleared pending KB sync for: {', '.join(Path(k).name for k in matched_keys)}")
    return 0


def cli_record(repo_path: str, config: dict[str, Any], state_path: Path, history_path: Path) -> int:
    state = load_state(state_path)
    history = load_json_file(history_path, {"cleared_commits": {}})
    entry = record_repo_commit(repo_path, "manual", "cli", "manual", config, state, history)
    if not entry:
        print(f"Skipped '{repo_path}' (not a git repo, ignored, or commit already cleared).")
        return 0
    save_state(state_path, state)
    print(f"Recorded pending KB sync: {entry['repo_name']} ({entry['commit']}: {entry['subject']})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-agent deterministic KB sync hook")
    parser.add_argument("--host", choices=("antigravity", "claude", "codex"))
    parser.add_argument("--event", choices=("PostToolUse", "PreInvocation", "Stop", "SessionStart"))
    parser.add_argument("--status", action="store_true", help="List pending unsynced repositories")
    parser.add_argument("--json", action="store_true", help="Output --status as JSON")
    parser.add_argument("--clear", metavar="REPO", help="Clear a pending repository by name or path")
    parser.add_argument("--clear-all", action="store_true", help="Clear all pending repositories")
    parser.add_argument("--record", metavar="PATH", help="Manually record a git repository HEAD as pending")
    args = parser.parse_args()

    config_path, state_path, history_path = get_paths()
    config = load_config(config_path)

    if args.status:
        return cli_status(state_path, args.json)
    if args.clear_all:
        return cli_clear("__ALL__", state_path, history_path)
    if args.clear:
        return cli_clear(args.clear, state_path, history_path)
    if args.record:
        return cli_record(args.record, config, state_path, history_path)

    # Hook execution mode — strictly fail-open
    try:
        raw_stdin = sys.stdin.read()
        payload = json.loads(raw_stdin) if raw_stdin.strip() else {}
        if not isinstance(payload, dict):
            payload = {}

        host = args.host or "antigravity"
        event = args.event or str(payload.get("hookEventName") or payload.get("hook_event_name") or "")

        if event == "PostToolUse":
            result = handle_post_tool_use(host, payload, config, state_path, history_path)
        elif event == "Stop" and host == "antigravity":
            result = handle_antigravity_stop(payload, config, state_path)
        elif event == "PreInvocation" and host == "antigravity":
            result = handle_antigravity_pre_invocation(payload, config, state_path)
        elif event == "SessionStart":
            result = handle_session_start(host, payload, config, state_path)
        else:
            result = {}

        print(json.dumps(result, ensure_ascii=False))
    except Exception:
        print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
