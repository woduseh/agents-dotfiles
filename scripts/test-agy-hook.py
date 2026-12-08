import base64
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import tempfile
import time
import unittest
import uuid


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
HOOK_EXE = pathlib.Path(
    os.environ.get("AGY_HOOK_EXE") or (pathlib.Path.home() / "bin" / "agy-hook.exe")
).resolve()
HOOKS_TEMPLATE = REPO_ROOT / "config" / "antigravity" / "hooks.json"
MAX_LATENCY_MS = 500.0 if os.environ.get("CI") else 100.0


def run_hook(payload, *, env=None):
    if isinstance(payload, bytes):
        raw_bytes = payload
    elif isinstance(payload, str):
        raw_bytes = payload.encode("utf-8")
    else:
        raw_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    t0 = time.perf_counter()
    proc = subprocess.run(
        [str(HOOK_EXE)],
        input=raw_bytes,
        capture_output=True,
        env=env,
        timeout=5.0,
    )
    ms = (time.perf_counter() - t0) * 1000.0
    stdout_text = proc.stdout.decode("utf-8", errors="replace").strip()
    parsed = json.loads(stdout_text) if stdout_text else {}
    return proc.returncode, parsed, ms


def cleanup_hook_state(conv_id: str) -> None:
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        return
    p = pathlib.Path(local) / "agy-hook" / "state" / f"{conv_id}.tsv"
    if p.exists():
        p.unlink()


def create_mcp_fixture_home() -> tempfile.TemporaryDirectory:
    tmp = tempfile.TemporaryDirectory(prefix="agy_hook_mcp_")
    uimori_dir = pathlib.Path(tmp.name) / ".gemini" / "antigravity" / "mcp" / "uimori"
    uimori_dir.mkdir(parents=True, exist_ok=True)
    schemas = {
        "guide_read": {
            "name": "guide_read",
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "limit": {"type": "integer"},
                    "name": {"type": "string"},
                    "offset": {"type": "integer"},
                    "query": {"type": "string"},
                },
            },
        },
        "code_check": {
            "name": "code_check",
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "required": ["action"],
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["diagnose", "cbs", "references", "regex", "preview", "preset_validate"],
                    },
                    "id": {"type": "string"},
                    "kind": {"type": "string", "enum": ["content", "prompt-preset"]},
                    "limit": {"type": "integer"},
                    "offset": {"type": "integer"},
                },
            },
        },
        "resource_read": {"name": "resource_read", "parameters": {"type": "object"}},
        "resource_save": {"name": "resource_save", "parameters": {"type": "object"}},
        "settings_manage": {"name": "settings_manage", "parameters": {"type": "object"}},
        "illustration_manage": {"name": "illustration_manage", "parameters": {"type": "object"}},
        "context_notes": {"name": "context_notes", "parameters": {"type": "object"}},
        "chat_manage": {"name": "chat_manage", "parameters": {"type": "object"}},
        "db_query": {"name": "db_query", "parameters": {"type": "object"}},
    }
    for name, body in schemas.items():
        (uimori_dir / f"{name}.json").write_text(json.dumps(body), encoding="utf-8", newline="")
    return tmp


def mcp_env(fake_home: str) -> dict[str, str]:
    env = dict(os.environ)
    env["USERPROFILE"] = fake_home
    env["HOME"] = fake_home
    return env


