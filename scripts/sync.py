#!/usr/bin/env python3
"""Cross-platform sync engine for agents-dotfiles (Windows, Linux, Oracle ARM64)."""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any

SKILL_NAME_RE = re.compile(r"^[a-z0-9-]{1,64}$")
VALID_PLATFORMS = frozenset({"windows", "linux"})


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


@dataclasses.dataclass(frozen=True)
class ProfileContext:
    name: str
    platform: str
    source: str
    chain: tuple[str, ...]
    runtime_fragments: tuple[str, ...]


def normalize_rel(raw: str) -> str:
    return raw.replace("\\", "/").lstrip("./")


def is_link_entry(path: Path) -> bool:
    if path.is_symlink():
        return True
    if hasattr(os.path, "isjunction") and os.path.isjunction(path):
        return True
    try:
        st = os.lstat(path)
    except OSError:
        return False
    attrs = getattr(st, "st_file_attributes", 0)
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(reparse and (attrs & reparse))


def lexical_abspath(path: Path | str) -> Path:
    return Path(os.path.abspath(os.path.normpath(str(path))))


def _norm_prefix(path: Path) -> str:
    norm = os.path.normcase(str(path)).rstrip("\\/")
    return norm + os.sep


def _is_within(path: Path, root: Path) -> bool:
    norm_path = os.path.normcase(str(path))
    return norm_path.startswith(_norm_prefix(root))


def _same_path(a: Path, b: Path) -> bool:
    return os.path.normcase(str(a)) == os.path.normcase(str(b))


def get_home_path(home_root: Path, relative: str, description: str) -> Path:
    if not relative or relative.startswith(("/", "\\")) or Path(relative).is_absolute():
        raise ValueError(f"{description} must be inside HomePath: {relative}")
    if re.match(r"^[A-Za-z]:", relative):
        raise ValueError(f"{description} must be inside HomePath: {relative}")
    full = lexical_abspath(os.path.join(str(home_root), relative))
    if not _is_within(full, home_root):
        raise ValueError(f"{description} must be inside HomePath: {relative}")
    return full


def assert_no_links(path: Path, home_root: Path) -> None:
    current = lexical_abspath(path)
    while not _same_path(current, home_root) and _is_within(current, home_root):
        if os.path.lexists(current) and is_link_entry(current):
            raise RuntimeError(f"Refusing operation through a link: {current}")
        parent = current.parent
        if parent == current:
            break
        current = parent


def resolve_profile(
    manifest: dict[str, Any],
    home_root: Path,
    explicit: str | None,
) -> ProfileContext:
    profiles = manifest.get("profiles") or {}
    if not isinstance(profiles, dict) or not profiles:
        raise ValueError("manifest.json must define at least one profile")

    source = "flag"
    chosen = (explicit or "").strip()
    if not chosen:
        env_profile = os.environ.get("AGENTS_DOTFILES_PROFILE", "").strip()
        if env_profile:
            chosen = env_profile
            source = "env"
    if not chosen:
        state_rel = str(manifest.get("profileStateFile", "")).strip()
        if state_rel:
            state_path = get_home_path(home_root, state_rel, "Profile state file")
            if os.path.lexists(state_path) and not is_link_entry(state_path) and state_path.is_file():
                saved = state_path.read_text(encoding="utf-8").strip()
                if saved:
                    chosen = saved
                    source = "saved"
    if not chosen:
        chosen = "windows" if os.name == "nt" else "linux"
        source = "default"

    if chosen not in profiles:
        valid = ", ".join(sorted(profiles.keys()))
        raise ValueError(f"Unknown profile '{chosen}'. Valid profiles: {valid}")

    chain_rev: list[str] = []
    seen: set[str] = set()
    cur: str | None = chosen
    while cur:
        if cur in seen:
            raise ValueError(f"Cycle detected in profile inheritance at '{cur}'")
        if cur not in profiles:
            raise ValueError(f"Profile '{chosen}' extends unknown profile '{cur}'")
        seen.add(cur)
        chain_rev.append(cur)
        spec = profiles[cur]
        cur = spec.get("extends")

    chain = tuple(reversed(chain_rev))
    platform = str(profiles[chosen].get("platform", "")).strip()
    if platform not in VALID_PLATFORMS:
        raise ValueError(f"Profile '{chosen}' has invalid platform '{platform}'")

    runtime_fragments: list[str] = []
    for pname in chain:
        spec = profiles[pname]
        p_plat = str(spec.get("platform", "")).strip()
        if p_plat != platform:
            raise ValueError(
                f"Profile '{chosen}' (platform '{platform}') cannot extend '{pname}' (platform '{p_plat}')"
            )
        for frag in spec.get("runtimeFragments") or []:
            runtime_fragments.append(str(frag))

    return ProfileContext(
        name=chosen,
        platform=platform,
        source=source,
        chain=chain,
        runtime_fragments=tuple(runtime_fragments),
    )


