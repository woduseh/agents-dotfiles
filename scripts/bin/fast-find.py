#!/usr/bin/env python3
"""fast-find: <1ms Everything IPC check + fd-first fast file finder (UTF-8 safe)."""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_EXCLUDES = [
    ".git",
    "node_modules",
    "target",
    "dist",
    "output",
    ".local",
    "coverage",
    "worktrees",
]


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def check_everything_ipc() -> tuple[bool, int]:
    """Check Everything IPC window in <1ms without triggering es.exe 2.7s hang."""
    user32 = ctypes.windll.user32
    for cls in ("EVERYTHING_TASKBAR_NOTIFICATION", "EVERYTHING_TASKBAR_NOTIFICATION_(1.5a)"):
        hwnd = int(user32.FindWindowW(cls, None))
        if hwnd != 0:
            return True, hwnd
    return False, 0


def _resolve_bin(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    candidate = Path(__file__).resolve().parent / f"{name}.exe"
    if candidate.is_file():
        return str(candidate)
    return name


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="fast-find",
        description="Fast file discovery using fd with <1ms Everything IPC guard.",
    )
    parser.add_argument("pattern", nargs="?", default=".", help="Filename/path pattern (regex for fd, or substring).")
    parser.add_argument("path", nargs="?", default=".", help="Root directory to search (default: .).")
    parser.add_argument("-e", "--ext", action="append", default=[], help="Filter by extension (repeatable or comma-separated).")
    parser.add_argument("-t", "--type", choices=["f", "d", "l"], default="f", help="Entry type: f (file), d (dir), l (symlink).")
    parser.add_argument("-n", "--limit", type=int, default=200, help="Max results (0 = unlimited, default: 200).")
    parser.add_argument("--no-ignore", action="store_true", help="Do not respect .gitignore.")
    parser.add_argument("--hidden", action="store_true", help="Include hidden files.")
    parser.add_argument("--no-exclude", action="store_true", help="Disable default noise exclusions.")
    parser.add_argument("--everything", action="store_true", help="Use es.exe if Everything IPC is live, else instant fd fallback.")
    parser.add_argument("--check-ipc", action="store_true", help="Print Everything IPC status JSON and exit.")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print fallback diagnostics to stderr.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    args = parse_args(argv)
    ipc_ok, hwnd = check_everything_ipc()

    if args.check_ipc:
        print(json.dumps({"everything_ipc_ready": ipc_ok, "hwnd": hwnd}, ensure_ascii=False))
        return 0

    cleaned_exts = [
        cleaned
        for ext_arg in args.ext
        for ext in ext_arg.split(",")
        if (cleaned := ext.strip().lstrip("."))
    ]

    if args.everything and ipc_ok and args.type != "l":
        es = shutil.which("es") or shutil.which("es.exe")
        if es:
            es_cmd = [es]
            if args.type == "d":
                es_cmd.append("/ad")
            elif args.type == "f":
                es_cmd.append("/a-d")
            if args.limit > 0:
                es_cmd.extend(["-n", str(args.limit)])
            pat = "" if args.pattern == "." else args.pattern
            if args.path != ".":
                es_cmd.extend(["-path", str(Path(args.path).resolve())])
            if cleaned_exts:
                es_cmd.append(f"ext:{';'.join(cleaned_exts)}")
            if pat:
                es_cmd.append(pat)
            proc = subprocess.run(es_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if proc.returncode == 0:
                sys.stdout.write(proc.stdout)
                return 0
            if args.verbose:
                print(f"fast-find: es.exe exited {proc.returncode}, falling back to fd", file=sys.stderr)
    elif args.everything and not ipc_ok and args.verbose:
        print("fast-find: Everything IPC window not found (<1ms check); using fd fallback.", file=sys.stderr)

    fd = _resolve_bin("fd")
    cmd = [fd, "--color", "never", "-t", args.type]
    if args.no_ignore:
        cmd.append("--no-ignore")
    if args.hidden:
        cmd.append("--hidden")
    if not args.no_exclude:
        for ex in DEFAULT_EXCLUDES:
            cmd.extend(["-E", ex])
    for cleaned in cleaned_exts:
        cmd.extend(["-e", cleaned])
    if args.limit > 0:
        cmd.extend(["--max-results", str(args.limit)])
    cmd.extend(["--", args.pattern, args.path])

    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if proc.stdout:
        sys.stdout.write(proc.stdout)
    if proc.returncode != 0 and proc.stderr:
        sys.stderr.write(proc.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