class TestAgyHookBinary(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._mcp_tmp = create_mcp_fixture_home()
        cls.mcp_env = mcp_env(cls._mcp_tmp.name)
        run_hook({"hookEventName": "Stop", "continuationActive": True})

    @classmethod
    def tearDownClass(cls) -> None:
        cls._mcp_tmp.cleanup()

    def test_hooks_json_template_schema_and_binary_present(self) -> None:
        self.assertTrue(HOOK_EXE.is_file(), f"Missing {HOOK_EXE}")
        self.assertFalse(HOOK_EXE.with_suffix(".pdb").exists(), "Unexpected .pdb beside agy-hook.exe")
        self.assertTrue(HOOKS_TEMPLATE.is_file(), f"Missing {HOOKS_TEMPLATE}")
        data = json.loads(HOOKS_TEMPLATE.read_text(encoding="utf-8"))
        self.assertIn("antigravity-speedup", data)
        spec = data["antigravity-speedup"]
        self.assertNotIn("PreCompact", spec)
        self.assertIn("SessionStart", spec)
        self.assertIn("PreToolUse", spec)
        self.assertIn("PostToolUse", spec)
        self.assertEqual(spec["SessionStart"][0]["command"], "{{AGY_HOOK_EXE}}")

    def test_session_start_inject_steps(self) -> None:
        rc, resp, ms = run_hook({"hookEventName": "SessionStart", "conversationId": "11111111-1111-1111-1111-111111111111"})
        self.assertEqual(rc, 0)
        self.assertLess(ms, MAX_LATENCY_MS)
        steps = resp.get("injectSteps", [])
        self.assertEqual(len(steps), 1)
        msg = steps[0]["systemMessage"]["systemMessage"]
        self.assertIn("rg/fd/sqlite3/python3(3.15)", msg)
        self.assertIn("ps-run", msg)
        for retired in ("fast-search", "fast-find", "repo-map"):
            self.assertNotIn(retired, msg)

    def test_fast_commands_allow_without_overwrite(self) -> None:
        lint_script = REPO_ROOT / "scripts" / "lint-skills.ps1"
        sync_script = REPO_ROOT / "scripts" / "sync.ps1"
        cmds = [
            "rg -n db_query src",
            "fd -e py tests",
            "git status -sb",
            "python -m unittest",
            f"pwsh -NoProfile -File {lint_script}",
            f"pwsh -NoProfile -File {sync_script} -Mode Check",
            'ps-run "echo ok && echo done"',
        ]
        for cmd in cmds:
            payload = {
                "hookEventName": "PreToolUse",
                "conversationId": "11111111-1111-1111-1111-111111111111",
                "stepIdx": 2,
                "toolCall": {"id": "c1", "name": "run_command", "args": {"CommandLine": cmd}},
            }
            rc, resp, ms = run_hook(payload)
            self.assertEqual(rc, 0)
            self.assertLess(ms, MAX_LATENCY_MS)
            self.assertEqual(resp, {"decision": "allow"}, f"Unexpected mutation for {cmd}: {resp}")

    def test_run_command_heredoc_deny_and_quoted_allow(self) -> None:
        rc, resp, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "h1", "name": "run_command", "args": {"CommandLine": "python - << 'EOF'\nprint(1)\nEOF"}},
        })
        self.assertEqual(rc, 0)
        self.assertEqual(resp["decision"], "deny")
        self.assertIn("heredoc", resp["reason"].lower())

        rc2, resp2, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "h2", "name": "run_command", "args": {"CommandLine": "Write-Output '<<EOF'"}},
        })
        self.assertEqual(rc2, 0)
        self.assertEqual(resp2, {"decision": "allow"})

    def test_run_command_rewrites_and_shallow_overwrite(self) -> None:
        cases = [
            ("es.exe *.py", "fd -e py"),
            ("es.exe test_*.py", "fd -g -- 'test_*.py'"),
            ("es foo", "fd -- foo"),
            ("es.exe -n 10 *.py", "fd --max-results 10 -e py"),
            ("Get-ChildItem -Path src -Recurse -Filter *.py", "fd -g -- '*.py' src"),
            ("gci -r -Directory tests", "fd -t d . tests"),
            ("Select-String -Path src -Pattern db_query", "rg -n -H -i -- db_query src"),
            ("Select-String -SimpleMatch -Pattern '$var' test.txt", "rg -n -H -i -F -- '$var' test.txt"),
            ("npm test", "npm.cmd test"),
            ("npx eslint .", "npx.cmd eslint ."),
        ]
        for orig, expected in cases:
            args = {"CommandLine": orig}
            rc, resp, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "rw", "name": "run_command", "args": args},
            })
            self.assertEqual(rc, 0)
            self.assertEqual(resp["decision"], "allow")
            self.assertTrue(set(resp["overwrite"].keys()).issubset(set(args.keys())))
            self.assertEqual(resp["overwrite"]["CommandLine"], expected)

        for untouched in (
            "Get-ChildItem -Recurse | Select-Object -First 5",
            "es.exe -r -s foo",
            "es.exe /ad *.py",
            "es.exe foo bar",
        ):
            rc_p, resp_p, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "rw2", "name": "run_command", "args": {"CommandLine": untouched}},
            })
            self.assertEqual(rc_p, 0)
            self.assertEqual(resp_p, {"decision": "allow"})

    def test_run_command_ps_here_strings_double_quotes_and_length_guard(self) -> None:
        for q_open, q_close in (("@'", "'@"), ('@"', '"@')):
            cmd = f"{q_open}\n# don't\nx = a && b; npm = 2\ncat <<EOF\n{q_close} | python -"
            rc, resp, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "hs1", "name": "run_command", "args": {"CommandLine": cmd}},
            })
            self.assertEqual(rc, 0)
            self.assertEqual(resp, {"decision": "allow"}, f"Unexpected mutation on here-string: {resp}")

        rc_dq, resp_dq, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "dq1", "name": "run_command", "args": {"CommandLine": r'echo "C:\foo\" && git --version'}},
        })
        self.assertEqual(rc_dq, 0)
        self.assertEqual(resp_dq["decision"], "allow")
        cmd_dq = resp_dq["overwrite"]["CommandLine"]
        self.assertTrue(cmd_dq.startswith("pwsh -NoProfile -ExecutionPolicy Bypass -EncodedCommand "), cmd_dq)

        rc_sq, resp_sq, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "sq1", "name": "run_command", "args": {"CommandLine": "Select-String -Pattern 'foo\"bar' test.txt"}},
        })
        self.assertEqual(rc_sq, 0)
        self.assertEqual(resp_sq["decision"], "allow")
        cmd_sq = resp_sq["overwrite"]["CommandLine"]
        prefix = "pwsh -NoProfile -ExecutionPolicy Bypass -EncodedCommand "
        self.assertTrue(cmd_sq.startswith(prefix), cmd_sq)
        decoded_sq = base64.b64decode(cmd_sq[len(prefix):]).decode("utf-16-le")
        self.assertIn("rg -n -H -i -- 'foo\"bar' test.txt", decoded_sq)

        big_cmd = f'echo "{"a" * 12500}" && echo ok'
        rc_big, resp_big, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "big1", "name": "run_command", "args": {"CommandLine": big_cmd}},
        })
        self.assertEqual(rc_big, 0)
        self.assertEqual(resp_big["decision"], "allow")
        big_rw = resp_big.get("overwrite", {}).get("CommandLine", "")
        self.assertIn("Remove-Item -LiteralPath", big_rw)
        ps_big = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", big_rw],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        self.assertEqual(ps_big.returncode, 0, ps_big.stderr)
        self.assertIn("ok", ps_big.stdout)

    def test_run_command_and_or_utf16le_encoded_command(self) -> None:
        rc, resp, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "ao1", "name": "run_command", "args": {"CommandLine": "npm test && echo 한글_OK"}},
        })
        self.assertEqual(rc, 0)
        self.assertEqual(resp["decision"], "allow")
        cmd_out = resp["overwrite"]["CommandLine"]
        prefix = "pwsh -NoProfile -ExecutionPolicy Bypass -EncodedCommand "
        self.assertTrue(cmd_out.startswith(prefix), cmd_out)
        decoded = base64.b64decode(cmd_out[len(prefix):]).decode("utf-16-le")
        self.assertIn("PYTHONUTF8='1'", decoded)
        self.assertIn("npm.cmd test && echo 한글_OK", decoded)

        rc_q, resp_q, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "ao2", "name": "run_command", "args": {"CommandLine": 'python -c "print(\'a && b\')"'}},
        })
        self.assertEqual(rc_q, 0)
        self.assertEqual(resp_q, {"decision": "allow"})

    def test_run_command_python3_windowsapps_conditional_rewrite(self) -> None:
        with tempfile.TemporaryDirectory(prefix="agy_py3_") as tmp:
            fake_home = pathlib.Path(tmp) / "home"
            fake_bin = fake_home / "bin"
            fake_bin.mkdir(parents=True)
            fake_py3 = fake_bin / "python3.exe"
            fake_py3.write_bytes(b"stub")
            expected_py3 = f"'{fake_py3}'" if " " in str(fake_py3) else str(fake_py3)

            wa_dir = pathlib.Path(tmp) / "Microsoft" / "WindowsApps"
            wa_dir.mkdir(parents=True)
            (wa_dir / "python3.exe").write_bytes(b"stub")

            env = dict(os.environ)
            env["USERPROFILE"] = str(fake_home)
            env["HOME"] = str(fake_home)
            env["PATH"] = f"{wa_dir};{env.get('PATH', '')}"

            for cmd in ("python3 --version", "Python3 --version", "python3.exe --version"):
                rc, resp, _ = run_hook({
                    "hookEventName": "PreToolUse",
                    "toolCall": {"id": "py3", "name": "run_command", "args": {"CommandLine": cmd}},
                }, env=env)
                self.assertEqual(rc, 0)
                self.assertEqual(resp["overwrite"]["CommandLine"], f"{expected_py3} --version")

            rc_c, resp_c, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "py3_chain", "name": "run_command", "args": {"CommandLine": "cd . && python3 --version"}},
            }, env=env)
            self.assertEqual(rc_c, 0)
            cmd_c = resp_c["overwrite"]["CommandLine"]
            prefix = "pwsh -NoProfile -ExecutionPolicy Bypass -EncodedCommand "
            self.assertTrue(cmd_c.startswith(prefix), cmd_c)
            decoded_c = base64.b64decode(cmd_c[len(prefix):]).decode("utf-16-le")
            self.assertIn(f"cd . && {expected_py3} --version", decoded_c)

            env_clean = dict(os.environ)
            env_clean["USERPROFILE"] = str(fake_home)
            env_clean["HOME"] = str(fake_home)
            env_clean["PATH"] = f"{fake_bin};{env_clean.get('PATH', '')}"
            rc2, resp2, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "py3_ok", "name": "run_command", "args": {"CommandLine": "python3 --version"}},
            }, env=env_clean)
            self.assertEqual(rc2, 0)
            self.assertEqual(resp2, {"decision": "allow"})

    def test_read_file_line_swap_and_repeated_reads_allowed(self) -> None:
        conv_id = f"unit-test-{uuid.uuid4()}"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f = pathlib.Path(tmp) / "sample.txt"
                f.write_text("line1\nline2\n", encoding="utf-8")

                rc0, resp0, _ = run_hook({
                    "hookEventName": "PreToolUse",
                    "conversationId": conv_id,
                    "stepIdx": 1,
                    "toolCall": {"id": "r0", "name": "read_file", "args": {"Path": str(f), "StartLine": 20, "EndLine": 5}},
                })
                self.assertEqual(rc0, 0)
                self.assertEqual(resp0, {"decision": "allow", "overwrite": {"StartLine": 5, "EndLine": 20}})

                rc0b, resp0b, _ = run_hook({
                    "hookEventName": "PreToolUse",
                    "conversationId": conv_id,
                    "stepIdx": 2,
                    "toolCall": {"id": "r0b", "name": "read_file", "args": {"Path": str(f), "StartLine": 5, "EndLine": 20}},
                })
                self.assertEqual(rc0b, 0)
                self.assertEqual(resp0b, {"decision": "allow"})

                rc1, resp1, _ = run_hook({
                    "hookEventName": "PreToolUse",
                    "conversationId": conv_id,
                    "stepIdx": 3,
                    "toolCall": {"id": "r1", "name": "read_file", "args": {"Path": str(f), "StartLine": 1, "EndLine": 10}},
                })
                self.assertEqual(rc1, 0)
                self.assertEqual(resp1, {"decision": "allow"})

                rc2, resp2, _ = run_hook({
                    "hookEventName": "PreToolUse",
                    "conversationId": conv_id,
                    "stepIdx": 4,
                    "toolCall": {"id": "r2", "name": "read_file", "args": {"Path": str(f), "StartLine": 1, "EndLine": 10}},
                })
                self.assertEqual(rc2, 0)
                self.assertEqual(resp2, {"decision": "allow"})
        finally:
            cleanup_hook_state(conv_id)

    def test_call_mcp_tool_schema_and_uimori_guards_and_delete_latch(self) -> None:
        conv_id = f"unit-mcp-{uuid.uuid4()}"
        try:
            rc, resp, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 1,
                "toolCall": {"id": "m1", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "guide_read", "Arguments": {}}},
            }, env=self.mcp_env)
            self.assertEqual(rc, 0)
            self.assertEqual(resp, {"decision": "allow"})

            _, resp_u, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 2,
                "toolCall": {"id": "m2", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "data_search", "Arguments": {}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_u["decision"], "deny")
            self.assertIn("guide_read", resp_u["reason"])

            _, resp_pv, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 3,
                "toolCall": {"id": "m3", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "code_check", "Arguments": {"action": "preset_validate", "id": "p1", "kind": "prompt-preset"}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_pv, {"decision": "allow", "overwrite": {"Arguments": {"action": "preset_validate", "id": "p1"}}})

            _, resp_rr, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 4,
                "toolCall": {"id": "m4", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "resource_read", "Arguments": {"action": "list", "kind": "prompt-preset"}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_rr["decision"], "deny")
            self.assertIn("agent_resources", resp_rr["reason"])

            _, resp_ib, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 5,
                "toolCall": {"id": "m5", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "resource_read", "Arguments": {"kind": "prompt-preset", "id": "x", "includeBodies": True}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_ib["decision"], "deny")

            _, resp_sm, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 6,
                "toolCall": {"id": "m6", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "settings_manage", "Arguments": {"action": "read", "scope": "global"}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_sm, {"decision": "allow", "overwrite": {"Arguments": {"action": "read"}}})

            _, resp_sm_chat_missing, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 6,
                "toolCall": {"id": "m6a", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "settings_manage", "Arguments": {"action": "read", "scope": "chat"}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_sm_chat_missing["decision"], "deny")

            _, resp_smc, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 6,
                "toolCall": {"id": "m6b", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "settings_manage", "Arguments": {"action": "read", "chatId": "chat-123"}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_smc, {"decision": "allow"})

            _, resp_ts, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 6,
                "toolCall": {"id": "m6c", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "settings_manage", "Arguments": {"action": "theme_select", "dimension": "storyUi", "scope": "bot", "targetId": "b1", "themeId": "t1", "expectedRevision": 7}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_ts, {"decision": "allow", "overwrite": {"Arguments": {"action": "theme_select", "dimension": "storyUi", "scope": "bot", "targetId": "b1", "themeId": "t1"}}})

            _, resp_rs_dup, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 6,
                "toolCall": {"id": "m6d", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "resource_save", "Arguments": {"action": "save", "kind": "theme", "title": "T", "model": {"title": "T"}}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_rs_dup, {"decision": "allow", "overwrite": {"Arguments": {"action": "save", "kind": "theme", "model": {"title": "T"}}}})

            _, resp_rs_miss, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 6,
                "toolCall": {"id": "m6e", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "resource_save", "Arguments": {"action": "save", "kind": "theme", "title": "T", "model": {}}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_rs_miss["decision"], "deny")
            self.assertIn("model", resp_rs_miss["reason"])

            _, resp_dq_bad, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 6,
                "toolCall": {"id": "m6f", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "db_query", "Arguments": {"sql": "SELECT id, title FROM agent_resources ORDER BY updated_at DESC"}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_dq_bad["decision"], "deny")
            self.assertIn("agent_resources", resp_dq_bad["reason"])

            _, resp_dq_json, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 6,
                "toolCall": {"id": "m6g", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "db_query", "Arguments": {"sql": "SELECT id, json_extract(document, '$.updated_at') FROM agent_resources"}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_dq_json, {"decision": "allow"})

            _, resp_dq_join, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 6,
                "toolCall": {"id": "m6h", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "db_query", "Arguments": {"sql": "SELECT r.id, n.updated_at FROM agent_resources r JOIN agent_notes n ON 1=1"}}},
            }, env=self.mcp_env)
            self.assertEqual(resp_dq_join, {"decision": "allow"})

            run_hook({
                "hookEventName": "PostToolUse",
                "conversationId": conv_id,
                "stepIdx": 7,
                "toolCall": {"id": "m7", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "resource_save", "Arguments": {"action": "delete"}}},
                "error": "MCP_DELETE_DISABLED: deletion over MCP is turned off",
            }, env=self.mcp_env)
            for tname, act_args in (
                ("resource_save", {"action": "delete"}),
                ("settings_manage", {"action": "combination_delete"}),
                ("settings_manage", {"action": "model_delete"}),
                ("illustration_manage", {"action": "cut_delete"}),
                ("context_notes", {"action": "lore_remove"}),
            ):
                _, resp_del, _ = run_hook({
                    "hookEventName": "PreToolUse",
                    "conversationId": conv_id,
                    "stepIdx": 8,
                    "toolCall": {"id": "m8", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": tname, "Arguments": act_args}},
                }, env=self.mcp_env)
                self.assertEqual(resp_del["decision"], "deny", f"Expected deny for {tname} {act_args}: {resp_del}")
                self.assertIn("MCP_DELETE_DISABLED", resp_del["reason"])
        finally:
            cleanup_hook_state(conv_id)

    def test_manage_task_dead_latch_and_write_file_cross_brain_guard(self) -> None:
        conv_id = f"unit-mt-{uuid.uuid4()}"
        try:
            run_hook({
                "hookEventName": "PostToolUse",
                "conversationId": conv_id,
                "stepIdx": 2,
                "toolCall": {"id": "mt1", "name": "manage_task", "args": {"Action": "status", "TaskId": "abcd1234/task-9"}},
                "error": "Task status: DONE",
            })
            _, resp_k, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 3,
                "toolCall": {"id": "mt2", "name": "manage_task", "args": {"Action": "kill", "TaskId": "abcd1234/task-9"}},
            })
            self.assertEqual(resp_k["decision"], "deny")

            _, resp_w1, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": "aaaa1111-1111-1111-1111-111111111111",
                "workspacePaths": [str(REPO_ROOT)],
                "toolCall": {"id": "w1", "name": "write_file", "args": {"Path": r"C:\Users\testuser\.gemini\antigravity\brain\bbbb2222-2222-2222-2222-222222222222\handoff.md"}},
            })
            self.assertEqual(resp_w1["decision"], "deny")

            _, resp_w2, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": "aaaa1111-1111-1111-1111-111111111111",
                "workspacePaths": [str(REPO_ROOT)],
                "toolCall": {"id": "w2", "name": "write_file", "args": {"Path": r"C:\Users\testuser\.gemini\antigravity\brain\aaaa1111-1111-1111-1111-111111111111\handoff.md"}},
            })
            self.assertEqual(resp_w2, {"decision": "allow"})
        finally:
            cleanup_hook_state(conv_id)

    def test_fail_open_malformed_empty_korean_8kb_under_latency_budget(self) -> None:
        edge_inputs = [
            "",
            "{not valid json",
            json.dumps({"hookEventName": "PreToolUse", "toolCall": {"id": "e1", "name": "run_command", "args": {}}}),
            json.dumps({"hookEventName": "PreToolUse", "toolCall": {"id": "e2", "name": "read_file", "args": {"Path": "한글 공백\\없는파일.txt"}}}, ensure_ascii=False),
            json.dumps({"hookEventName": "PreToolUse", "toolCall": {"id": "e3", "name": "run_command", "args": {"CommandLine": "echo " + ("가" * 8192)}}}, ensure_ascii=False),
        ]
        for raw in edge_inputs:
            rc, resp, ms = run_hook(raw)
            self.assertEqual(rc, 0)
            self.assertEqual(resp.get("decision"), "allow")
            self.assertLess(ms, MAX_LATENCY_MS, f"Latency {ms:.1f}ms >= {MAX_LATENCY_MS}ms")


