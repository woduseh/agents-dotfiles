#!/usr/bin/env python3
"""gh-ship: Rebase, verify, open PR, wait race-free for CI, remove worktree, squash-merge, and sync main."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _run(
    cmd: list[str],
    cwd: Path,
    capture: bool = False,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=capture,
    )
    if check and proc.returncode != 0:
        if capture:
            if proc.stdout:
                sys.stderr.write(proc.stdout)
            if proc.stderr:
                sys.stderr.write(proc.stderr)
        raise SystemExit(proc.returncode)
    return proc


def _resolve_main_repo(wt: Path) -> Path:
    out = _run(["git", "worktree", "list", "--porcelain"], cwd=wt, capture=True).stdout
    for line in out.splitlines():
        if line.startswith("worktree "):
            return Path(line[len("worktree ") :].strip()).resolve()
    raise SystemExit("gh-ship: could not resolve main worktree path")


def _detach_and_remove_worktree(wt: Path, main_repo: Path) -> tuple[str | None, str | None]:
    _run(["git", "checkout", "--detach", "HEAD"], cwd=wt, check=False)
    try:
        os.chdir(str(main_repo))
    except OSError:
        pass
    rm = _run(
        ["git", "worktree", "remove", "--force", str(wt)],
        cwd=main_repo,
        capture=True,
        check=False,
    )
    if rm.returncode == 0:
        return str(wt), None
    _run(["git", "worktree", "prune"], cwd=main_repo, check=False)
    detail = (rm.stderr or rm.stdout or "").strip()
    sys.stderr.write(
        f"gh-ship: warning: could not delete worktree directory '{wt}' (likely locked by caller CWD); continuing merge. {detail}\n"
    )
    return None, str(wt)


def _run_rebase_verification(wt: Path, verify_cmd: str) -> None:
    if verify_cmd:
        if os.name == "nt":
            pwsh = shutil.which("pwsh")
            if pwsh:
                _run([pwsh, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", verify_cmd], cwd=wt)
            else:
                _run(["cmd.exe", "/d", "/s", "/c", verify_cmd], cwd=wt)
        else:
            _run(["sh", "-c", verify_cmd], cwd=wt)
        return
    pkg_path = wt / "package.json"
    if not pkg_path.is_file():
        return
    scripts = json.loads(pkg_path.read_text(encoding="utf-8")).get("scripts", {})
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm") or "npm.cmd"
    if "quality:full" in scripts:
        sys.stdout.write("==> Post-rebase verify: npm run quality:full\n")
        sys.stdout.flush()
        _run([npm_cmd, "run", "quality:full"], cwd=wt)
        return
    for name in ("quality", "build", "test"):
        if name in scripts:
            sys.stdout.write(f"==> Post-rebase verify: npm run {name}\n")
            sys.stdout.flush()
            _run([npm_cmd, "run", name], cwd=wt)


def _pr_merge_state(pr_number: int, cwd: Path) -> str:
    proc = _run(
        ["gh", "pr", "view", str(pr_number), "--json", "mergeStateStatus", "--jq", ".mergeStateStatus"],
        cwd=cwd,
        capture=True,
        check=False,
    )
    return proc.stdout.strip().upper() if proc.returncode == 0 else ""


def _repo_auto_merge_allowed(cwd: Path) -> bool:
    proc = _run(
        ["gh", "repo", "view", "--json", "autoMergeAllowed", "--jq", ".autoMergeAllowed"],
        cwd=cwd,
        capture=True,
        check=False,
    )
    return proc.returncode == 0 and proc.stdout.strip().lower() == "true"


def _normalize_rollup_check(item: dict[str, object]) -> dict[str, str]:
    typename = str(item.get("__typename") or "")
    if typename == "StatusContext" or ("context" in item and "name" not in item):
        state = str(item.get("state") or "").upper()
        if state == "SUCCESS":
            bucket = "pass"
        elif state in ("PENDING", "EXPECTED", ""):
            bucket = "pending"
        else:
            bucket = "fail"
        return {
            "name": str(item.get("context") or ""),
            "state": state,
            "bucket": bucket,
            "link": str(item.get("targetUrl") or ""),
        }

    status = str(item.get("status") or "").upper()
    conclusion = str(item.get("conclusion") or "").upper()
    if status != "COMPLETED" or not conclusion:
        bucket = "pending"
    elif conclusion in ("SUCCESS", "NEUTRAL"):
        bucket = "pass"
    elif conclusion == "SKIPPED":
        bucket = "skipping"
    elif conclusion == "CANCELLED":
        bucket = "cancel"
    else:
        bucket = "fail"
    return {
        "name": str(item.get("name") or ""),
        "state": conclusion or status,
        "bucket": bucket,
        "link": str(item.get("detailsUrl") or ""),
    }


def _fetch_pr_checks(pr_number: int, cwd: Path) -> tuple[list[dict[str, str]], str]:
    # Use `gh pr view --json statusCheckRollup` instead of `gh pr checks --json`
    # so older gh releases (e.g. Ubuntu apt gh 2.46) are supported too.
    proc = _run(
        ["gh", "pr", "view", str(pr_number), "--json", "statusCheckRollup"],
        cwd=cwd,
        capture=True,
        check=False,
    )
    combined = f"{proc.stdout}\n{proc.stderr}"
    if proc.returncode != 0:
        return [], combined
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return [], combined
    rollup = payload.get("statusCheckRollup") if isinstance(payload, dict) else None
    if not isinstance(rollup, list):
        return [], combined
    rows = [_normalize_rollup_check(item) for item in rollup if isinstance(item, dict)]
    return rows, combined


def _watch_checks(pr_number: int, cwd: Path, timeout_sec: int = 900) -> tuple[list[dict[str, str]], bool]:
    start = time.monotonic()
    last_sig = ""
    registered_at: float | None = None
    while True:
        elapsed = time.monotonic() - start
        if elapsed > timeout_sec:
            sys.stderr.write(f"gh-ship: timed out waiting for checks on PR #{pr_number}\n")
            raise SystemExit(1)

        rows, combined = _fetch_pr_checks(pr_number, cwd)

        if not rows:
            if elapsed < 180:
                if last_sig != "__waiting__":
                    sys.stdout.write(f"==> Waiting for GitHub checks to register on PR #{pr_number}...\n")
                    sys.stdout.flush()
                    last_sig = "__waiting__"
                time.sleep(3)
                continue
            sys.stderr.write(f"gh-ship: no checks reported for PR #{pr_number}\n{combined}\n")
            raise SystemExit(1)

        if registered_at is None:
            registered_at = time.monotonic()

        sig = " | ".join(
            f"{r.get('name')}={r.get('bucket')}"
            for r in sorted(rows, key=lambda x: str(x.get("name", "")))
        )
        if sig != last_sig:
            sys.stdout.write(f"==> Checks PR #{pr_number}: {sig}\n")
            sys.stdout.flush()
            last_sig = sig

        failed = [r for r in rows if r.get("bucket") in ("fail", "cancel")]
        if failed:
            for r in failed:
                sys.stderr.write(f"FAIL {r.get('name')} ({r.get('bucket')}): {r.get('link', '')}\n")
            raise SystemExit(1)

        pending = [r for r in rows if r.get("bucket") == "pending"]
        passed = [r for r in rows if r.get("bucket") == "pass"]

        if not pending and passed:
            merge_state = _pr_merge_state(pr_number, cwd)
            since_reg = time.monotonic() - registered_at
            if merge_state == "BLOCKED":
                if since_reg < 90:
                    if last_sig != "__waiting_required__":
                        sys.stdout.write(
                            f"==> PR #{pr_number} still BLOCKED (waiting for required CI checks to register)...\n"
                        )
                        sys.stdout.flush()
                        last_sig = "__waiting_required__"
                    time.sleep(5)
                    continue
                return rows, True
            has_non_external = any("gitguardian" not in str(r.get("name", "")).lower() for r in rows)
            if not has_non_external and since_reg < 15:
                time.sleep(4)
                continue
            return rows, False

        time.sleep(4)


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(
        prog="gh-ship",
        description="Rebase feature branch (isolated worktree or in-place checkout) onto base, push, open/reuse PR, watch CI race-free, and optionally squash merge + sync base.",
    )
    parser.add_argument(
        "--worktree",
        default=".",
        help="Target git worktree or checkout path to ship (default: current directory).",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Explicitly ship a feature branch in the main checkout (default behavior when --worktree resolves to main checkout).",
    )
    parser.add_argument("--title", required=True, help="PR title (used when creating a new PR).")
    parser.add_argument("--body-file", required=True, help="Path to PR body markdown file.")
    parser.add_argument(
        "--cleanup-body-file",
        action="store_true",
        help="Delete --body-file automatically after shipping succeeds.",
    )
    parser.add_argument("--base", default="main", help="Target base branch (default: main).")
    parser.add_argument("--verify-cmd", default="", help="Custom verification command to run after rebase.")
    parser.add_argument("--skip-rebase-verify", action="store_true", help="Skip automatic verification after rebase.")
    parser.add_argument(
        "--merge",
        action="store_true",
        help="After CI passes, clean up worktree (or switch back to base), squash-merge PR, and fast-forward base.",
    )
    args = parser.parse_args(argv)

    started = time.monotonic()
    wt = Path(args.worktree).resolve()
    body_file = Path(args.body_file).resolve()
    if not wt.is_dir():
        sys.stderr.write(f"gh-ship: worktree directory not found: {wt}\n")
        return 2
    if not body_file.is_file():
        sys.stderr.write(f"gh-ship: body file not found: {body_file}\n")
        return 2

    dirty = _run(["git", "status", "--porcelain"], cwd=wt, capture=True).stdout.strip()
    if dirty:
        sys.stderr.write(f"gh-ship: worktree has uncommitted changes:\n{dirty}\n")
        return 2

    branch = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=wt, capture=True).stdout.strip()
    if branch in ("HEAD", args.base, "main", "master"):
        sys.stderr.write(f"gh-ship: refusing to ship protected/detached branch: {branch}\n")
        return 2

    main_repo = _resolve_main_repo(wt)
    is_isolated_worktree = wt != main_repo

    _run(["git", "fetch", "origin", args.base, "--tags"], cwd=wt)
    base_ref = f"origin/{args.base}"
    base_sha = _run(["git", "rev-parse", base_ref], cwd=wt, capture=True).stdout.strip()
    merge_base = _run(["git", "merge-base", "HEAD", base_ref], cwd=wt, capture=True).stdout.strip()

    rebased = False
    if merge_base != base_sha:
        sys.stdout.write(f"==> Rebasing {branch} onto {base_ref} ({base_sha[:8]})...\n")
        sys.stdout.flush()
        rb = _run(["git", "rebase", base_ref], cwd=wt, check=False)
        if rb.returncode != 0:
            _run(["git", "rebase", "--abort"], cwd=wt, check=False)
            sys.stderr.write(f"gh-ship: rebase conflict against {base_ref}; aborted cleanly.\n")
            return 3
        rebased = True
        if not args.skip_rebase_verify:
            _run_rebase_verification(wt, args.verify_cmd)

    remote_head = _run(["git", "ls-remote", "--heads", "origin", branch], cwd=wt, capture=True).stdout.strip()
    push_cmd = ["git", "push", "-u", "origin", branch]
    if remote_head:
        push_cmd.insert(2, "--force-with-lease")
    _run(push_cmd, cwd=wt)

    existing_raw = _run(
        ["gh", "pr", "list", "--head", branch, "--base", args.base, "--state", "open", "--json", "number,url"],
        cwd=wt,
        capture=True,
    ).stdout
    existing = json.loads(existing_raw) if existing_raw.strip() else []
    if existing:
        pr_number = int(existing[0]["number"])
        pr_url = str(existing[0]["url"])
    else:
        created_out = _run(
            [
                "gh",
                "pr",
                "create",
                "--base",
                args.base,
                "--head",
                branch,
                "--title",
                args.title,
                "--body-file",
                str(body_file),
            ],
            cwd=wt,
            capture=True,
        ).stdout.strip()
        if created_out:
            sys.stdout.write(created_out + "\n")
            sys.stdout.flush()
        match = re.search(r"(https://[^\s]+/pull/(\d+))\b", created_out)
        if match:
            pr_url = match.group(1)
            pr_number = int(match.group(2))
        else:
            view = json.loads(
                _run(["gh", "pr", "view", branch, "--json", "number,url"], cwd=wt, capture=True).stdout
            )
            pr_number = int(view["number"])
            pr_url = str(view["url"])

    checks, checks_blocked = _watch_checks(pr_number, cwd=wt)

    if not args.merge:
        if args.cleanup_body_file:
            body_file.unlink(missing_ok=True)
        print(
            json.dumps(
                {
                    "status": "WAITING_REQUIRED_CHECKS" if checks_blocked else "READY",
                    "pr": pr_number,
                    "url": pr_url,
                    "branch": branch,
                    "mode": "worktree" if is_isolated_worktree else "in-place",
                    "rebased": rebased,
                    "checks": [{"name": c.get("name"), "bucket": c.get("bucket")} for c in checks],
                    "bodyFileRemoved": bool(args.cleanup_body_file),
                    "elapsedSec": round(time.monotonic() - started, 2),
                },
                ensure_ascii=False,
            )
        )
        return 0

    if checks_blocked:
        if not _repo_auto_merge_allowed(main_repo):
            sys.stderr.write(
                f"gh-ship: PR #{pr_number} is still BLOCKED waiting for required CI checks and auto-merge is disabled.\n"
            )
            return 4
        _run(["gh", "pr", "merge", str(pr_number), "--auto", "--squash", "--delete-branch"], cwd=main_repo)
        wt_removed: str | None = None
        wt_pending: str | None = None
        if is_isolated_worktree:
            wt_removed, wt_pending = _detach_and_remove_worktree(wt, main_repo)
        else:
            _run(["git", "checkout", args.base], cwd=main_repo)
        ref_check = _run(
            ["git", "show-ref", "--verify", "--quiet", f"refs/heads/{branch}"],
            cwd=main_repo,
            check=False,
        )
        if ref_check.returncode == 0:
            _run(["git", "branch", "-D", branch], cwd=main_repo)
        if args.cleanup_body_file:
            body_file.unlink(missing_ok=True)
        print(
            json.dumps(
                {
                    "status": "AUTO_MERGE_QUEUED",
                    "pr": pr_number,
                    "url": pr_url,
                    "branch": branch,
                    "mode": "worktree" if is_isolated_worktree else "in-place",
                    "rebased": rebased,
                    "worktreeRemoved": wt_removed,
                    "worktreePendingCleanup": wt_pending,
                    "checks": [{"name": c.get("name"), "bucket": c.get("bucket")} for c in checks],
                    "bodyFileRemoved": bool(args.cleanup_body_file),
                    "elapsedSec": round(time.monotonic() - started, 2),
                },
                ensure_ascii=False,
            )
        )
        return 0

    wt_removed = None
    wt_pending = None
    if is_isolated_worktree:
        wt_removed, wt_pending = _detach_and_remove_worktree(wt, main_repo)
    else:
        _run(["git", "checkout", args.base], cwd=main_repo)

    _run(["gh", "pr", "merge", str(pr_number), "--squash", "--delete-branch"], cwd=main_repo)
    _run(["git", "fetch", "origin", args.base, "--prune", "--tags"], cwd=main_repo)

    ref_check = _run(
        ["git", "show-ref", "--verify", "--quiet", f"refs/heads/{branch}"],
        cwd=main_repo,
        check=False,
    )
    if ref_check.returncode == 0:
        _run(["git", "branch", "-D", branch], cwd=main_repo)

    main_branch = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=main_repo, capture=True).stdout.strip()
    main_dirty = _run(["git", "status", "--porcelain"], cwd=main_repo, capture=True).stdout.strip()
    fast_forwarded = False
    if main_branch == args.base and not main_dirty:
        _run(["git", "merge", "--ff-only", f"origin/{args.base}"], cwd=main_repo)
        fast_forwarded = True
    main_head = _run(["git", "rev-parse", "--short", "HEAD"], cwd=main_repo, capture=True).stdout.strip()

    if args.cleanup_body_file:
        body_file.unlink(missing_ok=True)

    print(
        json.dumps(
            {
                "status": "MERGED",
                "pr": pr_number,
                "url": pr_url,
                "branch": branch,
                "mode": "worktree" if is_isolated_worktree else "in-place",
                "rebased": rebased,
                "worktreeRemoved": wt_removed,
                "worktreePendingCleanup": wt_pending,
                "fastForwarded": fast_forwarded,
                "mainHead": main_head,
                "bodyFileRemoved": bool(args.cleanup_body_file),
                "elapsedSec": round(time.monotonic() - started, 2),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
