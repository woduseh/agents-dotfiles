---
name: release-suite
description: "Unified versioned release, GitHub Release tagging, Oracle production deploy, and local MCP binary refresh workflow for Uifumi, Uibeni, and Uimori. Use when cutting a release, deploying Uimori to Oracle, refreshing installed local MCP/Studio binaries, or shipping coordinated releases across uifumi, uibeni, and/or uimori. Not for an ordinary single-repo git commit or push on its own."
---

# Release Suite (Uifumi · Uibeni · Uimori)

Unified release, Oracle deployment, and local MCP update procedure for 재연님's three sibling repositories. Follow the explicit user approval boundary: run commit/push/release/deploy only when explicitly requested.

## Repository Map & Installed Paths

- **Uifumi**: `$HOME/ai-workspace/uifumi` (`woduseh/Uifumi`)
- **Uibeni**: `$HOME/ai-workspace/uibeni` (`woduseh/Uibeni`)
- **Uimori**: `$HOME/ai-workspace/uimori` (`woduseh/Uimori`)
- **Local installed binaries & MCP path**: `%LOCALAPPDATA%\Uisuite\bin\`
  - `uifumi.exe`, `uifumi-studio.exe`, `uibeni.exe`, `uibeni-studio.exe`
  - Configured in Antigravity (`~/.gemini/config/mcp_config.json`), Claude Code (`~/.claude.json`), Codex (`~/.codex/config.toml`), User `PATH`, and `HKCU\Software\Classes\uifumi`.
  - Because `target\release\` is decoupled from `%LOCALAPPDATA%\Uisuite\bin\`, Cargo release builds are incremental and never locked by running MCP servers.
- **Uimori MCP**: remote HTTPS endpoint configured in local MCP settings (`/api/mcp` on the Oracle/Tailscale host) — updates automatically when Oracle deployment completes.

## Fast Parallel Workflow

Run `uifumi`, `uibeni`, and `uimori` in parallel whenever multiple repos are requested.

### 1. Uifumi & Uibeni (Rust + Tauri v2 + MCP)

1. Inspect `git status -sb`, `git log -n 5 --oneline`, and latest `gh release list -L 3`.
2. Commit pending work cleanly on `main` (if requested).
3. Draft concise Korean two-layer release notes (with `{{SHA256_TABLE}}` placeholder inside `<details>`) to a temp file.
4. Run the single atomic release script (checks → version bump → clippy/test → incremental `cargo build --workspace --release` → commit/tag/push → zip + `SHA256SUMS.txt` → `gh release create` → atomic `.old` rename-swap install into `%LOCALAPPDATA%\Uisuite\bin\` → `--version` & MCP `initialize` smoke test):

```powershell
# Full release + GitHub Release + local MCP/Studio install
.\scripts\release.ps1 -Version X.Y.Z -NotesFile <temp-notes.md>

# Local MCP/Studio refresh only (no git tag or GitHub Release)
npm.cmd run install:local
```

- Version SSOT: `Cargo.toml` (`[workspace.package] version`) + `package.json`/`package-lock.json` (`tauri.conf.json` inherits from `Cargo.toml` automatically).
- Never kill Antigravity's `language_server.exe` child MCP processes; `release.ps1` uses NTFS rename-swap (`*.exe` → `*.exe.old`) and cleans unlocked `.old` leftovers on the next run. Remind 재연님 to click MCP Refresh (or restart Antigravity) if Antigravity needs to pick up new schemas in an already-open session.

### 2. Uimori (Node 26 + Oracle Production)

1. Inspect `git status -sb`, `git log <last-tag>..HEAD --oneline`, and verify `main` matches `origin/main`.
2. Announce target version (`vX.Y.Z`) and commit scope before pushing.
3. Update README summary banners (`README.ko.md`, `README.md`) and write release notes to a temp file (or `docs/releases/vX.Y.Z.md`).
4. Run the one-command release cut (updates `package.json`, `package-lock.json`, `README*.md`, `docs/releases/vX.Y.Z.md` → runs `npm run quality` → commits & pushes directly to `main` with `UIMORI_ALLOW_RELEASE=1` → waits for single `main` `Quality` CI run → pushes annotated tag `vX.Y.Z` → creates GitHub Release → runs `release:oracle`):

```powershell
npm.cmd run release:cut -- --version X.Y.Z --notes-file <temp-notes.md> --push --deploy
```

- Oracle's `oracle-update.py` caches `node_modules` by dependency-only hash (`uimori:deps-<hash>`, ignoring root `"version"`), so version-bump deployments skip `npm ci`.
- Always check the resulting `output/release/oracle/<run>/summary.json` (`status: PASS`, `writes: OPEN`, `rollback: NOT_NEEDED`, `smoke.status: PASS`, `retention.status: PASS`).
- `release:cut` accepts pre-edited `README.ko.md` and `README.md` summary banners (alongside `docs/DATA-MIGRATIONS.md` and `docs/UPDATES.md`), so banner updates + `npm.cmd run release:cut -- --version X.Y.Z --notes-file <temp-notes.md> --push --deploy` run in a single command.
- Companion `~/bin/` helpers: `wt-init <worktree> <branch>` (isolated worktree + offline `npm ci`), `gh-ship --worktree <wt> --title ... --body-file ... --merge` (rebase + auto-reverify + race-free CI watch + safe worktree removal + squash-merge + `main` fast-forward), and `uimori-oracle-sql --overview|<sql>` (strictly read-only Oracle SQLite inspection).
