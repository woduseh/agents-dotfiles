# agents-dotfiles

**English** · [한국어](README.ko.md)

Single source of truth for personal AI coding-agent instructions, runtime profiles (`windows`, `linux`, `oracle`), shared skills, portable `~/bin` CLI helpers, and Windows native Rust shims/hooks across Antigravity (Gemini 4 Neon/Carbon), Claude Code, and Codex.

- **Multi-agent instructions + runtime overlays**: Shared OS-independent defaults for Antigravity ([GEMINI.md](config/antigravity/GEMINI.md)), Claude Code ([CLAUDE.md](config/claude/CLAUDE.md) + [advisor.md](config/claude/agents/advisor.md)), and Codex ([AGENTS.md](config/codex/AGENTS.md)), assembled at install time with clean runtime profile fragments ([config/runtime/](config/runtime/)) and an optional machine-local overlay (`~/.config/agents-dotfiles/local.md`).
- **High-signal shared skills**: Focused operational and authoring skills (`release-suite`, `writing-arca-html`) installed once and synced to `.agents/skills`, `.claude/skills`, and `.gemini/config/skills`.
- **Portable `~/bin` toolkit & Windows native shims**: Worktree bootstrap (`wt-init`), race-free PR shipping (`gh-ship`), read-only Uimori Oracle DB inspection (`uimori-oracle-sql`, auto-local on the Oracle host and SSH from remote hosts), and zero-dependency Windows Rust `.exe` shims (`ps-run`, `python3`, `agy-hook`).
- **Unified cross-platform sync & CI gate**: Preview-by-default Python sync engine ([sync.py](scripts/sync.py)) with automatic backups, symlink/junction-safe cleanup, saved host profile (`~/.config/agents-dotfiles/profile`), and dual-OS GitHub Actions verification ([quality.yml](.github/workflows/quality.yml)).

## Quick Start

### Windows (`windows` profile — default on Windows)

**Requirements**: Python 3.10+, PowerShell 7 (`pwsh`), Git, and `rustc` (for native `.exe` shims and the Antigravity hook).

```powershell
# 1. Connect the pre-commit skill lint hook (once per clone)
git config core.hooksPath hooks

# 2. Preview drift and apply instructions, skills, and ~/bin scripts
python ./scripts/sync.py check
python ./scripts/sync.py install --apply

# 3. Compile 6 native .exe shims (including agy-hook.exe) and wire ~/.gemini/config/hooks.json
pwsh -NoProfile -File ./scripts/build-shims.ps1 -InstallHooks
```

### Oracle ARM64 Ubuntu Host (`oracle` profile)

```bash
# 1. Connect the pre-commit skill lint hook (once per clone)
git config core.hooksPath hooks

# 2. Install once with --profile oracle (saved to ~/.config/agents-dotfiles/profile)
python3 ./scripts/sync.py install --profile oracle --apply

# 3. Future checks and updates automatically reuse the saved oracle profile
python3 ./scripts/sync.py check
```

### Antigravity Remote Agents / Generic Linux (`linux` profile)

Attaching this repository to an Antigravity Remote Agents project automatically runs [`scripts/install-remote.sh`](scripts/install-remote.sh) via [`.agents/environment.json`](.agents/environment.json), which delegates to `scripts/sync.py install --profile linux --apply` and configures `$HOME/bin` in `~/.bashrc`. In remote projects that do not attach this repository, add this one-liner to the setup script:

```bash
curl -fsSL https://raw.githubusercontent.com/woduseh/agents-dotfiles/main/scripts/install-remote.sh | bash
```

Pass `AGENTS_DOTFILES_PROFILE=oracle` to bootstrap an Oracle host directly via the one-liner.

## Runtime Profiles

| Profile | Platform | Inherits | What it adds |
| --- | --- | --- | --- |
| `windows` | `windows` | — | [config/runtime/windows.md](config/runtime/windows.md) + agent-specific Windows addenda (`GEMINI.windows.md`, `CLAUDE.windows.md`, `AGENTS.windows.md`), `bin/<tool>.py`, Windows `PowerShell(...)` ask rules, native `.exe` shim & hook checks |
| `linux` | `linux` | — | [config/runtime/linux.md](config/runtime/linux.md), executable `bin/<tool>` (`0755`), Linux-only `Bash(...)` ask rules |
| `oracle` | `linux` | `linux` | [config/runtime/oracle.md](config/runtime/oracle.md) (`~/workspace/` layout, local container `uimori-oracle-sql`, live production container isolation) |

If `~/.config/agents-dotfiles/local.md` exists on any machine, `sync.py` appends it after the profile runtime block during both `install` and `check` without tracking machine-private notes in Git.

## What Lives Here

