import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parent.parent
HOOK_SCRIPT = REPO_ROOT / "scripts" / "kb-sync-hook.py"


def init_git_repo(path: Path, message: str = "init commit") -> str:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "Tester"], cwd=path, check=True)
    (path / "README.md").write_text(f"# {path.name}\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", message], cwd=path, check=True)
    return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=path, text=True).strip()


class TestKBSyncHook(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.kb_repo = self.base / "my-kb"
        self.app_repo = self.base / "demo-app"
        self.resume_repo = self.base / "resume"

        init_git_repo(self.kb_repo, "kb init")
        (self.kb_repo / "notes").mkdir(exist_ok=True)
        self.app_hash = init_git_repo(self.app_repo, "feat: add ssh session")
        init_git_repo(self.resume_repo, "resume init")

        self.config_path = self.base / "config.json"
        self.state_path = self.base / "pending.json"
        self.history_path = self.base / "history.json"

        self.config_path.write_text(
            json.dumps(
                {
                    "kb_path": str(self.kb_repo / "notes"),
                    "sync_targets": [
                        {"name": "Personal KB", "path": str(self.kb_repo / "notes"), "requires_confirm": False},
                        {"name": "Online Resume", "path": str(self.resume_repo / "resume-data.js"), "requires_confirm": True},
                    ],
                    "ignore_paths": [str(self.kb_repo), str(self.resume_repo)],
                    "ignore_names": ["resume"],
                }
            ),
            encoding="utf-8",
        )
        self.env = {
            **os.environ,
            "KB_SYNC_CONFIG": str(self.config_path),
            "KB_SYNC_STATE": str(self.state_path),
            "KB_SYNC_HISTORY": str(self.history_path),
        }

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_hook(self, host: str, event: str, payload: dict) -> dict:
        proc = subprocess.run(
            ["python3", str(HOOK_SCRIPT), "--host", host, "--event", event],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            env=self.env,
            check=True,
        )
        return json.loads(proc.stdout)

    def run_cli(self, *args: str) -> str:
        proc = subprocess.run(
            ["python3", str(HOOK_SCRIPT), *args],
            text=True,
            capture_output=True,
            env=self.env,
            check=True,
        )
        return proc.stdout

    def test_antigravity_post_tool_stop_and_no_loop(self) -> None:
        r1 = self.run_hook(
            "antigravity",
            "PostToolUse",
            {
                "conversationId": "conv-1",
                "cwd": str(self.app_repo),
                "toolCall": {"name": "run_command", "args": {"CommandLine": "git add . && git commit -m 'feat: done'"}},
            },
        )
        self.assertEqual(r1, {})
        self.assertTrue(self.state_path.exists())

        r2 = self.run_hook(
            "antigravity",
            "Stop",
            {
                "conversationId": "conv-1",
                "cwd": str(self.app_repo),
                "continuationActive": False,
                "terminationReason": "NO_TOOL_CALL",
            },
        )
        self.assertEqual(r2.get("decision"), "continue")
        self.assertIn("demo-app", r2.get("reason", ""))
        self.assertIn(self.app_hash, r2.get("reason", ""))

        # Second Stop with continuationActive=True must not loop
        r3 = self.run_hook(
            "antigravity",
            "Stop",
            {
                "conversationId": "conv-1",
                "cwd": str(self.app_repo),
                "continuationActive": True,
                "terminationReason": "NO_TOOL_CALL",
            },
        )
        self.assertEqual(r3, {})

        # Subsequent turn in same session for same commit must not re-nag
        r4 = self.run_hook(
            "antigravity",
            "Stop",
            {
                "conversationId": "conv-1",
                "cwd": str(self.app_repo),
                "continuationActive": False,
                "terminationReason": "NO_TOOL_CALL",
            },
        )
        self.assertEqual(r4, {})

        # PreInvocation in same session should also skip since Stop already reminded
        r5 = self.run_hook("antigravity", "PreInvocation", {"conversationId": "conv-1", "invocationNum": 0})
        self.assertEqual(r5, {})

    def test_antigravity_pre_invocation_new_session(self) -> None:
        self.run_cli("--record", str(self.app_repo))
        # Mid-turn invocationNum > 0 must be ignored
        self.assertEqual(
            self.run_hook("antigravity", "PreInvocation", {"conversationId": "conv-2", "invocationNum": 1}),
            {},
        )
        # First invocation of new session injects once
        r1 = self.run_hook("antigravity", "PreInvocation", {"conversationId": "conv-2", "invocationNum": 0})
        self.assertIn("injectSteps", r1)
        msg = r1["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("demo-app", msg)
        # Repeat in same session debounced
        self.assertEqual(
            self.run_hook("antigravity", "PreInvocation", {"conversationId": "conv-2", "invocationNum": 0}),
            {},
        )

    def test_claude_and_codex_hooks(self) -> None:
        r1 = self.run_hook(
            "claude",
            "PostToolUse",
            {
                "session_id": "claude-1",
                "cwd": str(self.base),
                "tool_input": {"command": f"cd {self.app_repo} && git push origin main"},
            },
        )
        self.assertEqual(r1["hookSpecificOutput"]["hookEventName"], "PostToolUse")
        self.assertIn("demo-app", r1["hookSpecificOutput"]["additionalContext"])

        r2 = self.run_hook("codex", "SessionStart", {"session_id": "codex-1", "cwd": str(self.base)})
        self.assertEqual(r2["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertIn("demo-app", r2["hookSpecificOutput"]["additionalContext"])

    def test_clear_deletes_state_and_dedups_history(self) -> None:
        self.run_cli("--record", str(self.app_repo))
        self.assertIn("demo-app", self.run_cli("--status"))

        out = self.run_cli("--clear", "DEMO-APP")
        self.assertIn("Cleared pending KB sync", out)
        self.assertFalse(self.state_path.exists())

        # Re-pushing the exact already-cleared commit must not re-trigger
        r = self.run_hook(
            "codex",
            "PostToolUse",
            {
                "session_id": "codex-2",
                "cwd": str(self.app_repo),
                "tool_input": {"command": "git push origin main"},
            },
        )
        self.assertEqual(r, {})
        self.assertFalse(self.state_path.exists())

        # Tagging a release on the same commit DOES trigger
        rt = self.run_hook(
            "codex",
            "PostToolUse",
            {
                "session_id": "codex-3",
                "cwd": str(self.app_repo),
                "tool_input": {"command": "git tag v1.0.0"},
            },
        )
        self.assertIn("hookSpecificOutput", rt)

    def test_ignores_meta_repos_errors_and_readonly_git(self) -> None:
        for repo in (self.kb_repo, self.resume_repo):
            r = self.run_hook(
                "claude",
                "PostToolUse",
                {"session_id": "s-meta", "cwd": str(repo), "tool_input": {"command": "git commit -m 'sync'"}},
            )
            self.assertEqual(r, {})

        r_err = self.run_hook(
            "antigravity",
            "PostToolUse",
            {
                "conversationId": "c-err",
                "cwd": str(self.app_repo),
                "error": "exit status 1",
                "toolCall": {"name": "run_command", "args": {"CommandLine": "git commit -m 'fail'"}},
            },
        )
        self.assertEqual(r_err, {})

        for cmd in (
            "git status",
            "git log -1",
            "git diff",
            "git tag -l",
            "git tag -d v0.1",
            "git push --dry-run",
            "git commit --dry-run",
            'echo "git commit -m fake"',
        ):
            r = self.run_hook(
                "codex",
                "PostToolUse",
                {"session_id": "s-ro", "cwd": str(self.app_repo), "tool_input": {"command": cmd}},
            )
            self.assertEqual(r, {}, f"Unexpected trigger for: {cmd}")

        self.assertFalse(self.state_path.exists())


if __name__ == "__main__":
    unittest.main()
