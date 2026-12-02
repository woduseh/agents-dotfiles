#!/usr/bin/env python3
"""wt-init: Create an isolated git worktree and install npm dependencies cleanly."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _run(cmd: list[str], cwd: Path, capture: bool = False) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=capture,
    )
    if proc.returncode != 0:
        if capture:
            if proc.stdout:
                sys.stderr.write(proc.stdout)
            if proc.stderr:
                sys.stderr.write(proc.stderr)
        raise SystemExit(proc.returncode)
    return proc


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(
        prog="wt-init",
        description="Bootstrap an isolated git worktree with optional offline-first npm ci.",
    )
    parser.add_argument("worktree", help="Target directory for the new isolated worktree.")
    parser.add_argument("branch", help="New branch name to create.")
    parser.add_argument("--repo", default="", help="Source git repository path (default: current repo).")
    parser.add_argument("--base", default="origin/main", help="Base ref to branch from (default: origin/main).")
    parser.add_argument("--no-install", action="store_true", help="Skip npm ci even if package-lock.json exists.")
    args = parser.parse_args(argv)

    started = time.monotonic()
    cwd = Path(args.repo).resolve() if args.repo else Path.cwd().resolve()
    repo_root = Path(_run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture=True).stdout.strip()).resolve()
    target = Path(args.worktree).resolve()

    if target.exists():
        sys.stderr.write(f"wt-init: target path already exists (refusing to overwrite): {target}\n")
        return 2

    if "/" in args.base:
        remote, ref = args.base.split("/", 1)
        _run(["git", "fetch", remote, ref, "--tags"], cwd=repo_root)
    else:
        _run(["git", "fetch", "origin", "--tags"], cwd=repo_root)

    _run(["git", "worktree", "add", "-b", args.branch, str(target), args.base], cwd=repo_root)
    base_sha = _run(["git", "rev-parse", "HEAD"], cwd=target, capture=True).stdout.strip()

    installed = False
    if not args.no_install and (target / "package-lock.json").is_file():
        npm_cmd = shutil.which("npm.cmd") or shutil.which("npm") or "npm.cmd"
        _run([npm_cmd, "ci", "--no-audit", "--no-fund", "--prefer-offline"], cwd=target)
        installed = True

    print(
        json.dumps(
            {
                "status": "OK",
                "repo": str(repo_root),
                "worktree": str(target),
                "branch": args.branch,
                "baseSha": base_sha,
                "installed": installed,
                "elapsedSec": round(time.monotonic() - started, 2),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
