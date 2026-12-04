---
name: release-suite
description: "Unified versioned release, GitHub Release tagging, Oracle production deploy, and local MCP binary refresh workflow for Uifumi, Uibeni, and Uimori. Use when cutting a release, deploying Uimori to Oracle, refreshing installed local MCP/Studio binaries, or shipping coordinated releases across uifumi, uibeni, and/or uimori. Not for an ordinary single-repo git commit or push on its own."
---

# Release Suite (Uifumi · Uibeni · Uimori)

Unified release, Oracle deployment, and local MCP update procedure for 재연님's three sibling repositories. Run commit, push, release, or deploy only when explicitly requested.

## Repository Map & Installed Paths

- **Uifumi**: `$HOME/ai-workspace/uifumi` (`woduseh/Uifumi`)
- **Uibeni**: `$HOME/ai-workspace/uibeni` (`woduseh/Uibeni`)
- **Uimori**: `$HOME/ai-workspace/uimori` (`woduseh/Uimori`)
- **Local MCP & Studio binaries**: `%LOCALAPPDATA%\Uisuite\bin\` (`uifumi.exe`, `uifumi-studio.exe`, `uibeni.exe`, `uibeni-studio.exe`), decoupled from `target\release\` so running MCP servers do not lock builds.
- **Uimori MCP**: remote HTTPS `/api/mcp` on the Oracle/Tailscale host; updates automatically when Oracle deployment finishes.

## Parallel Workflow

Run `uifumi`, `uibeni`, and `uimori` in parallel whenever multiple repositories are requested. Script internals live in each repository's release script; only the invocation contract and non-scripted operational guards are kept here.

### 1. Uifumi & Uibeni (`scripts/release.ps1`)

1. Inspect `git status -sb`, `git log -n 5 --oneline`, and `gh release list -L 3`; commit pending work on `main` only if requested.
2. Draft concise Korean two-layer release notes to a temp file, placing the `{{SHA256_TABLE}}` placeholder inside `<details>`.
3. Run:

```powershell
# Full release + GitHub Release + local MCP/Studio install
.\scripts\release.ps1 -Version X.Y.Z -NotesFile <temp-notes.md>

# Local MCP/Studio refresh only (no git tag or GitHub Release)
npm.cmd run install:local
```

- Never kill Antigravity's `language_server.exe` child MCP processes; `release.ps1` handles NTFS `.old` rename-swap automatically. Remind 재연님 to click MCP Refresh (or restart Antigravity) if an already-open session needs updated schemas.

### 2. Uimori (`scripts/release-cut.mjs` & `scripts/release-oracle.mjs`)

1. Inspect `git status -sb`, `git log <last-tag>..HEAD --oneline`, and verify `main` matches `origin/main`.
2. Announce the target version (`vX.Y.Z`) and commit scope before pushing.
3. Update `README.ko.md` / `README.md` summary banners if needed, write release notes to a temp file (or `docs/releases/vX.Y.Z.md`), and run:

```powershell
npm.cmd run release:cut -- --version X.Y.Z --notes-file <temp-notes.md> --push --deploy
```

- Verify `output/release/oracle/<run>/summary.json` reports `status: PASS`, `writes: OPEN`, `rollback: NOT_NEEDED`, `smoke.status: PASS`, and `retention.status: PASS`.
- For SSH disconnects, `REOPENING` rollback bans, and cleanup exclusions, follow `$HOME/ai-workspace/uimori/docs/dev/ORACLE-RELEASE.md`.
