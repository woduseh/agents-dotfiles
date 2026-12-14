#!/usr/bin/env python3
"""Verify cross-platform repository invariants for agents-dotfiles."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync as sync_mod  # noqa: E402


def normalize_rel(raw: str) -> str:
    return raw.replace("\\", "/").lstrip("./")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify repository invariants.")
    parser.add_argument(
        "--repo-root",
        default=str(Path(__file__).resolve().parent.parent),
        help="Repository root directory.",
    )
    args = parser.parse_args(argv)
    root = Path(args.repo_root).resolve()
    problems: list[str] = []

    def add_problem(msg: str) -> None:
        problems.append(msg)

    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        print(f"[FAIL] Missing manifest.json at {manifest_path}")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))

    # 1. Profiles & runtime fragments
    profiles = manifest.get("profiles") or {}
    if not isinstance(profiles, dict) or not profiles:
        add_problem("manifest.json: must define at least one profile.")

    referenced_fragments: set[str] = set()
    with tempfile.TemporaryDirectory() as tmp_home_str:
        tmp_home = Path(tmp_home_str)
        for pname, spec in profiles.items():
            try:
                pctx = sync_mod.resolve_profile(manifest, tmp_home, pname)
                sync_mod.validate_manifest(manifest, tmp_home, pctx)
            except Exception as exc:
                add_problem(f"manifest.json: profile '{pname}' invalid: {exc}")
                continue
            for frag in spec.get("runtimeFragments") or []:
                rel = normalize_rel(str(frag))
                referenced_fragments.add(rel)
                if not (root / rel).is_file():
                    add_problem(f"manifest.json: missing runtime fragment '{rel}'.")

    # 2. Instructions, static files, and bin scripts
    seen_homes: set[str] = set()
    seen_repos: set[str] = set()

    for entry in manifest.get("instructions") or []:
        home_rel = normalize_rel(str(entry["home"]))
        base_rel = normalize_rel(str(entry["base"]))
        if home_rel.lower() in seen_homes:
            add_problem(f"manifest.json: duplicate Home entry '{home_rel}'.")
        seen_homes.add(home_rel.lower())
        if base_rel.lower() in seen_repos:
            add_problem(f"manifest.json: duplicate Repository entry '{base_rel}'.")
        seen_repos.add(base_rel.lower())
        if not (root / base_rel).is_file():
            add_problem(f"manifest.json: missing instruction base '{base_rel}'.")
        for pname, frags in (entry.get("profileFragments") or {}).items():
            if pname not in profiles:
                add_problem(f"manifest.json: instruction '{entry['name']}' references unknown profile '{pname}'.")
            for frag in frags or []:
                rel = normalize_rel(str(frag))
                referenced_fragments.add(rel)
                if not (root / rel).is_file():
                    add_problem(f"manifest.json: missing profile fragment '{rel}'.")

    for entry in manifest.get("files") or []:
        home_rel = normalize_rel(str(entry["home"]))
        repo_rel = normalize_rel(str(entry["repository"]))
        if home_rel.lower() in seen_homes:
            add_problem(f"manifest.json: duplicate Home entry '{home_rel}'.")
        seen_homes.add(home_rel.lower())
        if repo_rel.lower() in seen_repos:
            add_problem(f"manifest.json: duplicate Repository entry '{repo_rel}'.")
        seen_repos.add(repo_rel.lower())
        if not (root / repo_rel).is_file():
            add_problem(f"manifest.json: missing file '{repo_rel}'.")

    bin_stems_manifest: set[str] = set()
    for entry in manifest.get("binScripts") or []:
        stem = str(entry["stem"])
        repo_rel = normalize_rel(str(entry["repository"]))
        if stem.lower() in bin_stems_manifest:
            add_problem(f"manifest.json: duplicate binScripts stem '{stem}'.")
        bin_stems_manifest.add(stem.lower())
        if repo_rel.lower() in seen_repos:
            add_problem(f"manifest.json: duplicate Repository entry '{repo_rel}'.")
        seen_repos.add(repo_rel.lower())
        if not (root / repo_rel).is_file():
            add_problem(f"manifest.json: missing bin script '{repo_rel}'.")

    # 3. Orphaned runtime/profile fragments under config/
    runtime_dir = root / "config/runtime"
    if runtime_dir.is_dir():
        for frag_file in sorted(runtime_dir.glob("*.md")):
            rel = frag_file.relative_to(root).as_posix()
            if rel not in referenced_fragments:
                add_problem(f"{rel}: runtime fragment is not referenced in manifest.json.")
    for suffix_file in sorted((root / "config").rglob("*.*.md")):
        rel = suffix_file.relative_to(root).as_posix()
        if rel not in referenced_fragments:
            add_problem(f"{rel}: profile addendum is not referenced in manifest.json.")

    # 4. Cross-OS rendering & leakage invariants
    windows_only_markers = ("ps-run", "npm.cmd", "agy-hook", "PowerShell 5.1")
    oracle_only_markers = ("Oracle ARM64", "uimori-app-1", "tia-workspace-*")
    with tempfile.TemporaryDirectory() as tmp_home_str:
        tmp_home = Path(tmp_home_str)
        for pname in profiles:
            pctx = sync_mod.resolve_profile(manifest, tmp_home, pname)
            for entry in manifest.get("instructions") or []:
                rendered_bytes = sync_mod.render_instruction_bytes(root, tmp_home, manifest, pctx, entry)
                if b"\r" in rendered_bytes:
                    add_problem(f"Rendered {entry['home']} ({pname}) contains CR characters; expected LF only.")
                rendered = rendered_bytes.decode("utf-8")
                if pctx.platform == "linux":
                    for marker in windows_only_markers:
                        if marker in rendered:
                            add_problem(f"Rendered {entry['home']} ({pname}) leaks Windows-only token '{marker}'.")
                    if pname == "linux":
                        for marker in oracle_only_markers:
                            if marker in rendered:
                                add_problem(f"Rendered {entry['home']} (linux) leaks Oracle-only token '{marker}'.")
                elif pctx.platform == "windows":
                    for marker in oracle_only_markers:
                        if marker in rendered:
                            add_problem(f"Rendered {entry['home']} ({pname}) leaks Oracle-only token '{marker}'.")

    # 5. scripts/bin parity with manifest.json and scripts/build-shims.ps1
    bin_dir = root / "scripts/bin"
    if bin_dir.is_dir():
        bin_files = sorted(p for p in bin_dir.iterdir() if p.is_file())
        py_stems: list[str] = []
        for f in bin_files:
            rel = f"scripts/bin/{f.name}"
            if rel.lower() not in seen_repos:
                add_problem(f"{rel}: not listed in manifest.json binScripts.")
            if f.suffix == ".py":
                py_stems.append(f.stem)
            elif f.suffix == ".cmd":
                add_problem(f"{rel}: retired .cmd wrapper found. Build native .exe shims via scripts/build-shims.ps1.")

        build_shims = root / "scripts/build-shims.ps1"
        if build_shims.is_file():
            build_text = build_shims.read_text(encoding="utf-8-sig")
            match = re.search(r"\$pyTools\s*=\s*@\(([^)]*)\)", build_text)
            if not match:
                add_problem("scripts/build-shims.ps1: could not find $pyTools array.")
            else:
                shim_tools = re.findall(r"'([^']+)'", match.group(1))
                expected_tools = [s for s in py_stems if s != "ps-run"]
                for stem in expected_tools:
                    if stem not in shim_tools:
                        add_problem(f"scripts/bin/{stem}.py: missing from $pyTools in scripts/build-shims.ps1.")
                for tool in shim_tools:
                    if tool not in expected_tools:
                        add_problem(f"scripts/build-shims.ps1: $pyTools lists '{tool}' but scripts/bin/{tool}.py does not exist.")
        if not (root / "scripts/shims/ps-run.rs").is_file():
            add_problem("scripts/shims/ps-run.rs: missing dedicated native shim for ps-run.")

    # 6. Antigravity hooks template <-> agy-hook.rs parity
    hooks_path = root / "config/antigravity/hooks.json"
    hook_src_path = root / "scripts/shims/agy-hook.rs"
    if hooks_path.is_file() and hook_src_path.is_file():
        hooks = json.loads(hooks_path.read_text(encoding="utf-8-sig"))
        spec = hooks.get("antigravity-speedup") if isinstance(hooks, dict) else None
        if not isinstance(spec, dict) or not spec.get("enabled"):
            add_problem("config/antigravity/hooks.json: antigravity-speedup must exist and have enabled=true.")
        else:
            hook_src = hook_src_path.read_text(encoding="utf-8-sig")
            for entry in spec.get("PreToolUse") or []:
                matcher = str(entry.get("matcher") or "")
                for tool in [t for t in matcher.split("|") if t]:
                    if f'"{tool}"' not in hook_src:
                        add_problem(
                            f"config/antigravity/hooks.json: PreToolUse matcher tool '{tool}' is not handled in scripts/shims/agy-hook.rs."
                        )
                for h in entry.get("hooks") or []:
                    if str(h.get("command") or "") != "{{AGY_HOOK_EXE}}":
                        add_problem("config/antigravity/hooks.json: PreToolUse hook command must be '{{AGY_HOOK_EXE}}'.")
            for h in spec.get("SessionStart") or []:
                if str(h.get("command") or "") != "{{AGY_HOOK_EXE}}":
                    add_problem("config/antigravity/hooks.json: SessionStart hook command must be '{{AGY_HOOK_EXE}}'.")
            for entry in spec.get("PostToolUse") or []:
                for h in entry.get("hooks") or []:
                    if str(h.get("command") or "") != "{{AGY_HOOK_EXE}}":
                        add_problem("config/antigravity/hooks.json: PostToolUse hook command must be '{{AGY_HOOK_EXE}}'.")

    # 7. Root CLAUDE.md pointer
    claude_ptr = root / "CLAUDE.md"
    if claude_ptr.is_file():
        ptr_text = claude_ptr.read_text(encoding="utf-8-sig").strip()
        m = re.match(r"^@(.+)$", ptr_text)
        if m and not (root / m.group(1).strip()).is_file():
            add_problem(f"CLAUDE.md: target '{m.group(1).strip()}' does not exist.")

    # 8. Relative links in top-level docs
    for doc_rel in ("AGENTS.md", "README.md", "README.ko.md"):
        doc_path = root / doc_rel
        if not doc_path.is_file():
            continue
        doc_text = doc_path.read_text(encoding="utf-8-sig")
        for m in re.finditer(r"\]\(([^)\s]+)\)", doc_text):
            raw_target = m.group(1)
            if re.match(r"^(https?://|mailto:|#)", raw_target):
                continue
            clean_target = raw_target.split("#", 1)[0]
            if not clean_target:
                continue
            if not (doc_path.parent / clean_target).exists():
                add_problem(f"{doc_rel}: broken relative link '{raw_target}'.")

    # 9. Referenced scripts in AGENTS.md and CI workflow
    for ref_doc in ("AGENTS.md", ".github/workflows/quality.yml"):
        ref_path = root / ref_doc
        if not ref_path.is_file():
            continue
        ref_text = ref_path.read_text(encoding="utf-8-sig")
        for m in re.finditer(r"\./(scripts/[A-Za-z0-9._/-]+\.(?:ps1|sh|py))", ref_text):
            script_rel = m.group(1)
            if not (root / script_rel).is_file():
                add_problem(f"{ref_doc}: references missing script './{script_rel}'.")

    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        return 1

    print(
        f"[OK] Repository invariants passed ({len(profiles)} profiles, {len(seen_repos)} managed sources, docs links, shims, and hooks verified)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
