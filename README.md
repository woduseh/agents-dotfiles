# agents-dotfiles

**English** · [한국어](README.ko.md)

Single source of truth for personal AI coding-agent instructions, shared skills, Windows CLI accelerators, and native Rust shims/hooks across Antigravity (Gemini 4 Neon/Carbon), Claude Code, and Codex.

- **Multi-agent instructions**: Tailored global defaults for Antigravity ([GEMINI.md](config/antigravity/GEMINI.md)), Claude Code ([CLAUDE.md](config/claude/CLAUDE.md) + [advisor.md](config/claude/agents/advisor.md)), and Codex ([AGENTS.md](config/codex/AGENTS.md)).
- **High-signal shared skills**: Three focused skills installed once and synced to `.agents/skills`, `.claude/skills`, and `.gemini/config/skills`.
- **Portable `~/bin` toolkit & native shims**: Worktree bootstrap (`wt-init`), race-free PR shipping (`gh-ship`), read-only Oracle DB inspection (`uimori-oracle-sql`), and zero-dependency Rust `.exe` shims (`ps-run`, `python3`, `agy-hook`).
- **Backup-first sync & CI gate**: Preview-by-default sync (`sync.ps1`) with automatic backups, link-safe cleanup, cross-OS lint parity, and automated GitHub Actions verification ([quality.yml](.github/workflows/quality.yml)).

## Quick Start (Windows)

**Requirements**: PowerShell 7 (`pwsh`), Git, Python 3.15+, and `rustc` (for native `.exe` shims and the Antigravity hook).

```powershell
# 1. Connect the pre-commit skill lint hook (once per clone)
git config core.hooksPath hooks

# 2. Preview drift and apply instructions, skills, and ~/bin scripts
pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Check
pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Install -Apply

# 3. Compile 6 native .exe shims (including agy-hook.exe) and wire ~/.gemini/config/hooks.json
pwsh -NoProfile -File ./scripts/build-shims.ps1 -InstallHooks
```

## What Lives Here

| Path | Role |
| --- | --- |
| [config/antigravity/GEMINI.md](config/antigravity/GEMINI.md) · [hooks.json](config/antigravity/hooks.json) | Antigravity global instructions and `antigravity-speedup` hook template (`{{AGY_HOOK_EXE}}`) |
| [config/claude/CLAUDE.md](config/claude/CLAUDE.md) · [advisor.md](config/claude/agents/advisor.md) | Claude Code global instructions and read-only high-stakes second-opinion subagent |
| [config/codex/AGENTS.md](config/codex/AGENTS.md) | Codex (GPT-6.2 Astra) global instructions |
| [skills/](skills/) | Shared skills: [`pre-compact`](skills/pre-compact/SKILL.md) (session continuity check), [`writing-for-readers`](skills/writing-for-readers/SKILL.md) (two-layer PR/release notes), [`release-suite`](skills/release-suite/SKILL.md) (multi-repo release/deploy for Uifumi, Uibeni, Uimori) |
| [scripts/bin/](scripts/bin/) | Synced `~/bin` Python CLI helpers launched via native `.exe` shims: `wt-init`, `gh-ship`, `uimori-oracle-sql` |
| [scripts/shims/](scripts/shims/) · [build-shims.ps1](scripts/build-shims.ps1) | Pure Rust stdlib `.exe` sources (`agy-hook.rs`, `ps-run.rs`, `py-shim.rs`, `python3-shim.rs`) built without `.pdb` files or `cmd.exe` quoting loss |
| [scripts/sync.ps1](scripts/sync.ps1) · [manifest.psd1](manifest.psd1) | Sync engine (`Check` / `Export` / `Install`), managed file map, retired skill/path cleanup lists, and rule checks |
| [evals/](evals/) | Manual routing and instruction regression seeds |

## Design Principles

- **Hard boundaries vs. engineering defaults**: Approval gates, scope limits, and verification honesty are non-negotiable. Engineering defaults yield when a clearly better path exists and the departure is stated in the report.
- **Mechanical checks before prose**: Recurring mistakes move into types, APIs, lints, tests, or hooks (`agy-hook`, `lint-skills`, `sync.ps1 -Mode Check`) rather than growing prose rules.
- **High-signal skills and docs**: Skills store only personal formats and workflows a model cannot infer; retired skills stay in `RemovedSkills` ([manifest.psd1](manifest.psd1)) so older machines clean them up safely. Docs record non-obvious reasons, boundaries, and defining files instead of duplicating schemas or code.
- **Autonomous completion**: In repositories whose instructions opt in, agents carry finished work all the way through—either via PR + required CI merge (`gh-ship --merge`) or via verified commit/push/sync on personal workspaces. Changes to CI gates, permission rules, releases, production deploys, or destructive actions still require explicit approval.

## Deliberate Exclusions & Local Permissions

Secrets, auth/OAuth credentials, session logs, SQLite databases, memories, plugin caches, `.codex/config.toml`, and `.claude/settings.json` plugin state are excluded from this repository.

Claude Code's `permissions.deny` and `permissions.ask` rules live locally in `~/.claude/settings.json` and are checked against `ClaudePermissionRules` in [manifest.psd1](manifest.psd1) by `sync.ps1 -Mode Check` (`[PERMISSION-MISSING]`):

- **`deny`**: Blocks reading SSH keys and CLI credential files so secrets never enter transcripts.
- **`ask`**: Gates force-push, admin merge, GitHub releases, and package publishing while leaving plain `git push` unblocked so merge-gated projects can ship autonomously.

## Day-to-Day Commands

### Sync and Backup

`Export` and `Install` preview changes by default; pass `-Apply` to copy or remove files. `Install -Apply` backs up overwritten files and removed skills/paths under `~/.agents-dotfiles-backups/<run-id>/` without traversing junctions.

```powershell
pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Check
pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Export -Apply
pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Install -Apply
```

## Verification

All test scripts clean up temporary `work/` fixtures automatically on pass (pass `-KeepFixtures` to retain them for inspection).

```powershell
# Skill static lint (PowerShell on Windows, Bash on macOS/Linux)
pwsh -NoProfile -File ./scripts/lint-skills.ps1
bash ./scripts/lint-skills.sh

# PowerShell/Bash lint parity, repository invariants, and sync/backup/junction safety
pwsh -NoProfile -File ./scripts/test-lint-skills.ps1
pwsh -NoProfile -File ./scripts/test-repo-invariants.ps1
pwsh -NoProfile -File ./scripts/test-sync.ps1

# Native Rust shim build and Antigravity hook unit suite
pwsh -NoProfile -File ./scripts/build-shims.ps1 -OutDir ./work/ci-shims
$env:AGY_HOOK_EXE = './work/ci-shims/agy-hook.exe'; python ./scripts/test-agy-hook.py
```

Manual model-behavior regression seeds live in [evals/routing-cases.json](evals/routing-cases.json) and [evals/instruction-cases.json](evals/instruction-cases.json) for comparing instruction edits across fresh sessions.