def bin_target_rel(stem: str, platform: str) -> str:
    return f"bin/{stem}.py" if platform == "windows" else f"bin/{stem}"


def validate_manifest(
    manifest: dict[str, Any],
    home_root: Path,
    profile: ProfileContext,
) -> tuple[list[str], list[str], list[Path]]:
    skills = list(manifest.get("skills") or [])
    removed_skills = list(manifest.get("removedSkills") or [])
    for skill in skills + removed_skills:
        if not isinstance(skill, str) or not SKILL_NAME_RE.match(skill):
            raise ValueError(f"Invalid skill name: {skill}")
    for skill in removed_skills:
        if skill in skills:
            raise ValueError(f"Skill is both installed and removed: {skill}")

    install_roots = list(manifest.get("skillInstallRoots") or [])
    for root in install_roots:
        for skill in skills + removed_skills:
            get_home_path(home_root, f"{root}/{skill}", "Skill path")

    managed_paths: list[Path] = []
    for entry in manifest.get("instructions") or []:
        managed_paths.append(get_home_path(home_root, entry["home"], "Instruction path"))
    for entry in manifest.get("files") or []:
        managed_paths.append(get_home_path(home_root, entry["home"], "Managed file path"))
    for entry in manifest.get("binScripts") or []:
        managed_paths.append(
            get_home_path(home_root, bin_target_rel(entry["stem"], profile.platform), "Bin script path")
        )
    for entry in manifest.get("directories") or []:
        managed_paths.append(get_home_path(home_root, entry["home"], "Managed directory path"))
    for root in install_roots:
        managed_paths.append(get_home_path(home_root, root, "Skill install root"))
    for key, label in (
        ("claudeSettings", "Claude settings"),
        ("antigravityHooks", "Antigravity hooks"),
        ("localOverlay", "Local overlay"),
        ("profileStateFile", "Profile state file"),
    ):
        val = manifest.get(key)
        if val:
            managed_paths.append(get_home_path(home_root, str(val), label))

    removed_paths_raw = list(manifest.get("removedPaths") or [])
    if profile.platform == "linux":
        for entry in manifest.get("binScripts") or []:
            removed_paths_raw.append(f"bin/{entry['stem']}.py")

    removed_paths = [get_home_path(home_root, rel, "Removed path") for rel in removed_paths_raw]
    for removed in removed_paths:
        for managed in managed_paths:
            if _same_path(managed, removed) or _is_within(managed, removed):
                raise ValueError(f"Path is both managed and removed: {removed}")

    return skills, removed_skills, removed_paths


def render_instruction_bytes(
    repo_root: Path,
    home_root: Path,
    manifest: dict[str, Any],
    profile: ProfileContext,
    entry: dict[str, Any],
) -> bytes:
    base_path = repo_root / entry["base"]
    if not base_path.is_file():
        raise FileNotFoundError(f"Missing instruction base file: {base_path}")
    base_text = base_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip()

    fragment_rels: list[str] = list(profile.runtime_fragments)
    per_profile = entry.get("profileFragments") or {}
    for pname in profile.chain:
        for rel in per_profile.get(pname) or []:
            fragment_rels.append(str(rel))

    runtime_parts: list[str] = []
    for rel in fragment_rels:
        frag_path = repo_root / rel
        if not frag_path.is_file():
            raise FileNotFoundError(f"Missing runtime fragment: {frag_path}")
        frag_text = frag_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip()
        if frag_text:
            runtime_parts.append(frag_text)

    sections = [base_text]
    if runtime_parts:
        assembled_runtime = runtime_parts[0]
        for part in runtime_parts[1:]:
            sep = "\n\n" if part.startswith("#") else "\n"
            assembled_runtime = f"{assembled_runtime}{sep}{part}"
        sections.append(assembled_runtime)

    local_rel = str(manifest.get("localOverlay", "")).strip()
    if local_rel:
        local_path = get_home_path(home_root, local_rel, "Local overlay")
        if os.path.lexists(local_path):
            assert_no_links(local_path, home_root)
            if local_path.is_file():
                local_text = local_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip()
                if local_text:
                    sections.append(local_text)

    rendered = "\n\n".join(sections) + "\n"
    return rendered.encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def tree_index(root: Path) -> dict[str, str] | None:
    if not os.path.lexists(root) or is_link_entry(root) or not root.is_dir():
        return None
    index: dict[str, str] = {}
    for dirpath, _dirnames, filenames in os.walk(root, followlinks=False):
        for fname in filenames:
            full = Path(dirpath) / fname
            rel = full.relative_to(root).as_posix()
            index[rel] = sha256_file(full)
    return index


