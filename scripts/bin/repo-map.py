#!/usr/bin/env python3
"""repo-map: Fast rg-backed single-pass symbol/heading & line-span indexer (B4 accelerator)."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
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

CANONICAL_TS_PATTERN = r"^\s*export\s+(?:async\s+)?(function|class|interface|type|const|enum)\s+([A-Za-z_][A-Za-z0-9_]*)"
CANONICAL_TS_RX = re.compile(CANONICAL_TS_PATTERN)

MULTI_LANG_PATTERN = (
    r"^\s*(?:"
    r"export\s+(?:default\s+)?(?:async\s+)?(?:function|class|interface|type|const|enum)\s+[A-Za-z_][A-Za-z0-9_]*"
    r"|(?:async\s+)?def\s+[A-Za-z_][A-Za-z0-9_]*"
    r"|class\s+[A-Za-z_][A-Za-z0-9_]*"
    r"|(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:fn|struct|enum|trait|impl)\s+[A-Za-z_][A-Za-z0-9_]*"
    r"|function\s+[A-Za-z_][A-Za-z0-9_-]*"
    r"|#{1,3}\s+\S+"
    r"|(?:app|router|fastify)\.(?:get|post|put|patch|delete)\s*\("
    r")"
)
MULTI_KIND_RX = re.compile(
    r"^\s*(?:export\s+(?:default\s+)?)?(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?"
    r"(function|class|interface|type|const|enum|def|fn|struct|enum|trait|impl|#{1,3})\s+([^\s(:{<]+)"
)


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
        prog="repo-map",
        description="Single-pass repository symbol & line-span indexer powered by rg.",
    )
    parser.add_argument("--root", type=Path, default=Path("."), help="Repository root directory (default: .).")
    parser.add_argument("--include", nargs="*", default=[], help="Optional subdirectories relative to root.")
    parser.add_argument(
        "-e",
        "--ext",
        action="append",
        default=[],
        help="Extensions to index (repeatable or comma-separated; default: ts,tsx,svelte,js,mjs,py,rs,ps1,md).",
    )
    parser.add_argument(
        "--format",
        choices=["compact", "lines", "canonical", "json"],
        default="compact",
        help="Output format (canonical emits relpath:line:kind:name for exported TS symbols).",
    )
    parser.add_argument("-n", "--limit", type=int, default=0, help="Max symbols to emit (0 = unlimited).")
    parser.add_argument("--no-ignore", action="store_true", help="Include .gitignored files.")
    return parser.parse_args(argv)


def _expand_exts(ext_args: list[str]) -> list[str]:
    if not ext_args:
        return ["ts", "tsx", "svelte", "js", "mjs", "py", "rs", "ps1", "md"]
    out: list[str] = []
    for item in ext_args:
        for part in item.split(","):
            cleaned = part.strip().lstrip(".")
            if cleaned:
                out.append(cleaned)
    return out


RG_LINE_RX = re.compile(r"^([A-Za-z]:[^:]*|[^:]+):(\d+):(.*)$")


def _parse_rg_line(raw: str, root: Path) -> tuple[str, int, str] | None:
    m = RG_LINE_RX.match(raw)
    if not m:
        return None
    raw_path = m.group(1)
    lineno = int(m.group(2))
    text = m.group(3)
    p = Path(raw_path)
    if p.is_absolute():
        try:
            rel = str(p.resolve().relative_to(root)).replace("\\", "/")
        except ValueError:
            rel = raw_path.replace("\\", "/")
    else:
        rel = raw_path.replace("\\", "/")
    while rel.startswith("./"):
        rel = rel[2:]
    return rel, lineno, text


def _run_rg_scan(root: Path, subdirs: list[str], exts: list[str], pattern: str, *, no_ignore: bool) -> list[str]:
    rg = _resolve_bin("rg")
    if subdirs:
        missing = [s for s in subdirs if not (root / s).exists()]
        if missing:
            raise FileNotFoundError(f"--include path not found: {', '.join(missing)}")
        targets = list(subdirs)
    else:
        targets = ["."]
    cmd = [rg, "-n", "--no-heading", "--with-filename", "--color", "never"]
    if no_ignore:
        cmd.append("--no-ignore")
    for ex in DEFAULT_EXCLUDES:
        cmd.extend(["-g", f"!{ex}"])
    if exts:
        for ext in exts:
            cmd.extend(["--type-add", f"repomap:*.{ext}"])
        cmd.extend(["-t", "repomap"])
    cmd.extend(["-e", pattern])
    cmd.extend(targets)
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        cmd,
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"rg failed (rc={proc.returncode}): {proc.stderr.strip()}")
    return proc.stdout.splitlines()


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    args = parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        print(f"repo-map: --root path is not a directory: {root}", file=sys.stderr)
        return 2
    exts = _expand_exts(args.ext)

    if args.format == "canonical":
        try:
            raw_lines = _run_rg_scan(root, args.include, exts, CANONICAL_TS_PATTERN, no_ignore=args.no_ignore)
        except FileNotFoundError as exc:
            print(f"repo-map: {exc}", file=sys.stderr)
            return 2
        out_lines: list[str] = []
        for raw in raw_lines:
            parsed = _parse_rg_line(raw, root)
            if not parsed:
                continue
            rel, lineno, line_text = parsed
            m = CANONICAL_TS_RX.match(line_text)
            if m:
                out_lines.append(f"{rel}:{lineno}:{m.group(1)}:{m.group(2)}")
        if args.limit > 0:
            out_lines = out_lines[: args.limit]
        if out_lines:
            sys.stdout.write("\n".join(out_lines) + "\n")
        return 0

    try:
        raw_lines = _run_rg_scan(root, args.include, exts, MULTI_LANG_PATTERN, no_ignore=args.no_ignore)
    except FileNotFoundError as exc:
        print(f"repo-map: {exc}", file=sys.stderr)
        return 2
    by_file: dict[str, list[tuple[int, str, str]]] = defaultdict(list)
    for raw in raw_lines:
        parsed = _parse_rg_line(raw, root)
        if not parsed:
            continue
        rel, lineno, raw_text = parsed
        text = raw_text.strip()
        is_markdown = rel.lower().endswith((".md", ".mdx"))
        if text.startswith("#") and not is_markdown:
            continue
        m = MULTI_KIND_RX.match(text)
        if m:
            if m.group(1).startswith("#"):
                if not is_markdown:
                    continue
                kind = "heading"
            else:
                kind = m.group(1)
            name = m.group(2)
        else:
            if text.startswith("#"):
                continue
            kind = "route"
            name = text[:80]
        by_file[rel].append((lineno, kind, name))

    entries: list[dict[str, object]] = []
    for rel in sorted(by_file):
        syms = sorted(by_file[rel], key=lambda item: item[0])
        for idx, (start, kind, name) in enumerate(syms):
            end = syms[idx + 1][0] - 1 if idx + 1 < len(syms) else start
            entries.append(
                {
                    "file": rel,
                    "start": start,
                    "end": max(start, end),
                    "kind": kind,
                    "name": name,
                }
            )
    if args.limit > 0:
        entries = entries[: args.limit]

    if args.format == "json":
        print(json.dumps({"root": str(root), "symbols": entries}, indent=2, ensure_ascii=False))
        return 0
    if args.format == "lines":
        for e in entries:
            print(f"{e['file']}:{e['start']}-{e['end']} {e['kind']} {e['name']}")
        return 0

    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for e in entries:
        grouped[str(e["file"])].append(e)
    for rel in sorted(grouped):
        print(f"{rel}:")
        for e in grouped[rel]:
            span = f"{e['start']}-{e['end']}" if e["end"] != e["start"] else f"{e['start']}"
            print(f"  {span} | {e['kind']} {e['name']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
