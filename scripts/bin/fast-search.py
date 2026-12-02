#!/usr/bin/env python3
"""fast-search: Unified rg/fd UTF-8 search with smart exclusions."""

from __future__ import annotations

import argparse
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
    "*.lock",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
]


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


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
        prog="fast-search",
        description="Unified ripgrep/fd fast search with smart exclusions and Korean UTF-8 safety.",
    )
    parser.add_argument("pattern", help="Search pattern (or filename regex when --files is set).")
    parser.add_argument("paths", nargs="*", default=["."], help="Target paths to search (default: .).")
    parser.add_argument("--files", action="store_true", help="Search filenames via fd instead of file contents via rg.")
    parser.add_argument("-e", "--ext", action="append", default=[], help="Extension filter (repeatable or comma-separated).")
    parser.add_argument("-A", "--after-context", type=int, default=0, help="Lines to show after each match.")
    parser.add_argument("-B", "--before-context", type=int, default=0, help="Lines to show before each match.")
    parser.add_argument("-C", "--context", type=int, default=0, help="Lines to show before and after each match.")
    parser.add_argument("-n", "--limit", type=int, default=200, help="Max output lines (0 = unlimited, default: 200).")
    parser.add_argument("--max-columns", type=int, default=200, help="Max line width for rg matches (default: 200).")
    parser.add_argument("-F", "--fixed", action="store_true", help="Treat pattern as literal string.")
    parser.add_argument("-i", "--ignore-case", action="store_true", help="Case-insensitive search.")
    parser.add_argument("-l", "--files-with-matches", action="store_true", help="Print only matching file paths.")
    parser.add_argument("--no-ignore", action="store_true", help="Do not respect .gitignore.")
    parser.add_argument("--no-exclude", action="store_true", help="Disable default noise exclusions.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    args = parse_args(argv)
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    if args.files:
        fd = _resolve_bin("fd")
        cmd = [fd, "--color", "never"]
        if args.no_ignore:
            cmd.append("--no-ignore")
        if args.ignore_case:
            cmd.append("--ignore-case")
        if not args.no_exclude:
            for ex in DEFAULT_EXCLUDES:
                cmd.extend(["-E", ex])
        for ext_arg in args.ext:
            for ext in ext_arg.split(","):
                cleaned = ext.strip().lstrip(".")
                if cleaned:
                    cmd.extend(["-e", cleaned])
        if args.limit > 0:
            cmd.extend(["--max-results", str(args.limit)])
        cmd.append("--")
        cmd.append(args.pattern)
        cmd.extend(args.paths)
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if proc.stdout:
            sys.stdout.write(proc.stdout)
        if proc.returncode != 0 and proc.stderr:
            sys.stderr.write(proc.stderr)
        return proc.returncode

    rg = _resolve_bin("rg")
    cmd = [rg, "--color", "never", "--no-heading", "--with-filename", "-n"]
    if args.max_columns > 0:
        cmd.extend(["--max-columns", str(args.max_columns), "--max-columns-preview"])
    if args.fixed:
        cmd.append("-F")
    if args.ignore_case:
        cmd.append("-i")
    if args.files_with_matches:
        cmd.append("-l")
    else:
        if args.context > 0:
            cmd.extend(["-C", str(args.context)])
        if args.before_context > 0:
            cmd.extend(["-B", str(args.before_context)])
        if args.after_context > 0:
            cmd.extend(["-A", str(args.after_context)])
    if args.no_ignore:
        cmd.append("--no-ignore")
    if not args.no_exclude:
        for ex in DEFAULT_EXCLUDES:
            cmd.extend(["-g", f"!{ex}"])
    has_ext_filter = False
    for ext_arg in args.ext:
        for ext in ext_arg.split(","):
            cleaned = ext.strip().lstrip(".")
            if cleaned:
                cmd.extend(["--type-add", f"fsfilter:*.{cleaned}"])
                has_ext_filter = True
    if has_ext_filter:
        cmd.extend(["-t", "fsfilter"])
    cmd.append("--")
    cmd.append(args.pattern)
    cmd.extend(args.paths)

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    lines = proc.stdout.splitlines() if proc.stdout else []
    if args.limit > 0 and len(lines) > args.limit:
        shown = lines[: args.limit]
        notice = f"... ({len(lines) - args.limit} more matches truncated; pass --limit 0 for all)\n"
        if args.files_with_matches:
            sys.stdout.write("\n".join(shown) + "\n")
            sys.stderr.write(notice)
        else:
            sys.stdout.write("\n".join(shown) + "\n" + notice)
    elif lines:
        sys.stdout.write("\n".join(lines) + "\n")
    if proc.returncode not in (0, 1) and proc.stderr:
        sys.stderr.write(proc.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