def make_backup_root(home_root: Path) -> Path:
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    token = uuid.uuid4().hex[:8]
    return lexical_abspath(home_root / ".agents-dotfiles-backups" / f"{stamp}-{token}")


def backup_existing(target: Path, rel_path: str, home_root: Path, backup_root: Path) -> None:
    if not os.path.lexists(target):
        return
    backup = get_home_path(backup_root, rel_path, "Backup path")
    assert_no_links(backup.parent, home_root)
    backup.parent.mkdir(parents=True, exist_ok=True)
    if is_link_entry(target):
        os.rename(target, backup)
    elif target.is_dir():
        shutil.copytree(target, backup, symlinks=True, dirs_exist_ok=True)
    else:
        shutil.copy2(target, backup)


def move_to_backup(
    target: Path,
    label: str,
    home_root: Path,
    backup_root: Path,
    apply: bool,
) -> None:
    assert_no_links(target.parent, home_root)
    if not os.path.lexists(target):
        return
    rel = os.path.relpath(str(target), str(home_root))
    backup = get_home_path(backup_root, rel, "Backup path")
    assert_no_links(backup.parent, home_root)
    if os.path.lexists(backup) and is_link_entry(backup):
        raise RuntimeError(f"Refusing backup through a link: {backup}")
    print(f"[REMOVE] {label} -> backup {backup}")
    if not apply:
        return
    backup.parent.mkdir(parents=True, exist_ok=True)
    # os.rename relocates directories, symlinks, and Windows NTFS junctions
    # without traversing links or deleting target contents.
    os.rename(target, backup)


def write_managed_bytes(
    name: str,
    data: bytes,
    dest: Path,
    backup_rel: str | None,
    home_root: Path,
    backup_root: Path,
    apply: bool,
    executable: bool = False,
) -> None:
    assert_no_links(dest.parent, home_root)
    print(f"[COPY] {name} -> {dest}")
    if not apply:
        return
    if backup_rel:
        backup_existing(dest, backup_rel, home_root, backup_root)
    elif os.path.lexists(dest) and is_link_entry(dest):
        dest.unlink()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    if executable and os.name != "nt":
        os.chmod(dest, 0o755)


def copy_one_tree(
    name: str,
    src: Path,
    dest: Path,
    backup_rel: str | None,
    home_root: Path,
    backup_root: Path,
    apply: bool,
) -> None:
    if not src.is_dir():
        raise FileNotFoundError(f"Missing source for {name}: {src}")
    assert_no_links(dest.parent, home_root)
    if os.path.lexists(dest) and is_link_entry(dest):
        raise RuntimeError(f"Refusing operation through a link: {dest}")

    src_files = sorted(p for p in src.rglob("*") if p.is_file())
    print(f"[COPY] {name} ({len(src_files)} file(s)) -> {dest}")
    if not apply:
        return
    if backup_rel:
        backup_existing(dest, backup_rel, home_root, backup_root)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for src_file in src_files:
        rel = src_file.relative_to(src)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, target)


