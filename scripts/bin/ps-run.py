#!/usr/bin/env python3
"""ps-run: Fast UTF-8 bridge from PS 5.1/cmd to pwsh 7.7 (-EncodedCommand / -File)."""

from __future__ import annotations

import base64
import os
import shutil
import subprocess
import sys
from pathlib import Path


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _resolve_pwsh() -> str:
    found = shutil.which("pwsh")
    if found:
        return found
    wa = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WindowsApps" / "pwsh.exe"
    if wa.is_file():
        return str(wa)
    raise FileNotFoundError("pwsh.exe not found on PATH or in WindowsApps.")


def _clean_env() -> dict[str, str]:
    env = os.environ.copy()
    bin_dir = str(Path(__file__).resolve().parent)
    parts = [p for p in env.get("PATH", "").split(";") if p and p.rstrip("\\").lower() != bin_dir.lower()]
    env["PATH"] = bin_dir + ";" + ";".join(parts)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _quote_ps_arg(arg: str) -> str:
    if arg in ("&&", "||", ";", "|"):
        return arg
    if arg and all(c.isalnum() or c in "_./:\\-" for c in arg):
        return arg
    return "'" + arg.replace("'", "''") + "'"


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in ("-h", "--help"):
        print("Usage:")
        print('  ps-run "<pwsh command with &&, ||, quotes, Korean UTF-8>"')
        print("  ps-run -File <script.ps1> [args...]")
        print("  ps-run --stdin")
        return 0

    pwsh = _resolve_pwsh()
    env = _clean_env()
    first = args[0]

    if first.lower() in ("-file", "--file"):
        if len(args) < 2:
            print("ps-run: missing script path after -File", file=sys.stderr)
            return 2
        cmd = [pwsh, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", args[1], *args[2:]]
        return subprocess.run(cmd, env=env).returncode

    if first.lower().endswith(".ps1") and Path(first).is_file():
        cmd = [pwsh, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", first, *args[1:]]
        return subprocess.run(cmd, env=env).returncode

    if first == "--stdin":
        raw_cmd = sys.stdin.read()
    elif len(args) == 1:
        raw_cmd = args[0]
    else:
        raw_cmd = " ".join(_quote_ps_arg(a) for a in args)

    raw_cmd = raw_cmd.lstrip("\ufeff")
    if not raw_cmd.strip():
        print("ps-run: empty command", file=sys.stderr)
        return 2

    preamble = (
        "[Console]::InputEncoding=[System.Text.UTF8Encoding]::new($false);"
        "[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false);"
        "$env:PYTHONUTF8='1';$env:PYTHONIOENCODING='utf-8';"
    )
    payload = preamble + "\n" + raw_cmd
    encoded = base64.b64encode(payload.encode("utf-16-le")).decode("ascii")
    cmd = [pwsh, "-NoProfile", "-ExecutionPolicy", "Bypass", "-OutputFormat", "Text", "-EncodedCommand", encoded]
    return subprocess.run(cmd, env=env).returncode


if __name__ == "__main__":
    raise SystemExit(main())