| Path | Role |
| --- | --- |
| [config/antigravity/GEMINI.md](config/antigravity/GEMINI.md) · [GEMINI.windows.md](config/antigravity/GEMINI.windows.md) · [hooks.json](config/antigravity/hooks.json) | Antigravity OS-independent defaults, Windows hook addendum, and `antigravity-speedup` hook template (`{{AGY_HOOK_EXE}}`) |
| [config/claude/CLAUDE.md](config/claude/CLAUDE.md) · [CLAUDE.windows.md](config/claude/CLAUDE.windows.md) · [advisor.md](config/claude/agents/advisor.md) | Claude Code OS-independent defaults, Windows Bash addendum, and read-only high-stakes second-opinion subagent |
| [config/codex/AGENTS.md](config/codex/AGENTS.md) · [AGENTS.windows.md](config/codex/AGENTS.windows.md) | Codex (GPT-6.3 Astra) OS-independent defaults and desktop focus addendum |
| [config/runtime/](config/runtime/) | Shared runtime overlays assembled per profile: [windows.md](config/runtime/windows.md), [linux.md](config/runtime/linux.md), [oracle.md](config/runtime/oracle.md) |
| [skills/](skills/) | Shared skills: [`release-suite`](skills/release-suite/SKILL.md) (multi-repo release, local MCP refresh, and Oracle deploy for Uifumi, Uibeni, and Uimori) and [`writing-arca-html`](skills/writing-arca-html/SKILL.md) (inline HTML showcase and release posts for Arca.live and restricted WYSIWYG editors) |
| [scripts/bin/](scripts/bin/) | Synced `~/bin` Python CLI helpers (`wt-init`, `gh-ship`, `uimori-oracle-sql`) |
| [scripts/shims/](scripts/shims/) · [build-shims.ps1](scripts/build-shims.ps1) | Windows-only pure Rust stdlib `.exe` sources (`agy-hook.rs`, `ps-run.rs`, `py-shim.rs`, `python3-shim.rs`) |
| [scripts/sync.py](scripts/sync.py) · [manifest.json](manifest.json) | Cross-platform sync engine (`check` / `install` / `export`), profile definitions, managed maps, retired skill/path cleanup lists, and rule checks |
| [.agents/environment.json](.agents/environment.json) · [scripts/install-remote.sh](scripts/install-remote.sh) | Idempotent Linux/Remote Agents bootstrap delegating to `sync.py` and wiring `PATH` |
| [evals/](evals/) | Manual routing and instruction regression seeds |

## Design Principles

- **Hard boundaries vs. engineering defaults**: Approval gates, scope limits, and verification honesty are non-negotiable. Engineering defaults yield when a clearly better path exists and the departure is stated in the report.
- **Mechanical checks before prose**: Recurring mistakes move into types, APIs, lints, tests, or hooks (`agy-hook`, `lint-skills`, `test-repo-invariants.py`, `sync.py check`) rather than growing prose rules.
- **Single core + thin runtime overlays**: Agent persona, reporting, autonomy, and engineering defaults stay single-source; only true OS/host differences live in `config/runtime/` and are verified against cross-OS leakage in CI.
- **High-signal skills and docs**: Skills store only personal formats and workflows a model cannot infer; retired skills stay in `removedSkills` ([manifest.json](manifest.json)) so older machines clean them up safely.

## Deliberate Exclusions & Local Permissions

Secrets, auth/OAuth credentials, session logs, SQLite databases, memories, plugin caches, `.codex/config.toml`, `.claude/settings.json` plugin state, and `~/.config/agents-dotfiles/local.md` are excluded from this repository.

Claude Code's `permissions.deny` and `permissions.ask` rules live locally in `~/.claude/settings.json` and are checked against `claudePermissionRules` in [manifest.json](manifest.json) by `sync.py check` (`[PERMISSION-MISSING]`):

- **`deny`**: Blocks reading SSH keys and CLI credential files so secrets never enter transcripts.
- **`ask`**: Gates force-push, admin merge, and package publishing (including `PowerShell(...)` rules on `windows` profiles only) while leaving plain `git push` and personal `gh release create` unblocked for autonomous shipping.

## Day-to-Day Commands

`install` and `export` preview changes by default; pass `--apply` to copy or remove files. `install --apply` backs up overwritten files and removed skills/paths under `~/.agents-dotfiles-backups/<run-id>/` without traversing symlinks or NTFS junctions. Because instruction files are assembled from base + runtime fragments, `export` skips them and exports only static files, `~/bin` scripts, and active skills.

```bash
python3 ./scripts/sync.py check
python3 ./scripts/sync.py install --apply
python3 ./scripts/sync.py export --apply
```

## Verification

All test scripts clean up temporary `work/` fixtures automatically on pass (pass `--keep-fixtures` / `-KeepFixtures` to retain them).

```bash
# Skill static lint (Bash on Linux/macOS, PowerShell on Windows)
bash ./scripts/lint-skills.sh
pwsh -NoProfile -File ./scripts/lint-skills.ps1

# Cross-platform invariants, sync/backup/link safety, and PowerShell/Bash lint parity
python3 ./scripts/test-repo-invariants.py
python3 ./scripts/test-sync.py
pwsh -NoProfile -File ./scripts/test-lint-skills.ps1

# Windows native Rust shim build and Antigravity hook unit suite
pwsh -NoProfile -File ./scripts/build-shims.ps1 -OutDir ./work/ci-shims
$env:AGY_HOOK_EXE = './work/ci-shims/agy-hook.exe'; python ./scripts/test-agy-hook.py
```

Manual model-behavior regression seeds live in [evals/routing-cases.json](evals/routing-cases.json) and [evals/instruction-cases.json](evals/instruction-cases.json) for comparing instruction edits across fresh sessions.