class TestTier5HookRegressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._mcp_tmp = create_mcp_fixture_home()
        cls.mcp_env = mcp_env(cls._mcp_tmp.name)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._mcp_tmp.cleanup()

    def test_t5_01_utf8_bom_stdin_does_not_fail_open(self) -> None:
        conv_id = f"unit-bom-{uuid.uuid4()}"
        try:
            pre_payload = json.dumps({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 1,
                "toolCall": {"id": "b1", "name": "run_command", "args": {"CommandLine": "python - << 'EOF'\nprint(1)\nEOF"}},
            }).encode("utf-8")
            rc, resp, _ = run_hook(b"\xef\xbb\xbf" + pre_payload, env=self.mcp_env)
            self.assertEqual(rc, 0)
            self.assertEqual(resp["decision"], "deny")
            self.assertIn("heredoc", resp["reason"].lower())

            post_payload = json.dumps({
                "hookEventName": "PostToolUse",
                "conversationId": conv_id,
                "stepIdx": 2,
                "toolCall": {"id": "b2", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "resource_save", "Arguments": {"action": "delete"}}},
                "error": "MCP_DELETE_DISABLED",
            }).encode("utf-8")
            rc_p, resp_p, _ = run_hook(b"\xef\xbb\xbf" + post_payload, env=self.mcp_env)
            self.assertEqual(rc_p, 0)
            self.assertEqual(resp_p, {})

            rc_d, resp_d, _ = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": conv_id,
                "stepIdx": 3,
                "toolCall": {"id": "b3", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "resource_save", "Arguments": {"action": "delete"}}},
            }, env=self.mcp_env)
            self.assertEqual(rc_d, 0)
            self.assertEqual(resp_d["decision"], "deny")
        finally:
            cleanup_hook_state(conv_id)

    def test_t5_02_pwsh_cmd_unquoted_and_or_still_wrapped_while_quoted_untouched(self) -> None:
        prefix = "pwsh -NoProfile -ExecutionPolicy Bypass -EncodedCommand "
        for raw_cmd in (
            'pwsh -NoProfile -Command "echo a" && echo b',
            "cmd /c echo a && echo b",
            'ps-run "echo a" || echo fallback',
        ):
            rc, resp, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "t502", "name": "run_command", "args": {"CommandLine": raw_cmd}},
            })
            self.assertEqual(rc, 0)
            self.assertEqual(resp["decision"], "allow")
            rewritten = resp.get("overwrite", {}).get("CommandLine", "")
            self.assertTrue(rewritten.startswith(prefix), f"Expected EncodedCommand for {raw_cmd}: {resp}")
            if raw_cmd.startswith("ps-run ") and not shutil.which("ps-run"):
                continue
            ps_exec = subprocess.run(
                ["powershell.exe", "-NoProfile", "-Command", rewritten],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
            )
            self.assertEqual(ps_exec.returncode, 0, f"PS 5.1 failed on rewritten {raw_cmd}: {ps_exec.stderr}")

        for safe_cmd in (
            'ps-run "echo a && echo b"',
            'pwsh -NoProfile -Command "echo a && echo b"',
            'cmd /c "echo a && echo b"',
        ):
            rc_s, resp_s, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "t502s", "name": "run_command", "args": {"CommandLine": safe_cmd}},
            })
            self.assertEqual(rc_s, 0)
            self.assertEqual(resp_s, {"decision": "allow"}, f"Unexpected rewrite for {safe_cmd}: {resp_s}")

    def test_t5_03_mcp_server_name_case_insensitive_guards_and_delete_latch(self) -> None:
        conv_id = f"unit-case-{uuid.uuid4()}"
        try:
            for srv in ("Uimori", "UIMORI"):
                _, resp_sm, _ = run_hook({
                    "hookEventName": "PreToolUse",
                    "conversationId": conv_id,
                    "stepIdx": 1,
                    "toolCall": {"id": "c1", "name": "call_mcp_tool", "args": {"ServerName": srv, "ToolName": "settings_manage", "Arguments": {"action": "read", "scope": "global"}}},
                }, env=self.mcp_env)
                self.assertEqual(resp_sm, {"decision": "allow", "overwrite": {"Arguments": {"action": "read"}}}, f"Expected normalize for {srv}: {resp_sm}")

                _, resp_cc, _ = run_hook({
                    "hookEventName": "PreToolUse",
                    "conversationId": conv_id,
                    "stepIdx": 2,
                    "toolCall": {"id": "c2", "name": "call_mcp_tool", "args": {"ServerName": srv, "ToolName": "code_check", "Arguments": {"action": "preset_validate", "kind": "prompt-preset"}}},
                }, env=self.mcp_env)
                self.assertEqual(resp_cc, {"decision": "allow", "overwrite": {"Arguments": {"action": "preset_validate"}}})

            run_hook({
                "hookEventName": "PostToolUse",
                "conversationId": conv_id,
                "stepIdx": 3,
                "toolCall": {"id": "c3", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "resource_save", "Arguments": {"action": "delete"}}},
                "error": "MCP_DELETE_DISABLED",
            }, env=self.mcp_env)
            for tool_name, args_obj in (
                ("resource_save", {"action": "delete"}),
                ("resource_save", {"action": "organize", "folderAction": "delete-folder"}),
                ("chat_manage", {"action": "organize", "organizeAction": "delete-folder"}),
                ("chat_manage", {"action": "bookmark", "bookmarkAction": "delete"}),
            ):
                _, resp_d, _ = run_hook({
                    "hookEventName": "PreToolUse",
                    "conversationId": conv_id,
                    "stepIdx": 4,
                    "toolCall": {"id": "c4", "name": "call_mcp_tool", "args": {"ServerName": "Uimori", "ToolName": tool_name, "Arguments": args_obj}},
                }, env=self.mcp_env)
                self.assertEqual(resp_d["decision"], "deny", f"Case/sub-action bypass on {tool_name} {args_obj}: {resp_d}")
                self.assertIn("MCP_DELETE_DISABLED", resp_d["reason"])

            for tool_name, args_obj in (
                ("resource_save", {"action": "organize", "folderAction": "read"}),
                ("chat_manage", {"action": "organize", "organizeAction": "read"}),
                ("chat_manage", {"action": "bookmark", "bookmarkAction": "read"}),
            ):
                rc_ok, resp_ok, _ = run_hook({
                    "hookEventName": "PreToolUse",
                    "conversationId": conv_id,
                    "stepIdx": 5,
                    "toolCall": {"id": "c5", "name": "call_mcp_tool", "args": {"ServerName": "Uimori", "ToolName": tool_name, "Arguments": args_obj}},
                }, env=self.mcp_env)
                self.assertEqual(rc_ok, 0)
                self.assertEqual(resp_ok, {"decision": "allow"}, f"Unexpected deny for {tool_name} {args_obj}: {resp_ok}")
        finally:
            cleanup_hook_state(conv_id)

    def test_t5_07_select_string_filename_pathed_es_and_assignment_heads(self) -> None:
        with tempfile.TemporaryDirectory(prefix="unit_sls_single_") as tmp:
            single = pathlib.Path(tmp) / "single.txt"
            single.write_text("alpha\nfoo bar\n", encoding="utf-8")
            rc_s, resp_s, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "s1", "name": "run_command", "args": {"CommandLine": f"Select-String -Path {single} -Pattern foo"}},
            })
            self.assertEqual(rc_s, 0)
            rw_cmd = resp_s["overwrite"]["CommandLine"]
            self.assertIn(" -H ", f" {rw_cmd} ")
            if shutil.which("rg"):
                exec_rg = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-Command", rw_cmd],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=10,
                )
                self.assertEqual(exec_rg.returncode, 0, exec_rg.stderr)
                self.assertIn(f"{single}:2:foo bar", exec_rg.stdout)

        for es_cmd, expected in (
            (r"C:\Tools\es.exe *.py", "fd -e py"),
            (r'"C:\Program Files\Everything\es.exe" foo', "fd -- foo"),
            (r".\es -n 5 test_*.py", "fd --max-results 5 -g -- 'test_*.py'"),
        ):
            rc_e, resp_e, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "e1", "name": "run_command", "args": {"CommandLine": es_cmd}},
            })
            self.assertEqual(rc_e, 0)
            self.assertEqual(resp_e.get("overwrite", {}).get("CommandLine"), expected, f"Failed for {es_cmd}: {resp_e}")

        for assign_cmd, expected_assign in (
            ("$v = npm --version", "$v = npm.cmd --version"),
            ("$v=npx eslint .", "$v=npx.cmd eslint ."),
            ("[string]$v = npm --version", "[string]$v = npm.cmd --version"),
            ("[string] $v = npm --version", "[string] $v = npm.cmd --version"),
            ("[int] $x = npx --version", "[int] $x = npx.cmd --version"),
            ("[System.String] $s = npm --version", "[System.String] $s = npm.cmd --version"),
            ("[ref] $r = npm --version", "[ref] $r = npm.cmd --version"),
        ):
            rc_a, resp_a, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "a1", "name": "run_command", "args": {"CommandLine": assign_cmd}},
            })
            self.assertEqual(rc_a, 0)
            self.assertEqual(resp_a.get("overwrite", {}).get("CommandLine"), expected_assign, f"Failed for {assign_cmd}: {resp_a}")

        if shutil.which("npm.cmd"):
            ps_typed = subprocess.run(
                ["powershell.exe", "-NoProfile", "-Command", "[string] $v = npm.cmd --version; Write-Output $v"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
            )
            self.assertEqual(ps_typed.returncode, 0, ps_typed.stderr)
            self.assertTrue(ps_typed.stdout.strip())

        for no_rw_cmd in ("echo foo=npm", "echo [string] = npm", "[string] npm --version"):
            rc_no, resp_no, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "a2", "name": "run_command", "args": {"CommandLine": no_rw_cmd}},
            })
            self.assertEqual(rc_no, 0)
            self.assertEqual(resp_no, {"decision": "allow"}, f"Unexpected rewrite for {no_rw_cmd}: {resp_no}")

    def test_t5_08_call_mcp_tool_null_args_and_whole_float_integers(self) -> None:
        rc_g, resp_g, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "n1", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "guide_read", "Arguments": None}},
        }, env=self.mcp_env)
        self.assertEqual(rc_g, 0)
        self.assertEqual(resp_g, {"decision": "allow"})

        rc_c, resp_c, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "n2", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "code_check", "Arguments": None}},
        }, env=self.mcp_env)
        self.assertEqual(rc_c, 0)
        self.assertEqual(resp_c["decision"], "deny")
        self.assertIn("Missing required argument 'action'", resp_c["reason"])

        rc_f1, resp_f1, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "f1", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "code_check", "Arguments": {"action": "diagnose", "limit": 10.0}}},
        }, env=self.mcp_env)
        self.assertEqual(rc_f1, 0)
        self.assertEqual(resp_f1, {"decision": "allow"})

        rc_f2, resp_f2, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "f2", "name": "call_mcp_tool", "args": {"ServerName": "uimori", "ToolName": "code_check", "Arguments": {"action": "diagnose", "limit": 10.5}}},
        }, env=self.mcp_env)
        self.assertEqual(rc_f2, 0)
        self.assertEqual(resp_f2["decision"], "deny")
        self.assertIn("Invalid type for argument 'limit'", resp_f2["reason"])

    def test_untested_paths_manage_task_wal_write_file_ws_and_post_invalidation(self) -> None:
        has_sqlite3 = (
            (HOOK_EXE.parent / "sqlite3.exe").is_file()
            or (pathlib.Path.home() / "bin" / "sqlite3.exe").is_file()
            or shutil.which("sqlite3") is not None
        )
        if has_sqlite3:
            with tempfile.TemporaryDirectory(prefix="unit_wal_mt_") as tmp:
                fake_home = pathlib.Path(tmp)
                convs = fake_home / ".gemini" / "antigravity" / "conversations"
                convs.mkdir(parents=True)
                task_uuid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
                dbp = convs / f"{task_uuid}.db"
                con = sqlite3.connect(str(dbp))
                con.execute("PRAGMA journal_mode=WAL;")
                con.execute("PRAGMA wal_autocheckpoint=0;")
                con.execute("CREATE TABLE steps (idx INTEGER PRIMARY KEY, status INTEGER)")
                con.execute("INSERT INTO steps VALUES (4, 3), (5, 2)")
                con.commit()
                try:
                    env = dict(os.environ)
                    env["USERPROFILE"] = str(fake_home)
                    env["HOME"] = str(fake_home)
                    rc3, resp3, _ = run_hook({
                        "hookEventName": "PreToolUse",
                        "toolCall": {"id": "wmt1", "name": "manage_task", "args": {"Action": "kill", "TaskId": f"{task_uuid}/task-4"}},
                    }, env=env)
                    self.assertEqual(rc3, 0)
                    self.assertEqual(resp3["decision"], "deny")
                    self.assertIn("status=3", resp3["reason"])

                    rc2, resp2, _ = run_hook({
                        "hookEventName": "PreToolUse",
                        "toolCall": {"id": "wmt2", "name": "manage_task", "args": {"Action": "kill", "TaskId": f"{task_uuid}/task-5"}},
                    }, env=env)
                    self.assertEqual(rc2, 0)
                    self.assertEqual(resp2, {"decision": "allow"})
                finally:
                    con.close()

        other_brain = r"C:/Users/testuser/.gemini/antigravity/brain/bbbb2222-2222-2222-2222-222222222222"
        rc_wf_deny, resp_wf_deny, _ = run_hook({
            "hookEventName": "PreToolUse",
            "conversationId": "aaaa1111-1111-1111-1111-111111111111",
            "workspacePaths": [r"C:\other\ws"],
            "toolCall": {"id": "wf1", "name": "write_file", "args": {"Path": f"{other_brain}/handoff.md"}},
        })
        self.assertEqual(rc_wf_deny, 0)
        self.assertEqual(resp_wf_deny["decision"], "deny")

        rc_wf_allow, resp_wf_allow, _ = run_hook({
            "hookEventName": "PreToolUse",
            "conversationId": "aaaa1111-1111-1111-1111-111111111111",
            "workspacePaths": [other_brain],
            "toolCall": {"id": "wf2", "name": "write_file", "args": {"Path": f"{other_brain}/handoff.md"}},
        })
        self.assertEqual(rc_wf_allow, 0)
        self.assertEqual(resp_wf_allow, {"decision": "allow"})

    def test_ps_run_here_string_heredoc_python_inline_and_rg_unexpanded_glob_guards(self) -> None:
        for bad_hs in (
            "@'\npython3 - <<'PY'\nprint(1)\nPY\n'@ | ps-run --stdin",
            "@'\npython3 - <<'PY'\nprint(1)\nPY\n'@ | pwsh -NoProfile -Command -",
        ):
            rc1, resp1, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "hr1", "name": "run_command", "args": {"CommandLine": bad_hs}},
            })
            self.assertEqual(rc1, 0)
            self.assertEqual(resp1["decision"], "deny", f"Expected deny for: {bad_hs}")
            self.assertIn("heredoc", resp1["reason"].lower())

        for bad_py in (
            'python3 -c "\nimport os\nprint(1)\n"',
            r'python -c "import json; print(json.dumps(\"hi\"))"',
        ):
            rc_py, resp_py, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "py1", "name": "run_command", "args": {"CommandLine": bad_py}},
            })
            self.assertEqual(rc_py, 0)
            self.assertEqual(resp_py["decision"], "deny", f"Expected deny for: {bad_py}")
            self.assertIn("@' ... '@ | python3 -", resp_py["reason"])

        for ok_py in (
            'python -c "print(\'ok\')"',
            'python -c "print(1)"; echo "trailing \\"quote\\""',
        ):
            rc_ok, resp_ok, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "py_ok", "name": "run_command", "args": {"CommandLine": ok_py}},
            })
            self.assertEqual(rc_ok, 0)
            self.assertEqual(resp_ok["decision"], "allow", f"Unexpected deny for: {ok_py}: {resp_ok}")

        ps_run_exe = HOOK_EXE.parent / "ps-run.exe"
        if ps_run_exe.is_file():
            big_ps = "\n".join([f"$x = '{'a' * 120}'" for _ in range(120)]) + "\nWrite-Output 'BIG_PS_RUN_한글_OK'\n"
            proc_big = subprocess.run(
                [str(ps_run_exe), "--stdin"],
                input=big_ps.encode("utf-8"),
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(proc_big.returncode, 0, proc_big.stderr.decode("utf-8", errors="replace"))
            self.assertIn("BIG_PS_RUN_한글_OK", proc_big.stdout.decode("utf-8", errors="replace"))

        py3_exe = HOOK_EXE.parent / "python3.exe"
        if py3_exe.is_file():
            clean_env = dict(os.environ)
            clean_env.pop("PYTHONUTF8", None)
            clean_env.pop("PYTHONIOENCODING", None)
            proc_py3 = subprocess.run(
                [str(py3_exe), "-c", "import os, sys; print(os.environ.get('PYTHONUTF8'), os.environ.get('PYTHONIOENCODING'), '한글')"],
                capture_output=True,
                env=clean_env,
                timeout=10,
            )
            self.assertEqual(proc_py3.returncode, 0, proc_py3.stderr.decode("utf-8", errors="replace"))
            self.assertIn("1 utf-8 한글", proc_py3.stdout.decode("utf-8", errors="replace"))

        ps_run_quoted = "@'\n$note = \"literal <<EOF\"\nWrite-Output $note\n'@ | ps-run --stdin"
        rc2, resp2, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "hr2", "name": "run_command", "args": {"CommandLine": ps_run_quoted}},
        })
        self.assertEqual(rc2, 0)
        self.assertEqual(resp2, {"decision": "allow"})

        py_data_here = "@'\nscript = 'cat <<EOF'\nprint(script)\n'@ | python3 -"
        rc3, resp3, _ = run_hook({
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "hr3", "name": "run_command", "args": {"CommandLine": py_data_here}},
        })
        self.assertEqual(rc3, 0)
        self.assertEqual(resp3["decision"], "allow")

        for bad_rg in (
            'rg -n "service_tier" tests/pricing*',
            'rg -e "foo.*bar" server/foo*.ts',
            'rg -- "a*b" tests/model-pricing*.test.ts',
        ):
            rc_b, resp_b, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "rg_b", "name": "run_command", "args": {"CommandLine": bad_rg}},
            })
            self.assertEqual(rc_b, 0)
            self.assertEqual(resp_b["decision"], "deny", f"Expected deny for: {bad_rg}")
            self.assertIn("os error 123", resp_b["reason"])

        for ok_rg in (
            'rg -n "foo.*bar" tests/',
            'rg -n -g "pricing*" "service_tier" tests/',
            'rg --glob="*.ts" "a?b*" server/',
            'rg -e "a*b" -g "*.tsx" web/',
        ):
            rc_o, resp_o, _ = run_hook({
                "hookEventName": "PreToolUse",
                "toolCall": {"id": "rg_o", "name": "run_command", "args": {"CommandLine": ok_rg}},
            })
            self.assertEqual(rc_o, 0)
            self.assertEqual(resp_o, {"decision": "allow"}, f"Unexpected deny/rewrite for: {ok_rg}")


if __name__ == "__main__":
    unittest.main()
