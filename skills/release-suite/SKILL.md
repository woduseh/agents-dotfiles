---
name: release-suite
description: "Unified versioned release, GitHub Release tagging, Oracle production deploy, and local MCP binary refresh workflow for Uifumi, Uibeni, and Uimori. Use when cutting a release, deploying Uimori to Oracle, refreshing installed local MCP/Studio binaries, or shipping coordinated releases across uifumi, uibeni, and/or uimori. Not for an ordinary single-repo git commit or push on its own."
---

# Release Suite (Uifumi · Uibeni · Uimori)

Unified release, Oracle deployment, and local MCP update procedure for 재연님's three sibling repositories. Proceed autonomously once build, tests, and release checks pass.

## Repository Map & Installed Paths

- **Uifumi**: `$HOME/ai-workspace/uifumi` (Windows) / `$HOME/workspace/uifumi` (Oracle Linux) (`woduseh/Uifumi`)
- **Uibeni**: `$HOME/ai-workspace/uibeni` (Windows) / `$HOME/workspace/uibeni` (Oracle Linux) (`woduseh/Uibeni`)
- **Uimori**: `$HOME/ai-workspace/uimori` (Windows) / `$HOME/workspace/uimori` (Oracle Linux) (`woduseh/Uimori`)
- **Local MCP & Studio binaries**:
  - **Windows**: `%LOCALAPPDATA%\Uisuite\bin\` (`uifumi.exe`, `uifumi-studio.exe`, `uibeni.exe`, `uibeni-studio.exe`), decoupled from `target\release\` so running MCP servers do not lock builds.
  - **Linux (Oracle host)**: `$HOME/.local/bin/` (`uifumi`, `uibeni`).
- **Uimori MCP**: remote HTTPS `/api/mcp` on the Oracle/Tailscale host; updates automatically when Oracle deployment finishes.

## Parallel Workflow

Run `uifumi`, `uibeni`, and `uimori` in parallel whenever multiple repositories are part of the release. Script internals live in each repository's release script; only the invocation contract and non-scripted operational guards are kept here.

### 1. Uifumi & Uibeni (`scripts/release.ps1`)

1. Inspect `git status -sb`, `git log -n 5 --oneline`, and `gh release list -L 3`; commit verified pending work on `main` if it belongs in the release.
2. Draft concise Korean two-layer release notes (brief impact/risks on top, `{{SHA256_TABLE}}` and detailed changes inside `<details>`) to a temp file.
3. Run:

```powershell
# Full release + GitHub Release + local MCP/Studio install
.\scripts\release.ps1 -Version X.Y.Z -NotesFile <temp-notes.md>

# Local MCP/Studio refresh only (no git tag or GitHub Release)
npm.cmd run install:local
```

- On **Windows**, never kill Antigravity's `language_server.exe` child MCP processes; `release.ps1` handles NTFS `.old` rename-swap automatically. Publishing the GitHub Release also triggers `.github/workflows/release-linux-arm64.yml` to build, test, MCP smoke-check, and attach `<tool>-vX.Y.Z-linux-arm64.tar.gz` + `.sha256`.
- On **Linux (Oracle ARM64)**, prefer `sync-repos` (downloads the prebuilt `linux-arm64` archive from GitHub Releases, verifies SHA-256 + MCP `initialize` smoke checks, and replaces `$HOME/.local/bin/<tool>` atomically with zero local `target/` growth). When falling back to a source build for unreleased Rust changes, build CLI-only (`cargo build --release -p <tool>-cli`) instead of `--workspace`, and if you run `cargo test`, prune `target/debug` afterward (`cargo clean --profile dev` or `sync-repos --prune-debug`). Remind 재연님 to click MCP Refresh (or restart Antigravity) if an already-open session needs updated schemas.

### 2. Uimori (`scripts/release-cut.mjs` & `scripts/release-oracle.mjs`)

1. Inspect `git status -sb`, `git log <last-tag>..HEAD --oneline`, and verify `main` matches `origin/main`.
2. Update `README.ko.md` / `README.md` summary banners if needed, write concise two-layer release notes to a temp file (or `docs/releases/vX.Y.Z.md`), and run:

```bash
# Windows PowerShell 5.1: use npm.cmd instead of npm
npm run release:cut -- --version X.Y.Z --notes-file <temp-notes.md> --push --deploy
```

- Verify `output/release/oracle/<run>/summary.json` reports `status: PASS`, `writes: OPEN`, `rollback: NOT_NEEDED`, `smoke.status: PASS`, and `retention.status: PASS`.
- For SSH disconnects, `REOPENING` rollback bans, and cleanup exclusions, follow `docs/dev/ORACLE-RELEASE.md` inside the `uimori` repository.
