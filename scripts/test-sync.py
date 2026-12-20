#!/usr/bin/env python3
"""Cross-platform tests for scripts/sync.py (profiles, backup, drift, permissions, link/junction safety)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any


def assert_true(cond: bool, message: str) -> None:
    if not cond:
        raise AssertionError(message)


def write_fixture(path: Path, content: str | bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_bytes(content.encode("utf-8"))


def snapshot_tree(root: Path) -> str:
    if not root.exists():
        return ""
    rows: list[str] = []
    for dirpath, _dirnames, filenames in os.walk(root, followlinks=False):
        for fname in filenames:
            full = Path(dirpath) / fname
            rel = full.relative_to(root).as_posix()
            digest = hashlib.sha256(full.read_bytes()).hexdigest()
            rows.append(f"{rel}:{digest}")
    rows.sort()
    return "\n".join(rows)


def create_dir_link(link_path: Path, target_path: Path) -> None:
    link_path.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        proc = subprocess.run(
            ["cmd.exe", "/c", "mklink", "/J", str(link_path), str(target_path)],
            capture_output=True,
            text=True,
        )
        assert_true(proc.returncode == 0, f"mklink /J failed: {proc.stdout}\n{proc.stderr}")
    else:
        os.symlink(str(target_path), str(link_path), target_is_directory=True)


def is_junction_or_reparse(path: Path) -> bool:
    if hasattr(os.path, "isjunction") and os.path.isjunction(path):
        return True
    try:
        st = os.lstat(path)
    except OSError:
        return False
    attrs = getattr(st, "st_file_attributes", 0)
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(reparse and (attrs & reparse))


def remove_test_tree(root: Path) -> None:
    if not root.exists():
        return
    # Remove symlinks and Windows junctions without traversing targets.
    links: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        base = Path(dirpath)
        keep_dirs: list[str] = []
        for d in dirnames:
            full = base / d
            if full.is_symlink() or is_junction_or_reparse(full):
                links.append(full)
            else:
                keep_dirs.append(d)
        dirnames[:] = keep_dirs
        for f in filenames:
            full = base / f
            if full.is_symlink():
                links.append(full)
    for link in sorted(links, key=lambda p: len(str(p)), reverse=True):
        if os.name == "nt" and is_junction_or_reparse(link) and not link.is_symlink():
            os.rmdir(link)
        else:
            link.unlink(missing_ok=True)
    shutil.rmtree(root)


def is_retired_file_path(rel_path: str) -> bool:
    return bool(Path(rel_path).suffix)


def copy_repo_sources(repo_root: Path, fixture_repo: Path, raw_manifest: dict[str, Any]) -> None:
    paths: set[str] = {"manifest.json", "scripts/sync.py"}
    for spec in (raw_manifest.get("profiles") or {}).values():
        for frag in spec.get("runtimeFragments") or []:
            paths.add(str(frag))
    for entry in raw_manifest.get("instructions") or []:
        paths.add(str(entry["base"]))
        for frags in (entry.get("profileFragments") or {}).values():
            for frag in frags or []:
                paths.add(str(frag))
    for entry in raw_manifest.get("files") or []:
        paths.add(str(entry["repository"]))
    for entry in raw_manifest.get("binScripts") or []:
        paths.add(str(entry["repository"]))

    for rel in sorted(paths):
        src = repo_root / rel
        write_fixture(fixture_repo / rel, src.read_bytes())


def write_settings(home_path: Path, manifest: dict[str, Any], platform: str) -> None:
    rules = manifest["claudePermissionRules"]
    ask = list(rules.get("ask") or []) + list((rules.get("askByPlatform") or {}).get(platform) or [])
    settings = {
        "permissions": {
            "allow": ["Bash(npm test *)"],
            "deny": list(rules.get("deny") or []),
            "ask": ask,
        }
    }
    write_fixture(home_path / manifest["claudeSettings"], json.dumps(settings, indent=2) + "\n")
    if platform == "windows" and manifest.get("antigravityHooks"):
        hook_exe = str((home_path / "bin/agy-hook.exe").resolve())
        hooks = {
            "antigravity-speedup": {
                "enabled": True,
                "SessionStart": [{"type": "command", "command": hook_exe, "timeout": 5}],
            }
        }
        write_fixture(home_path / manifest["antigravityHooks"], json.dumps(hooks, indent=2) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Test scripts/sync.py.")
    parser.add_argument("--keep-fixtures", action="store_true", help="Retain temporary fixtures under work/.")
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parent.parent
    test_root = repo_root / "work" / f"sync-tests-{uuid.uuid4().hex}"
    fixture_repo = test_root / "repo"
    fixture_home = test_root / "home"
    host_profile = "windows" if os.name == "nt" else "linux"
    host_platform = host_profile

    def invoke_sync(
        mode: str,
        *,
        apply: bool = False,
        home_path: Path = fixture_home,
        profile: str = "",
        expected_exit: int = 0,
        expected_output: str = "",
        no_save_profile: bool = False,
    ) -> str:
        cmd = [sys.executable, str(fixture_repo / "scripts/sync.py"), mode, "--home", str(home_path)]
        if profile:
            cmd += ["--profile", profile]
        if apply:
            cmd.append("--apply")
        if no_save_profile:
            cmd.append("--no-save-profile")
        env = os.environ.copy()
        env.pop("AGENTS_DOTFILES_PROFILE", None)
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        output = proc.stdout + proc.stderr
        assert_true(proc.returncode == expected_exit, f"Unexpected exit {proc.returncode} for {cmd}:\n{output}")
        if expected_output:
            assert_true(expected_output in output, f"Expected '{expected_output}' in output of {cmd}:\n{output}")
        return output

    try:
        raw_manifest = json.loads((repo_root / "manifest.json").read_text(encoding="utf-8-sig"))
        copy_repo_sources(repo_root, fixture_repo, raw_manifest)

        # Keep the removal fixture independent of active repository skills.
        manifest = json.loads((fixture_repo / "manifest.json").read_text(encoding="utf-8-sig"))
        manifest["skills"] = []
        base_manifest_json = json.dumps(manifest, indent=2) + "\n"
        write_fixture(fixture_repo / "manifest.json", base_manifest_json)

        for root in manifest["skillInstallRoots"]:
            for skill in manifest["removedSkills"]:
                write_fixture(fixture_home / root / skill / "SKILL.md", f"user-edited {root}/{skill}")
                write_fixture(fixture_home / root / skill / "references/detail.txt", f"nested {root}/{skill}")
            write_fixture(fixture_home / root / "unmanaged/SKILL.md", "keep this separate installation")

        for skill in manifest["removedSkills"]:
            if skill != "work-continuity":
                write_fixture(fixture_repo / "skills" / skill / "SKILL.md", f"archived {skill}")

        for rel in manifest["removedPaths"]:
            if is_retired_file_path(rel):
                write_fixture(fixture_home / rel, f"retired {rel}")
            else:
                write_fixture(fixture_home / rel / "old.md", f"retired {rel}")

        if host_platform == "linux":
            # Simulate stale .py duplicate left over from legacy install-remote.sh.
            write_fixture(fixture_home / "bin/gh-ship.py", "legacy duplicate")

        write_settings(fixture_home, manifest, host_platform)

        # 1. Dry-run preview, pending removals, install + backup, idempotence, export
        before = snapshot_tree(fixture_home)
        invoke_sync("install")
        assert_true(snapshot_tree(fixture_home) == before, "Dry run changed home files")
        assert_true(not (fixture_home / ".agents-dotfiles-backups").exists(), "Dry run created a backup")
        invoke_sync("check", expected_exit=1)

        invoke_sync("install", apply=True)
        backups = sorted((fixture_home / ".agents-dotfiles-backups").iterdir())
        assert_true(len(backups) == 1, f"Expected one backup dir, got {len(backups)}")
        backup_dir = backups[0]

        for root in manifest["skillInstallRoots"]:
            for skill in manifest["removedSkills"]:
                assert_true(not os.path.lexists(fixture_home / root / skill), f"Skill remains: {root}/{skill}")
                assert_true(
                    (backup_dir / root / skill / "SKILL.md").read_text(encoding="utf-8") == f"user-edited {root}/{skill}",
                    "Backup lost local edits",
                )
                assert_true(
                    (backup_dir / root / skill / "references/detail.txt").read_text(encoding="utf-8")
                    == f"nested {root}/{skill}",
                    "Backup lost nested content",
                )
            assert_true(
                (fixture_home / root / "unmanaged/SKILL.md").read_text(encoding="utf-8")
                == "keep this separate installation",
                "Unmanaged skill changed",
            )

        for rel in manifest["removedPaths"]:
            assert_true(not os.path.lexists(fixture_home / rel), f"Removed path remains: {rel}")
            check_target = (backup_dir / rel) if is_retired_file_path(rel) else (backup_dir / rel / "old.md")
            assert_true(check_target.read_text(encoding="utf-8") == f"retired {rel}", "Backup lost retired path")

        if host_platform == "linux":
            assert_true(not os.path.lexists(fixture_home / "bin/gh-ship.py"), "Legacy bin/gh-ship.py remains on Linux")
            assert_true(
                (backup_dir / "bin/gh-ship.py").read_text(encoding="utf-8") == "legacy duplicate",
                "Backup lost legacy bin/gh-ship.py",
            )
            gh_ship_bin = fixture_home / "bin/gh-ship"
            assert_true(bool(os.stat(gh_ship_bin).st_mode & 0o111), "bin/gh-ship not executable on Linux")

        invoke_sync("check")
        invoke_sync("install", apply=True)
        invoke_sync("check")

        source_before = snapshot_tree(fixture_repo / "skills")
        export_out = invoke_sync("export", apply=True)
        assert_true("[SKIP] Antigravity global instructions" in export_out, "Export did not skip assembled instructions")
        assert_true(snapshot_tree(fixture_repo / "skills") == source_before, "Export changed archived skill sources")
        print("[OK] Preview, pending removals, backup content, unmanaged skills, repeat install, export")

        # 2. Linux executable-bit check
        if host_platform == "linux":
            gh_ship_bin = fixture_home / "bin/gh-ship"
            os.chmod(gh_ship_bin, 0o644)
            invoke_sync("check", expected_exit=1, expected_output="[MODE] gh-ship CLI script (not executable)")
            invoke_sync("install", apply=True)
            invoke_sync("check")
            print("[OK] Linux bin executable mode check and repair")

        # 3. Profile separation, inheritance, persistence, and local overlay
        oracle_home = test_root / "oracle-home"
        write_settings(oracle_home, manifest, "linux")
        invoke_sync("install", apply=True, home_path=oracle_home, profile="oracle")
        gemini_oracle = (oracle_home / ".gemini/GEMINI.md").read_text(encoding="utf-8")
        claude_oracle = (oracle_home / ".claude/CLAUDE.md").read_text(encoding="utf-8")
        codex_oracle = (oracle_home / ".codex/AGENTS.md").read_text(encoding="utf-8")
        for text in (gemini_oracle, claude_oracle, codex_oracle):
            assert_true("## Linux runtime" in text, "Oracle profile missing Linux runtime heading")
            assert_true("Oracle ARM64 host" in text, "Oracle profile missing Oracle addendum")
            assert_true("uimori-app-1" in text, "Oracle profile missing host isolation")
            assert_true("ps-run" not in text and "npm.cmd" not in text, "Oracle profile leaked Windows tokens")
        assert_true("CLI helpers" in gemini_oracle and "Subagents" in gemini_oracle, "Antigravity lost OS-independent tooling section")
        assert_true("Use built-in `Read`, `Glob`, and `Grep` first" in claude_oracle, "Claude lost built-in tools rule")
        assert_true("Resource discipline" in codex_oracle, "Codex lost resource discipline rule")

        # Saved profile should be picked up automatically without --profile.
        check_saved = invoke_sync("check", home_path=oracle_home)
        assert_true("[PROFILE] oracle (platform: linux, source: saved)" in check_saved, "Saved profile not restored")

        # Optional local overlay appended cleanly and checked deterministically.
        write_fixture(oracle_home / ".config/agents-dotfiles/local.md", "## Host notes\n\n- Keep port 8080 free.\n")
        invoke_sync("check", home_path=oracle_home, expected_exit=1, expected_output="[DIFF] Antigravity global instructions")
        invoke_sync("install", apply=True, home_path=oracle_home)
        invoke_sync("check", home_path=oracle_home)
        assert_true(
            "Keep port 8080 free." in (oracle_home / ".gemini/GEMINI.md").read_text(encoding="utf-8"),
            "Local overlay not appended",
        )

        # Windows profile rendering check (even when running tests on Linux!).
        win_home = test_root / "win-home"
        write_settings(win_home, manifest, "windows")
        invoke_sync("install", apply=True, home_path=win_home, profile="windows")
        gemini_win = (win_home / ".gemini/GEMINI.md").read_text(encoding="utf-8")
        claude_win = (win_home / ".claude/CLAUDE.md").read_text(encoding="utf-8")
        codex_win = (win_home / ".codex/AGENTS.md").read_text(encoding="utf-8")
        assert_true("## Windows runtime" in gemini_win and "agy-hook" in gemini_win, "Windows GEMINI missing hook note")
        assert_true("Claude Bash tool" in claude_win, "Windows CLAUDE missing Bash note")
        assert_true("Desktop focus" in codex_win, "Windows CODEX missing Desktop focus note")
        assert_true("Oracle ARM64" not in gemini_win, "Windows GEMINI leaked Oracle text")
        assert_true((win_home / "bin/gh-ship.py").is_file(), "Windows profile missing bin/gh-ship.py")
        invoke_sync("check", home_path=win_home)
        print("[OK] Profile inheritance (linux/oracle/windows), saved profile persistence, and local overlay")

        # 4. Missing permission rules, Windows hooks & shims, Git hook
        settings_path = fixture_home / manifest["claudeSettings"]
        settings_text = settings_path.read_text(encoding="utf-8")
        first_deny = manifest["claudePermissionRules"]["deny"][0]
        write_fixture(settings_path, settings_text.replace(first_deny, "Read(~/elsewhere)"))
        invoke_sync("check", expected_exit=1, expected_output=f"[PERMISSION-MISSING] deny: {first_deny}")
        settings_path.unlink()
        invoke_sync("check", expected_exit=1, expected_output=f"[PERMISSION-MISSING] ask: {manifest['claudePermissionRules']['ask'][0]}")
        write_fixture(settings_path, settings_text)

        if host_platform == "windows":
            # Verify Windows-specific PowerShell ask rules are also enforced on Windows.
            first_ps_ask = manifest["claudePermissionRules"]["askByPlatform"]["windows"][0]
            write_fixture(settings_path, settings_text.replace(first_ps_ask, "PowerShell(other)"))
            invoke_sync("check", expected_exit=1, expected_output=f"[PERMISSION-MISSING] ask: {first_ps_ask}")
            write_fixture(settings_path, settings_text)

            hooks_path = fixture_home / manifest["antigravityHooks"]
            hooks_text = hooks_path.read_text(encoding="utf-8")
            hooks_path.unlink()
            invoke_sync("check", expected_exit=1, expected_output="[HOOK-CONFIG-MISSING]")
            write_fixture(hooks_path, hooks_text)

            shim_src = fixture_repo / "scripts/shims/agy-hook.rs"
            write_fixture(shim_src, "// shim src\n")
            invoke_sync("check", expected_exit=1, expected_output="[SHIM-STALE] bin/agy-hook.exe (missing)")
            fake_exe = fixture_home / "bin/agy-hook.exe"
            write_fixture(fake_exe, b"old-bin")
            src_mtime = shim_src.stat().st_mtime
            os.utime(fake_exe, (src_mtime - 30, src_mtime - 30))
            invoke_sync(
                "check",
                expected_exit=1,
                expected_output="[SHIM-STALE] bin/agy-hook.exe (older than scripts/shims/agy-hook.rs)",
            )
            os.utime(fake_exe, (src_mtime + 30, src_mtime + 30))
            invoke_sync("check", expected_output="[OK] Native shims")
            shutil.rmtree(fixture_repo / "scripts/shims")
            fake_exe.unlink()

        invoke_sync("check", expected_output="[SKIP] Git hook")
        subprocess.run(["git", "-C", str(fixture_repo), "init", "--quiet"], check=True)
        invoke_sync("check", expected_exit=1, expected_output="[HOOK-MISSING]")
        subprocess.run(["git", "-C", str(fixture_repo), "config", "core.hooksPath", "hooks"], check=True)
        invoke_sync("check", expected_output="[OK] Git hook")
        print("[OK] Permission rules, platform hooks/shims, and Git hook checks")

        # 5. Active skill drift & stale-file cleanup
        active_manifest = json.loads(base_manifest_json)
        active_manifest["skills"] = ["sample-skill"]
        write_fixture(fixture_repo / "manifest.json", json.dumps(active_manifest, indent=2) + "\n")
        write_fixture(fixture_repo / "skills/sample-skill/SKILL.md", "active skill")
        invoke_sync("install", apply=True)
        invoke_sync("check")
        write_fixture(fixture_home / ".claude/skills/sample-skill/SKILL.md", "drift")
        write_fixture(fixture_home / ".claude/skills/sample-skill/stale.txt", "leftover")
        invoke_sync("check", expected_exit=1)
        invoke_sync("install", apply=True)
        assert_true(not (fixture_home / ".claude/skills/sample-skill/stale.txt").exists(), "Stale file inside skill not removed")
        invoke_sync("check")
        write_fixture(fixture_home / ".gemini/config/skills/sample-skill/SKILL.md", "drift")
        invoke_sync("check", expected_exit=1)
        invoke_sync("install", apply=True)
        invoke_sync("check")
        write_fixture(fixture_home / ".gemini/GEMINI.md", "drift")
        invoke_sync("check", expected_exit=1)
        invoke_sync("install", apply=True)
        invoke_sync("check")
        print("[OK] Active skill installation, stale file cleanup, and drift detection")

        # 6. Escaping paths, invalid names, and managed/removed conflict rejection
        outside = test_root / "outside"
        write_fixture(outside / "creative-writing/SKILL.md", "outside sentinel")
        outside_before = snapshot_tree(outside)

        bad1 = json.loads(base_manifest_json)
        bad1["skillInstallRoots"][0] = "../outside"
        write_fixture(fixture_repo / "manifest.json", json.dumps(bad1, indent=2) + "\n")
        invoke_sync("install", apply=True, expected_exit=1)
        assert_true(snapshot_tree(outside) == outside_before, "Escaping install root changed outside files")

        bad2 = json.loads(base_manifest_json)
        bad2["removedSkills"][0] = "../outside"
        write_fixture(fixture_repo / "manifest.json", json.dumps(bad2, indent=2) + "\n")
        invoke_sync("install", apply=True, expected_exit=1)
        assert_true(snapshot_tree(outside) == outside_before, "Invalid skill name changed outside files")

        bad3 = json.loads(base_manifest_json)
        bad3["skills"] = ["creative-writing"]
        write_fixture(fixture_repo / "manifest.json", json.dumps(bad3, indent=2) + "\n")
        invoke_sync("install", apply=True, expected_exit=1)

        bad4 = json.loads(base_manifest_json)
        bad4["removedPaths"][0] = ".claude"
        write_fixture(fixture_repo / "manifest.json", json.dumps(bad4, indent=2) + "\n")
        invoke_sync("install", apply=True, expected_exit=1, expected_output="Path is both managed and removed")
        assert_true(settings_path.is_file(), "Rejected removal path moved managed files")
        print("[OK] Escaping paths, invalid names, and conflicting manifest entries rejected")

        # 7. Link/junction backup, target preservation, paired/dangling links, linked install root rejection
        write_fixture(fixture_repo / "manifest.json", base_manifest_json)
        linked_home = test_root / "linked-home"
        create_dir_link(linked_home / ".agents/skills/creative-writing", outside / "creative-writing")
        write_settings(linked_home, manifest, host_platform)
        invoke_sync("install", apply=True, home_path=linked_home)
        assert_true(snapshot_tree(outside) == outside_before, "Link removal changed its outside target")
        assert_true(not os.path.lexists(linked_home / ".agents/skills/creative-writing"), "Link remains installed")
        link_backup = sorted((linked_home / ".agents-dotfiles-backups").iterdir())[0]
        saved_link = link_backup / ".agents/skills/creative-writing"
        if os.name == "nt":
            assert_true(is_junction_or_reparse(saved_link), "Backup did not preserve junction")
        else:
            assert_true(saved_link.is_symlink(), "Backup did not preserve symlink")
        invoke_sync("check", home_path=linked_home)

        paired_home = test_root / "paired-home"
        write_fixture(paired_home / ".agents/skills/creative-writing/SKILL.md", "paired source")
        create_dir_link(
            paired_home / ".claude/skills/creative-writing",
            paired_home / ".agents/skills/creative-writing",
        )
        write_settings(paired_home, manifest, host_platform)
        invoke_sync("install", apply=True, home_path=paired_home)
        invoke_sync("check", home_path=paired_home)
        assert_true(not os.path.lexists(paired_home / ".claude/skills/creative-writing"), "Dangling link remains")
        print("[OK] Link/junction backup, target preservation, and paired/dangling links")

        root_linked_home = test_root / "root-linked-home"
        create_dir_link(root_linked_home / ".agents/skills", outside)
        invoke_sync("install", apply=True, home_path=root_linked_home, expected_exit=1)
        assert_true(snapshot_tree(outside) == outside_before, "Linked install root changed outside files")
        print("[OK] Linked install root rejected")

        # 8. install-remote.sh end-to-end smoke test on POSIX
        if os.name != "nt":
            remote_home = test_root / "remote-home"
            remote_home.mkdir(parents=True, exist_ok=True)
            write_fixture(
                remote_home / ".bashrc",
                "case $- in\n  *i*) ;;\n  *) return;;\nesac\n",
            )
            proc = subprocess.run(
                ["bash", str(repo_root / "scripts/install-remote.sh"), "--home", str(remote_home), "--profile", "linux"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            assert_true(proc.returncode == 0, f"install-remote.sh failed:\n{proc.stdout}\n{proc.stderr}")
            assert_true((remote_home / ".gemini/GEMINI.md").is_file(), "install-remote missing GEMINI.md")
            assert_true((remote_home / ".claude/CLAUDE.md").is_file(), "install-remote missing CLAUDE.md")
            assert_true((remote_home / ".codex/AGENTS.md").is_file(), "install-remote missing AGENTS.md")
            assert_true((remote_home / "bin/gh-ship").is_file(), "install-remote missing bin/gh-ship")
            bashrc_text = (remote_home / ".bashrc").read_text(encoding="utf-8")
            assert_true('export PATH="$HOME/bin:$PATH"' in bashrc_text, "install-remote did not update .bashrc PATH")
            assert_true("case $- in" not in bashrc_text, "install-remote did not strip interactive early return")
            print("[OK] install-remote.sh end-to-end bootstrap")

        return 0
    finally:
        if args.keep_fixtures:
            print(f"Fixtures retained at {test_root}")
        else:
            remove_test_tree(test_root)


if __name__ == "__main__":
    raise SystemExit(main())