def check_same_bytes(name: str, local: Path, expected: bytes, require_executable: bool = False) -> bool:
    if not os.path.lexists(local) or is_link_entry(local) or not local.is_file():
        print(f"[MISSING] {name}")
        return False
    if sha256_file(local) != sha256_bytes(expected):
        print(f"[DIFF] {name}")
        return False
    if require_executable and os.name != "nt":
        if not (os.stat(local).st_mode & 0o111):
            print(f"[MODE] {name} (not executable)")
            return False
    print(f"[OK] {name}")
    return True


def check_same_tree(name: str, local: Path, repo: Path) -> bool:
    local_idx = tree_index(local)
    repo_idx = tree_index(repo)
    if local_idx is None or repo_idx is None:
        print(f"[MISSING] {name}")
        return False
    all_keys = sorted(set(local_idx.keys()) | set(repo_idx.keys()))
    diff = [k for k in all_keys if local_idx.get(k) != repo_idx.get(k)]
    if diff:
        print(f"[DIFF] {name} ({len(diff)} file(s))")
        return False
    print(f"[OK] {name} ({len(local_idx)} file(s))")
    return True


def check_permission_rules(manifest: dict[str, Any], home_root: Path, profile: ProfileContext) -> bool:
    settings_rel = manifest.get("claudeSettings")
    if not settings_rel:
        return True
    settings_path = get_home_path(home_root, str(settings_rel), "Claude settings")
    configured: dict[str, list[str]] = {"deny": [], "ask": []}
    if settings_path.is_file():
        try:
            settings = json.loads(settings_path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError:
            settings = {}
        perms = settings.get("permissions") if isinstance(settings, dict) else {}
        if isinstance(perms, dict):
            for kind in ("deny", "ask"):
                vals = perms.get(kind)
                if isinstance(vals, list):
                    configured[kind] = [str(v) for v in vals]

    rules_cfg = manifest.get("claudePermissionRules") or {}
    required: dict[str, list[str]] = {
        "deny": list(rules_cfg.get("deny") or []),
        "ask": list(rules_cfg.get("ask") or [])
        + list((rules_cfg.get("askByPlatform") or {}).get(profile.platform) or []),
    }

    missing: list[str] = []
    for kind in ("deny", "ask"):
        for rule in required[kind]:
            if rule not in configured[kind]:
                missing.append(f"{kind}: {rule}")

    if missing:
        for item in missing:
            print(f"[PERMISSION-MISSING] {item}")
        return False
    print("[OK] Claude permission rules")
    return True


def check_antigravity_hooks(manifest: dict[str, Any], home_root: Path, profile: ProfileContext) -> bool:
    if profile.platform != "windows" or os.name != "nt":
        print("[SKIP] Antigravity hook (Windows-only native binary)")
        return True
    hooks_rel = manifest.get("antigravityHooks")
    if not hooks_rel:
        return True
    hooks_path = get_home_path(home_root, str(hooks_rel), "Antigravity hooks")
    expected_exe = lexical_abspath(home_root / "bin/agy-hook.exe")
    if not hooks_path.is_file():
        print("[HOOK-CONFIG-MISSING] Install with: pwsh -NoProfile -File ./scripts/build-shims.ps1 -InstallHooks")
        return False
    try:
        hooks = json.loads(hooks_path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError:
        print(f"[HOOK-CONFIG-MISSING] Invalid JSON in {hooks_rel}")
        return False
    spec = hooks.get("antigravity-speedup") if isinstance(hooks, dict) else None
    if not isinstance(spec, dict) or not spec.get("enabled"):
        print(f"[HOOK-CONFIG-MISSING] Missing or disabled antigravity-speedup in {hooks_rel}; run: pwsh -NoProfile -File ./scripts/build-shims.ps1 -InstallHooks")
        return False
    session_start = spec.get("SessionStart") or []
    session_cmd = ""
    if isinstance(session_start, list) and session_start and isinstance(session_start[0], dict):
        session_cmd = str(session_start[0].get("command") or "")
    if not session_cmd or not _same_path(lexical_abspath(session_cmd), expected_exe):
        print(
            f"[HOOK-CONFIG-MISSING] Expected command '{expected_exe}' in {hooks_rel}; run: pwsh -NoProfile -File ./scripts/build-shims.ps1 -InstallHooks"
        )
        return False
    print("[OK] Antigravity hook")
    return True


def check_native_shims(
    manifest: dict[str, Any],
    repo_root: Path,
    home_root: Path,
    profile: ProfileContext,
) -> bool:
    if profile.platform != "windows" or os.name != "nt":
        print("[SKIP] Native shims (Windows-only binaries)")
        return True
    shims_dir = repo_root / "scripts/shims"
    if not shims_dir.is_dir():
        print("[SKIP] Native shims (no shim sources in repository)")
        return True
    pairs: list[tuple[str, str]] = [
        ("bin/agy-hook.exe", "scripts/shims/agy-hook.rs"),
        ("bin/ps-run.exe", "scripts/shims/ps-run.rs"),
        ("bin/python3.exe", "scripts/shims/python3-shim.rs"),
    ]
    for entry in manifest.get("binScripts") or []:
        pairs.append((f"bin/{entry['stem']}.exe", "scripts/shims/py-shim.rs"))

    stale: list[str] = []
    checked = 0
    for exe_rel, src_rel in pairs:
        src_path = repo_root / src_rel
        if not src_path.is_file():
            continue
        checked += 1
        exe_path = get_home_path(home_root, exe_rel, "Native shim binary")
        if not exe_path.is_file():
            stale.append(f"{exe_rel} (missing)")
            continue
        if exe_path.stat().st_mtime < src_path.stat().st_mtime:
            stale.append(f"{exe_rel} (older than {src_rel})")

    if stale:
        for item in stale:
            print(f"[SHIM-STALE] {item}; rebuild with: pwsh -NoProfile -File ./scripts/build-shims.ps1 -InstallHooks")
        return False
    print(f"[OK] Native shims ({checked} binaries up to date)")
    return True


def check_git_hook(repo_root: Path) -> bool:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0 or not _same_path(lexical_abspath(proc.stdout.strip()), repo_root):
        print("[SKIP] Git hook (this folder is not the root of a Git checkout)")
        return True
    cfg = subprocess.run(
        ["git", "-C", str(repo_root), "config", "--get", "core.hooksPath"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    configured = cfg.stdout.strip()
    if configured:
        resolved = lexical_abspath(os.path.join(str(repo_root), configured))
        if _same_path(resolved, lexical_abspath(repo_root / "hooks")):
            print("[OK] Git hook")
            return True
    print("[HOOK-MISSING] Connect it with: git config core.hooksPath hooks")
    return False


def run_check(
    manifest: dict[str, Any],
    repo_root: Path,
    home_root: Path,
    profile: ProfileContext,
    skills: list[str],
    removed_skills: list[str],
    removed_paths: list[Path],
) -> int:
    ok = True
    for entry in manifest.get("instructions") or []:
        expected = render_instruction_bytes(repo_root, home_root, manifest, profile, entry)
        dest = get_home_path(home_root, entry["home"], "Instruction path")
        if not check_same_bytes(entry["name"], dest, expected):
            ok = False

    for entry in manifest.get("files") or []:
        src = repo_root / entry["repository"]
        dest = get_home_path(home_root, entry["home"], "Managed file path")
        if not src.is_file():
            print(f"[MISSING] {entry['name']} (source missing: {entry['repository']})")
            ok = False
        elif not check_same_bytes(entry["name"], dest, src.read_bytes()):
            ok = False

    for entry in manifest.get("binScripts") or []:
        src = repo_root / entry["repository"]
        rel = bin_target_rel(entry["stem"], profile.platform)
        dest = get_home_path(home_root, rel, "Bin script path")
        if not src.is_file():
            print(f"[MISSING] {entry['name']} (source missing: {entry['repository']})")
            ok = False
        elif not check_same_bytes(
            entry["name"],
            dest,
            src.read_bytes(),
            require_executable=(profile.platform == "linux"),
        ):
            ok = False

    for entry in manifest.get("directories") or []:
        dest = get_home_path(home_root, entry["home"], "Managed directory path")
        if not check_same_tree(entry["name"], dest, repo_root / entry["repository"]):
            ok = False

    for install_root in manifest.get("skillInstallRoots") or []:
        for skill in skills:
            dest = get_home_path(home_root, f"{install_root}/{skill}", "Skill path")
            if not check_same_tree(f"Skill: {install_root}/{skill}", dest, repo_root / "skills" / skill):
                ok = False
        for skill in removed_skills:
            target = get_home_path(home_root, f"{install_root}/{skill}", "Removed skill path")
            if os.path.lexists(target):
                print(f"[REMOVE-PENDING] {install_root}/{skill}")
                ok = False

    for removed in removed_paths:
        if os.path.lexists(removed):
            rel = os.path.relpath(str(removed), str(home_root)).replace("\\", "/")
            print(f"[REMOVE-PENDING] {rel}")
            ok = False

    if not check_permission_rules(manifest, home_root, profile):
        ok = False
    if not check_antigravity_hooks(manifest, home_root, profile):
        ok = False
    if not check_native_shims(manifest, repo_root, home_root, profile):
        ok = False
    if not check_git_hook(repo_root):
        ok = False

    return 0 if ok else 1


def run_install(
    manifest: dict[str, Any],
    repo_root: Path,
    home_root: Path,
    profile: ProfileContext,
    skills: list[str],
    removed_skills: list[str],
    removed_paths: list[Path],
    apply: bool,
    save_profile: bool,
) -> int:
    backup_root = make_backup_root(home_root)

    for entry in manifest.get("instructions") or []:
        rendered = render_instruction_bytes(repo_root, home_root, manifest, profile, entry)
        dest = get_home_path(home_root, entry["home"], "Instruction path")
        write_managed_bytes(entry["name"], rendered, dest, entry["home"], home_root, backup_root, apply)

    for entry in manifest.get("files") or []:
        src = repo_root / entry["repository"]
        if not src.is_file():
            raise FileNotFoundError(f"Missing source for {entry['name']}: {src}")
        dest = get_home_path(home_root, entry["home"], "Managed file path")
        write_managed_bytes(entry["name"], src.read_bytes(), dest, entry["home"], home_root, backup_root, apply)

    for entry in manifest.get("binScripts") or []:
        src = repo_root / entry["repository"]
        if not src.is_file():
            raise FileNotFoundError(f"Missing source for {entry['name']}: {src}")
        rel = bin_target_rel(entry["stem"], profile.platform)
        dest = get_home_path(home_root, rel, "Bin script path")
        write_managed_bytes(
            entry["name"],
            src.read_bytes(),
            dest,
            rel,
            home_root,
            backup_root,
            apply,
            executable=(profile.platform == "linux"),
        )

    for entry in manifest.get("directories") or []:
        dest = get_home_path(home_root, entry["home"], "Managed directory path")
        copy_one_tree(
            entry["name"],
            repo_root / entry["repository"],
            dest,
            entry["home"],
            home_root,
            backup_root,
            apply,
        )

    for install_root in manifest.get("skillInstallRoots") or []:
        for skill in skills:
            rel_dest = f"{install_root}/{skill}"
            dest = get_home_path(home_root, rel_dest, "Skill path")
            copy_one_tree(
                f"Skill: {skill}",
                repo_root / "skills" / skill,
                dest,
                rel_dest,
                home_root,
                backup_root,
                apply,
            )
        for skill in removed_skills:
            target = get_home_path(home_root, f"{install_root}/{skill}", "Removed skill path")
            assert_no_links(target.parent, home_root)
            if os.path.lexists(target) and not is_link_entry(target) and not target.is_dir():
                raise RuntimeError(f"Expected a skill directory: {target}")
            move_to_backup(target, f"Skill: {skill}", home_root, backup_root, apply)

    for removed in removed_paths:
        rel = os.path.relpath(str(removed), str(home_root)).replace("\\", "/")
        move_to_backup(removed, f"Path: {rel}", home_root, backup_root, apply)

    state_rel = str(manifest.get("profileStateFile", "")).strip()
    if save_profile and state_rel and profile.source == "flag":
        state_path = get_home_path(home_root, state_rel, "Profile state file")
        assert_no_links(state_path.parent, home_root)
        print(f"[PROFILE-SAVE] {profile.name} -> {state_path}")
        if apply:
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_bytes(f"{profile.name}\n".encode("utf-8"))

    if not apply:
        print("Dry run only. Re-run with --apply to copy files and remove retired skills and paths.")
    elif backup_root.exists():
        print(f"Backup: {backup_root}")
    return 0


def run_export(
    manifest: dict[str, Any],
    repo_root: Path,
    home_root: Path,
    profile: ProfileContext,
    skills: list[str],
    apply: bool,
) -> int:
    for entry in manifest.get("instructions") or []:
        print(f"[SKIP] {entry['name']} (assembled from base + runtime profile; edit repository files directly)")

    for entry in manifest.get("files") or []:
        src = get_home_path(home_root, entry["home"], "Managed file path")
        dest = repo_root / entry["repository"]
        if not src.is_file():
            raise FileNotFoundError(f"Missing local file for {entry['name']}: {src}")
        print(f"[COPY] {entry['name']} -> {dest}")
        if apply:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)

    for entry in manifest.get("binScripts") or []:
        rel = bin_target_rel(entry["stem"], profile.platform)
        src = get_home_path(home_root, rel, "Bin script path")
        dest = repo_root / entry["repository"]
        if not src.is_file():
            raise FileNotFoundError(f"Missing local bin script for {entry['name']}: {src}")
        print(f"[COPY] {entry['name']} -> {dest}")
        if apply:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)

    for entry in manifest.get("directories") or []:
        src = get_home_path(home_root, entry["home"], "Managed directory path")
        dest = repo_root / entry["repository"]
        if not src.is_dir():
            raise FileNotFoundError(f"Missing local directory for {entry['name']}: {src}")
        files = sorted(p for p in src.rglob("*") if p.is_file())
        print(f"[COPY] {entry['name']} ({len(files)} file(s)) -> {dest}")
        if apply:
            if dest.exists():
                shutil.rmtree(dest)
            dest.mkdir(parents=True, exist_ok=True)
            for f in files:
                out = dest / f.relative_to(src)
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, out)

    skill_source_root = str(manifest.get("skillSourceRoot", ".agents/skills"))
    for skill in skills:
        src = get_home_path(home_root, f"{skill_source_root}/{skill}", "Skill path")
        dest = repo_root / "skills" / skill
        if not src.is_dir():
            raise FileNotFoundError(f"Missing local skill for {skill}: {src}")
        files = sorted(p for p in src.rglob("*") if p.is_file())
        print(f"[COPY] Skill: {skill} ({len(files)} file(s)) -> {dest}")
        if apply:
            if dest.exists():
                shutil.rmtree(dest)
            dest.mkdir(parents=True, exist_ok=True)
            for f in files:
                out = dest / f.relative_to(src)
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, out)

    if not apply:
        print("Dry run only. Re-run with --apply to export files into the repository.")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="sync.py",
        description="Check, install, or export agents-dotfiles across Windows, Linux, and Oracle ARM64 profiles.",
    )
    parser.add_argument(
        "mode",
        nargs="?",
        default="check",
        type=str.lower,
        choices=["check", "install", "export"],
        help="Sync operation (default: check).",
    )
    parser.add_argument(
        "--profile",
        default="",
        help="Runtime profile to apply (e.g. windows, linux, oracle). Defaults to saved profile or host OS.",
    )
    parser.add_argument(
        "--home",
        default=str(Path.home()),
        help="Target home directory (default: current user's home).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply changes for install/export (without this flag, only preview changes).",
    )
    parser.add_argument(
        "--no-save-profile",
        action="store_true",
        help="Do not persist --profile into ~/.config/agents-dotfiles/profile during install --apply.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    args = parse_args(argv)
    repo_root = lexical_abspath(Path(__file__).resolve().parent.parent)
    home_root = lexical_abspath(args.home)
    manifest_path = repo_root / "manifest.json"
    if not manifest_path.is_file():
        print(f"[FAIL] Missing manifest.json at {manifest_path}", file=sys.stderr)
        return 1

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        profile = resolve_profile(manifest, home_root, args.profile)
        skills, removed_skills, removed_paths = validate_manifest(manifest, home_root, profile)
        print(f"[PROFILE] {profile.name} (platform: {profile.platform}, source: {profile.source})")
        if args.mode == "check":
            return run_check(manifest, repo_root, home_root, profile, skills, removed_skills, removed_paths)
        if args.mode == "install":
            return run_install(
                manifest,
                repo_root,
                home_root,
                profile,
                skills,
                removed_skills,
                removed_paths,
                apply=args.apply,
                save_profile=not args.no_save_profile,
            )
        return run_export(manifest, repo_root, home_root, profile, skills, apply=args.apply)
    except Exception as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
