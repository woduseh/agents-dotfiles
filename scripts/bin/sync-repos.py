#!/usr/bin/env python3
"""sync-repos: Fast, disk-lean workspace sync, dotfiles apply, and prebuilt Linux CLI refresh."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path
from typing import Any

CLI_TOOLS: dict[str, dict[str, str]] = {
    "uibeni": {
        "repo": "woduseh/Uibeni",
        "core_pkg": "uibeni-core",
        "cli_pkg": "uibeni-cli",
        "bin": "uibeni",
    },
    "uifumi": {
        "repo": "woduseh/Uifumi",
        "core_pkg": "uifumi-core",
        "cli_pkg": "uifumi-cli",
        "bin": "uifumi",
    },
}


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _run(
    cmd: list[str],
    cwd: Path | None = None,
    *,
    input_text: str | None = None,
    timeout: int | None = None,
    check: bool = False,
) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        input=input_text,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=timeout,
    )
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{detail}")
    return proc


def _is_git_repo(path: Path) -> bool:
    return path.is_dir() and ((path / ".git").is_dir() or (path / ".git").is_file())


def discover_repos(home: Path, workspace_override: str = "") -> list[Path]:
    candidates: list[Path] = []
    if workspace_override:
        ws = Path(workspace_override).expanduser().resolve()
        if ws.is_dir():
            for child in sorted(ws.iterdir()):
                if _is_git_repo(child):
                    candidates.append(child)
    else:
        settings_path = home / ".gemini/antigravity-cli/settings.json"
        if settings_path.is_file():
            try:
                settings = json.loads(settings_path.read_text(encoding="utf-8-sig"))
                for raw in settings.get("trustedWorkspaces") or []:
                    p = Path(str(raw)).expanduser()
                    if _is_git_repo(p):
                        candidates.append(p)
            except (OSError, json.JSONDecodeError):
                pass
        for default_ws in (home / "workspace", home / "ai-workspace"):
            if default_ws.is_dir():
                for child in sorted(default_ws.iterdir()):
                    if _is_git_repo(child):
                        candidates.append(child)

    seen: set[str] = set()
    deduped: list[Path] = []
    for p in candidates:
        resolved = p.resolve()
        key = str(resolved).lower() if os.name == "nt" else str(resolved)
        if key not in seen:
            seen.add(key)
            deduped.append(resolved)
    deduped.sort(key=lambda p: p.name.lower())
    return deduped


def sync_git_repo(repo: Path, dry_run: bool) -> dict[str, Any]:
    name = repo.name
    fetch = _run(["git", "fetch", "--all", "--prune", "--tags", "--quiet"], cwd=repo)
    if fetch.returncode != 0:
        return {"name": name, "path": str(repo), "status": "FETCH_ERROR", "detail": fetch.stderr.strip()}

    branch = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=repo, check=True).stdout.strip()
    before = _run(["git", "rev-parse", "--short", "HEAD"], cwd=repo, check=True).stdout.strip()
    dirty = _run(["git", "status", "--porcelain"], cwd=repo, check=True).stdout.strip()
    if dirty:
        return {"name": name, "path": str(repo), "branch": branch, "head": before, "status": "SKIP_DIRTY"}
    if branch == "HEAD":
        return {"name": name, "path": str(repo), "branch": branch, "head": before, "status": "SKIP_DETACHED"}

    upstream_proc = _run(["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], cwd=repo)
    if upstream_proc.returncode != 0:
        return {"name": name, "path": str(repo), "branch": branch, "head": before, "status": "SKIP_NO_UPSTREAM"}
    upstream = upstream_proc.stdout.strip()

    counts = _run(["git", "rev-list", "--left-right", "--count", f"HEAD...{upstream}"], cwd=repo, check=True).stdout.split()
    ahead, behind = int(counts[0]), int(counts[1])
    if ahead > 0:
        return {
            "name": name,
            "path": str(repo),
            "branch": branch,
            "head": before,
            "status": "SKIP_AHEAD",
            "ahead": ahead,
            "behind": behind,
        }
    if behind == 0:
        return {"name": name, "path": str(repo), "branch": branch, "head": before, "status": "UP_TO_DATE"}

    if dry_run:
        rem = _run(["git", "rev-parse", "--short", upstream], cwd=repo, check=True).stdout.strip()
        return {
            "name": name,
            "path": str(repo),
            "branch": branch,
            "before": before,
            "after": rem,
            "behind": behind,
            "status": "WOULD_PULL",
        }

    pull = _run(["git", "pull", "--ff-only", "--quiet"], cwd=repo)
    if pull.returncode != 0:
        return {
            "name": name,
            "path": str(repo),
            "branch": branch,
            "head": before,
            "status": "PULL_ERROR",
            "detail": pull.stderr.strip(),
        }
    after = _run(["git", "rev-parse", "--short", "HEAD"], cwd=repo, check=True).stdout.strip()
    fp_commits = int(
        _run(["git", "rev-list", "--first-parent", "--count", f"{before}..{after}"], cwd=repo, check=True).stdout.strip()
    )
    return {
        "name": name,
        "path": str(repo),
        "branch": branch,
        "before": before,
        "after": after,
        "commits": fp_commits,
        "status": "UPDATED",
    }


def read_cargo_version(repo: Path) -> str:
    txt = (repo / "Cargo.toml").read_text(encoding="utf-8")
    m = re.search(r'(?ms)^\[workspace\.package\].*?^version\s*=\s*"([^"]+)"', txt)
    if not m:
        raise RuntimeError(f"Could not find [workspace.package] version in {repo / 'Cargo.toml'}")
    return m.group(1)


def resolve_matching_release_tag(repo: Path, expected_version: str) -> str | None:
    tag = f"v{expected_version}"
    verify = _run(["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}"], cwd=repo)
    if verify.returncode != 0:
        return None
    head_sha = _run(["git", "rev-parse", "HEAD"], cwd=repo, check=True).stdout.strip()
    tag_sha = _run(["git", "rev-parse", f"refs/tags/{tag}^{{commit}}"], cwd=repo, check=True).stdout.strip()
    if head_sha == tag_sha:
        return tag
    # Allow non-Rust commits (docs/CI/Studio-only) after the tag to still reuse the exact CLI binary.
    rust_diff = _run(
        ["git", "diff", "--quiet", f"refs/tags/{tag}..HEAD", "--", "Cargo.toml", "Cargo.lock", "crates"],
        cwd=repo,
    )
    return tag if rust_diff.returncode == 0 else None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def parse_sha256sums(text: str) -> dict[str, str]:
    sums: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        m = re.match(r"^([0-9a-fA-F]{64})\s+\*?(.+)$", line)
        if m:
            sums[m.group(2).strip()] = m.group(1).lower()
    return sums


def smoke_verify_mcp_binary(bin_path: Path, tool: str, expected_version: str) -> dict[str, Any]:
    ver = _run([str(bin_path), "--version"], timeout=15, check=True).stdout.strip()
    if ver != f"{tool} {expected_version}":
        raise RuntimeError(f"{bin_path}: expected --version '{tool} {expected_version}', got '{ver}'")

    init_req = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "sync-repos", "version": "1.0"},
            },
        }
    )
    list_req = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    proc = _run([str(bin_path), "mcp"], input_text=f"{init_req}\n{list_req}\n", timeout=20, check=True)
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    if len(lines) < 2:
        raise RuntimeError(f"{bin_path}: expected >=2 JSON-RPC responses, got {len(lines)}")
    r1 = json.loads(lines[0])
    r2 = json.loads(lines[1])
    srv = r1["result"]["serverInfo"]
    if srv.get("version") != expected_version:
        raise RuntimeError(f"{bin_path}: MCP serverInfo.version '{srv.get('version')}' != '{expected_version}'")
    if not r1["result"].get("instructions"):
        raise RuntimeError(f"{bin_path}: MCP instructions missing")
    tools = [t["name"] for t in r2["result"].get("tools", [])]
    if not tools:
        raise RuntimeError(f"{bin_path}: MCP tools/list returned empty")
    return {
        "version": expected_version,
        "protocol": r1["result"].get("protocolVersion"),
        "toolCount": len(tools),
    }


def atomic_install_linux_binary(src: Path, dst: Path) -> str:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.parent / f".{dst.name}.tmp.{os.getpid()}"
    try:
        shutil.copyfile(src, tmp)
        os.chmod(tmp, 0o755)
        os.replace(tmp, dst)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return sha256_file(dst)


def extract_single_binary_from_tar_gz(archive: Path, bin_name: str, dest: Path) -> None:
    with tarfile.open(archive, "r:gz") as tf:
        members = [m for m in tf.getmembers() if m.isfile() and m.name in (bin_name, f"./{bin_name}")]
        if len(members) != 1:
            raise RuntimeError(f"{archive.name}: expected exactly one '{bin_name}' file member, found {len(members)}")
        member = members[0]
        src_stream = tf.extractfile(member)
        if src_stream is None:
            raise RuntimeError(f"{archive.name}: failed to read member '{bin_name}'")
        with src_stream, dest.open("wb") as out:
            shutil.copyfileobj(src_stream, out)
    os.chmod(dest, 0o755)


def linux_release_arch() -> str | None:
    if sys.platform != "linux":
        return None
    mach = platform.machine().lower()
    if mach in ("aarch64", "arm64"):
        return "linux-arm64"
    return None


def try_download_prebuilt_cli(
    tool: str,
    spec: dict[str, str],
    tag: str,
    expected_version: str,
    arch_slug: str,
    dst: Path,
    dry_run: bool,
) -> dict[str, Any] | None:
    gh = shutil.which("gh")
    if not gh:
        return None
    archive_name = f"{tool}-{tag}-{arch_slug}.tar.gz"
    sums_name = f"{tool}-{tag}-{arch_slug}.sha256"
    view = _run([gh, "release", "view", tag, "--repo", spec["repo"], "--json", "assets"])
    if view.returncode != 0:
        return None
    assets = {a["name"] for a in json.loads(view.stdout).get("assets", [])}
    if archive_name not in assets or sums_name not in assets:
        return None
    if dry_run:
        return {
            "tool": tool,
            "status": "WOULD_DOWNLOAD_PREBUILT",
            "version": expected_version,
            "tag": tag,
            "asset": archive_name,
        }

    with tempfile.TemporaryDirectory(prefix=f"{tool}-prebuilt-") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        _run(
            [
                gh,
                "release",
                "download",
                tag,
                "--repo",
                spec["repo"],
                "--pattern",
                archive_name,
                "--pattern",
                sums_name,
                "--dir",
                str(tmp_dir),
            ],
            check=True,
        )
        archive_path = tmp_dir / archive_name
        sums_path = tmp_dir / sums_name
        sums = parse_sha256sums(sums_path.read_text(encoding="utf-8"))
        expected_archive_hash = sums.get(archive_name)
        expected_bin_hash = sums.get(spec["bin"])
        if not expected_archive_hash or not expected_bin_hash:
            raise RuntimeError(f"{sums_name}: missing expected checksum entries for {archive_name} / {spec['bin']}")
        actual_archive_hash = sha256_file(archive_path)
        if actual_archive_hash != expected_archive_hash:
            raise RuntimeError(f"{archive_name}: SHA256 mismatch ({actual_archive_hash} != {expected_archive_hash})")

        staged_bin = tmp_dir / spec["bin"]
        extract_single_binary_from_tar_gz(archive_path, spec["bin"], staged_bin)
        actual_bin_hash = sha256_file(staged_bin)
        if actual_bin_hash != expected_bin_hash:
            raise RuntimeError(f"{spec['bin']}: SHA256 mismatch ({actual_bin_hash} != {expected_bin_hash})")

        smoke = smoke_verify_mcp_binary(staged_bin, tool, expected_version)
        installed_hash = atomic_install_linux_binary(staged_bin, dst)
        smoke_installed = smoke_verify_mcp_binary(dst, tool, expected_version)
        return {
            "tool": tool,
            "status": "INSTALLED_PREBUILT",
            "version": expected_version,
            "tag": tag,
            "sha256": installed_hash[:12],
            "protocol": smoke_installed["protocol"],
            "toolCount": smoke["toolCount"],
        }


def sync_linux_cli(
    tool: str,
    repo: Path,
    home: Path,
    *,
    dry_run: bool,
    force: bool,
    source_only: bool,
    with_tests: bool,
) -> dict[str, Any]:
    spec = CLI_TOOLS[tool]
    dst = home / ".local/bin" / spec["bin"]
    expected_version = read_cargo_version(repo)
    matching_tag = resolve_matching_release_tag(repo, expected_version)

    installed_version: str | None = None
    if dst.is_file():
        proc = _run([str(dst), "--version"], timeout=10)
        if proc.returncode == 0:
            parts = proc.stdout.strip().split()
            if len(parts) >= 2 and parts[0] == tool:
                installed_version = parts[1]

    if not force and installed_version == expected_version and matching_tag == f"v{expected_version}":
        return {
            "tool": tool,
            "status": "UP_TO_DATE",
            "version": installed_version,
            "tag": matching_tag,
        }

    arch_slug = linux_release_arch()
    if not source_only and arch_slug and matching_tag == f"v{expected_version}":
        prebuilt = try_download_prebuilt_cli(tool, spec, matching_tag, expected_version, arch_slug, dst, dry_run)
        if prebuilt is not None:
            return prebuilt

    if dry_run:
        return {
            "tool": tool,
            "status": "WOULD_BUILD_RELEASE_CLI",
            "installedVersion": installed_version,
            "targetVersion": expected_version,
            "withTests": with_tests,
        }

    if with_tests:
        _run(["cargo", "test", "-p", spec["core_pkg"], "-p", spec["cli_pkg"]], cwd=repo, check=True)
        _run(["cargo", "clean", "--profile", "dev"], cwd=repo, check=True)

    _run(["cargo", "build", "--release", "-p", spec["cli_pkg"]], cwd=repo, check=True)
    built = repo / "target/release" / spec["bin"]
    smoke_verify_mcp_binary(built, tool, expected_version)
    installed_hash = atomic_install_linux_binary(built, dst)
    smoke_installed = smoke_verify_mcp_binary(dst, tool, expected_version)
    return {
        "tool": tool,
        "status": "INSTALLED_FROM_SOURCE",
        "version": expected_version,
        "sha256": installed_hash[:12],
        "protocol": smoke_installed["protocol"],
        "toolCount": smoke_installed["toolCount"],
    }


def prune_rust_targets(repos_by_name: dict[str, Path], mode: str, dry_run: bool) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for tool in CLI_TOOLS:
        repo = repos_by_name.get(tool)
        if not repo:
            continue
        target_dir = repo / "target"
        debug_dir = target_dir / "debug"
        if mode == "debug":
            if not debug_dir.exists():
                results.append({"tool": tool, "status": "ALREADY_CLEAN"})
                continue
            if dry_run:
                results.append({"tool": tool, "status": "WOULD_PRUNE_DEBUG", "path": str(debug_dir)})
            else:
                _run(["cargo", "clean", "--profile", "dev"], cwd=repo, check=True)
                results.append({"tool": tool, "status": "PRUNED_DEBUG"})
        elif mode == "all":
            if not target_dir.exists():
                results.append({"tool": tool, "status": "ALREADY_CLEAN"})
                continue
            if dry_run:
                results.append({"tool": tool, "status": "WOULD_PRUNE_TARGET", "path": str(target_dir)})
            else:
                _run(["cargo", "clean"], cwd=repo, check=True)
                results.append({"tool": tool, "status": "PRUNED_TARGET"})
    return results


def sync_dotfiles(repo: Path, dry_run: bool) -> dict[str, Any]:
    sync_py = repo / "scripts/sync.py"
    if not sync_py.is_file():
        return {"status": "SKIP_MISSING_SYNC_PY"}
    check = _run([sys.executable, str(sync_py), "check"], cwd=repo)
    if check.returncode == 0:
        return {"status": "UP_TO_DATE"}
    if dry_run:
        return {"status": "WOULD_APPLY_DOTFILES", "checkOutput": check.stdout.strip()}
    _run([sys.executable, str(sync_py), "install", "--apply"], cwd=repo, check=True)
    _run([sys.executable, str(sync_py), "check"], cwd=repo, check=True)
    return {"status": "APPLIED"}


def sync_uimori_deps(repo: Path, *, dry_run: bool, build: bool) -> dict[str, Any]:
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_cmd:
        return {"status": "SKIP_NO_NPM"}
    nm = repo / "node_modules"
    actions: list[str] = []
    if nm.is_dir():
        ls_proc = _run([npm_cmd, "ls", "--depth=0"], cwd=repo)
        if ls_proc.returncode != 0:
            if dry_run:
                actions.append("WOULD_NPM_CI")
            else:
                _run([npm_cmd, "ci", "--no-audit", "--no-fund", "--prefer-offline"], cwd=repo, check=True)
                actions.append("NPM_CI")
    if build:
        if dry_run:
            actions.append("WOULD_BUILD")
        else:
            _run([npm_cmd, "run", "build"], cwd=repo, check=True)
            actions.append("BUILT")
    return {"status": "+".join(actions) if actions else "UP_TO_DATE"}


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(
        prog="sync-repos",
        description="Sync registered workspace git repos, dotfiles, dependencies, and prebuilt Linux MCP CLIs.",
    )
    parser.add_argument("--workspace-dir", default="", help="Override workspace directory to scan for git repos.")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying repos, dotfiles, or binaries.")
    parser.add_argument("--skip-dotfiles", action="store_true", help="Skip agents-dotfiles sync.py check/apply.")
    parser.add_argument("--skip-cli", action="store_true", help="Skip uibeni/uifumi Linux CLI refresh.")
    parser.add_argument("--force-cli", action="store_true", help="Reinstall uibeni/uifumi Linux CLIs even if versions match.")
    parser.add_argument("--source-only", action="store_true", help="Build uibeni/uifumi CLI from source instead of downloading release assets.")
    parser.add_argument("--with-tests", action="store_true", help="Run cargo test before source fallback build (cleans dev profile afterward).")
    parser.add_argument("--skip-deps", action="store_true", help="Skip uimori node_modules consistency check / npm ci.")
    parser.add_argument("--build-uimori", action="store_true", help="Also run npm run build in uimori (off by default to save time/disk).")
    parser.add_argument("--prune-debug", action="store_true", help="Clean target/debug in uibeni/uifumi via cargo clean --profile dev.")
    parser.add_argument("--prune-targets", action="store_true", help="Clean entire target/ in uibeni/uifumi via cargo clean.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON summary.")
    args = parser.parse_args(argv)

    started = time.monotonic()
    home = Path.home().resolve()
    repos = discover_repos(home, args.workspace_dir)
    repos_by_name = {r.name.lower(): r for r in repos}

    git_results = [sync_git_repo(r, args.dry_run) for r in repos]

    dotfiles_result: dict[str, Any] | None = None
    if not args.skip_dotfiles and "agents-dotfiles" in repos_by_name:
        dotfiles_result = sync_dotfiles(repos_by_name["agents-dotfiles"], args.dry_run)

    cli_results: list[dict[str, Any]] = []
    if not args.skip_cli and sys.platform == "linux":
        for tool in CLI_TOOLS:
            repo = repos_by_name.get(tool)
            if repo:
                cli_results.append(
                    sync_linux_cli(
                        tool,
                        repo,
                        home,
                        dry_run=args.dry_run,
                        force=args.force_cli,
                        source_only=args.source_only,
                        with_tests=args.with_tests,
                    )
                )

    deps_result: dict[str, Any] | None = None
    if not args.skip_deps and "uimori" in repos_by_name:
        deps_result = sync_uimori_deps(repos_by_name["uimori"], dry_run=args.dry_run, build=args.build_uimori)

    prune_results: list[dict[str, Any]] = []
    if args.prune_targets:
        prune_results = prune_rust_targets(repos_by_name, "all", args.dry_run)
    elif args.prune_debug:
        prune_results = prune_rust_targets(repos_by_name, "debug", args.dry_run)

    summary = {
        "dryRun": args.dry_run,
        "elapsedSec": round(time.monotonic() - started, 2),
        "repos": git_results,
        "dotfiles": dotfiles_result,
        "cli": cli_results,
        "uimoriDeps": deps_result,
        "prune": prune_results,
    }

    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(f"=== sync-repos ({'DRY RUN' if args.dry_run else 'APPLIED'}, {summary['elapsedSec']}s) ===")
        for item in git_results:
            st = item["status"]
            br = f" ({item['branch']})" if item.get("branch") else ""
            if st in ("UPDATED", "WOULD_PULL"):
                extra = f" ({item.get('commits', item.get('behind'))} commits)"
                print(f"  [REPO] {item['name']}{br}: {st} {item['before']} -> {item['after']}{extra}")
            else:
                detail = f" ({item['detail']})" if item.get("detail") else ""
                print(f"  [REPO] {item['name']}{br}: {st} @ {item.get('head', '?')}{detail}")
        if dotfiles_result:
            print(f"  [DOTFILES] {dotfiles_result['status']}")
        for item in cli_results:
            extra = f" v{item.get('version', item.get('targetVersion', '?'))}"
            if item.get("sha256"):
                extra += f" sha256:{item['sha256']}"
            if item.get("toolCount"):
                extra += f" mcp-tools:{item['toolCount']}"
            print(f"  [CLI] {item['tool']}: {item['status']}{extra}")
        if deps_result:
            print(f"  [UIMORI] {deps_result['status']}")
        for item in prune_results:
            print(f"  [PRUNE] {item['tool']}: {item['status']}")

    has_error = any(item["status"].endswith("ERROR") for item in git_results)
    return 1 if has_error else 0


if __name__ == "__main__":
    raise SystemExit(main())
