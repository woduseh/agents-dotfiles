# Uimori loop — current state

Updated 2026-11-29 ~00:40 KST by the tenth coordinator (리아, Fable 5.2 high), thread `mcp:f7524f51-4775-49d9-a7f7-764940997b81`. Standing rules: `uimori-loop-playbook.md`. History (every earlier handoff block and running note, verbatim): `uimori-loop-journal.md`. Plan review and decisions: `uimori-fable-plan-review-2026-11-28.md`. Backlog: `uimori-oververification-backlog.md`.

**Keep this file short.** It holds the current state, the roadmap position, standing decisions and the next units. Running notes go to the journal at each handoff, not here.

## State

- `origin/main` = `4af32492`, CI green. No lane is running, no PR is open, no worktree besides the main checkout. Remote branches: `main` and `t3/preserve-native-start-titles` (kept). Production runs v0.19.1.
- **Release candidate #4 for 재연님: `4af32492`.** Snapshot replay on that commit: `PASS … comparisons=2387 chats=3 unexpected=0 blocked=0 errors=0 retries=0`, old `v0.18.1`; report in `uimori-private\snapshot-2026-11-28\reports-2026-11-29-rc4`. It carries a data move (two permission fields leave the prompt workspace for `app_metadata` rows `agent-permission:<name>`). Screens for 재연님: 설정 → 도우미와 MCP at desktop and phone width; 역할별 모델 without the two switches. The release is 재연님's alone.
- Leftovers not looked at: about seventeen old local `t3/*` branches in the main checkout (check each against `main` before deleting) and three report files from 11-28 in the main checkout's `output\snapshot-compat` (check they are copies first).
- No eleventh coordinator thread was opened: 재연님 opens it themself.

## Where the loop stands against the two original plans

The loop's goal is 니아's two Antigravity sessions: the test and CI rework (`b23a44a5-acb3-49c9-aa54-9b1c67253816`, Waves 0–3) and the structure redesign (`ffdf2de9-39ea-475c-beaa-ce415099fd9e`, seven proposals as Phases 1–4; transcripts per memory `nia-original-plans`). On 11-29 재연님 asked both sessions for a progress and pace review. The figures below are their estimates, not measured by a coordinator.

| Track | Status | Left |
| --- | --- | --- |
| Test and CI rework (Waves 0–3) | ~85–95% | SQLite template clone for Vitest, a few flakes, clearing old tests inside each Phase |
| Phase 1: contracts, errors, ratchets (U1, U2) | closed by ratchet | raw-route debt (115) moved to Phase 3 |
| Real-data check and release (U3) | done | — |
| MCP and helper clean-up (U4, MCP 1a/1b) | **on hold** (see decisions) | paid-confirmation keystone, 1A/1B/1C |
| Over-defense deletions (U5) | ~40% | backlog items |
| Phase 3a: domain commands (U6) | ~25% (core frozen, probes, pilots) | HTTP-only CRUD bundles |
| Phase 3b: `TaskRuntime`, `app.ts` split, state-machine model (U7) | not started | **next main-line unit** |
| Phase 3c: helper final diet (U8) | change cards and rollback gone | waits for 재연님's A/B/C choice |
| Phase 2 reduced: schema v16, `Store` split (U9) | ~5% | not started |
| Phase 4: frontend (U10+) | not started | `App()`, `useStory`, `HelperPanel`, `SourceReader`, TanStack Query + SSE bridge, one outbox, `story-ui.css` tokens |

Overall, by their estimate: structure work ~25–30% of the original plan, ~40–45% of the scope slimmed on 11-28. The large files have barely moved since 11-26 (`helper-runtime.ts` 3,616 lines, `app.ts` 1,668, `store.ts` 1,334, `main.tsx` 3,693, `useStory.ts` 2,113, `SourceReader.tsx` 2,356, `story-ui.css` 6,932): the foundations are in, the big pieces are not yet taken apart.

**Their diagnosis of the pace, accepted:** throughput is high (about 300 commits and 58 merged PRs in two days) but the last six hours of 11-28 went to MCP breadth and review rounds instead of the main line; #74 came out of a review, already existed on `main`, and cost five rounds; four PRs sharing two files landed in series; this file had grown to 101 KB.

## 재연님's decisions (do not ask again)

- **MCP is on hold (11-29).** The tenth coordinator reads this as all MCP work, the paid-confirmation keystone included; 재연님 was told this reading and can narrow it. Kept for when it resumes: `mcpConfirmPaidGeneration` as its own switch, on by default; approve-executes (the MCP call returns "pending", the app's approve click runs the work in one transaction); 니아's trap memo in the T3 thread "니아 메모: MCP 1b 함정과 단위 나누기"; never list `chat.create`, `vertex.location.compare` or `font.register` as free writes; with a third switch, split the 도우미와 MCP group into "도우미" and "MCP".
- This is a self-hosted personal creative-writing app: no excessive verification or constraints. A narrow race costing one cheap call may stay; exact call-count parity with `main` in contrived sequences is not a goal.
- 시아 over-tests and over-verifies: filter her findings. One full review, then a narrow confirmation, no third round (memory `codex-sia-reviewer`).
- For a very hard task try `gemini-4-carbon` (Antigravity, `thought_level` high) instead of Fable (memory `gemini-carbon-for-hard-tasks`); no trial yet. Otherwise work mainly with 리아 (Claude) while quota lasts; 재연님 spends the Claude reset ticket when Claude runs out, without being asked.
- Coordinator sessions stay on Claude Fable 5.2 at `high`.
- Earlier decisions that still hold are in the journal (edits over MCP are plain edits; deletes behind `mcpAllowDelete`; `context.compact` out of MCP; hints under a switch one short line; agent-made leftovers cleaned up without asking; loop files may be public after a scan).

## Next (your call, main line first)

1. **U7 `TaskRuntime`** — the first main-line keystone. (a) 니아 (`gemini-4-neon` xhigh) writes the design and trap memo first; her four counter-examples for the command core belong in it (a guard before `prepare`, an optional receipt key, `Prefer: return=minimal` in `registerCommand`, required ports composed at registration). (b) Build on **`gemini-4-carbon`** in a worktree: a `TaskQueuePort` over the existing tables, every paid admission a command (`receipt → guard → admit(tx) → afterCommit: wake`), the six runners in `app.ts`. Its oracle is a state-machine model (`fast-check`, not installed yet): paid calls ≤ 1 per request. (c) 시아 once, a narrow confirmation, and a Claude read. Record how Carbon's first review went.
2. **U6 command bundles**, in parallel only if they share no file with U7: Bundle 2 (chat destructive writes: `reader.deleteScenes`, `chat-settings.applyOrphanMemory`, `chat.updateAsset`, `chat.deleteAsset`), then Bundle 1 (transfer imports; touches backup restore, protected). 니아's memo is the last message of the thread "니아 메모: HTTP 전용 CRUD 커맨드 전환 묶음 나누기". No helper-coupled conversions before the helper A/B/C choice.
3. **U9 reduced Phase 2, then U10 Phase 4.** Ask 니아 for the Phase 4 hub design memo early; it is the largest visible change and nothing of it exists yet.
4. Whatever 재연님 reports from real use comes first. Open for them, not blocking: the helper A/B/C choice (U8), release timing.

## Loop rules

- **Main line first (11-29).** Each coordinator session carries at least one unit from the roadmap table's unfinished main-line rows. Something a review turns up that `main` already has — waste, an edge, a display quirk — goes to the backlog, also in protected areas; only a regression, or paid generation that runs or repeats without a request, is fixed in the loop.
- **Hand off early (11-29).** One merged unit, or about ninety minutes, then a fresh coordinator. Running notes go to the journal.
- **No parallel lanes on shared files (11-29).** Lanes that touch the same file run in series or land as one PR.
- **A unit that adds a state to a paid or lifecycle state machine is a keystone**, however small it looks: design first, the thinnest shape, a model as its oracle. When two review rounds find the same class of defect, restate the yardstick instead of patching findings.
- Review by risk: protected data (saved text, authoring drafts, paid generation, backup restore, auth) → 시아 + 니아 xhigh + a trap memo first; a new shared boundary → 니아 xhigh + a trap memo; mechanical or single-domain → one reviewer, no memo.
- Fail-first tests only under CHECKS' keep criteria; no wording, fallback-mapping, mocked-boundary or mutation-hardening tests. Watch the `tests/` line delta that CI prints.
- Paid generation: admission, receipts and retry may be redesigned boldly; only "never runs or repeats without the user's request" is fixed.
- Gate, CI-selection and new-check PRs auto-merge after lane review. Never weaken a check; never merge past a red required check.
- Delete a lane's worktree and branch right after its PR merges.
- Every brief: bold, out-of-scope and root-cause ideas welcome; relaxed tone; outcome and invariants with premises tagged, no internal mechanisms.
- Before launching lanes check Claude usage (`claude -p "/usage"` prints no percentages lately: ask 재연님) and `agy -p "/usage" --output-format text`.

## Quota at handoff

Claude (from 재연님, 11-28 ~23:35): week 7% left, 5-hour 27% left, and the session kept spending after that. 시아: week 77% left. 니아 (~23:25): week 58%, 5-hour 97% left.

## Known flakes

`LIBUI08` folder drag; `helper-data-runtime` `TRANSPORT_ERROR`, `server.test.ts` "Batch HTTP resume", `helper-scene-tools`, `PREVIEW01`, `codex-writing`, `risu-native-runtime` timeouts under full parallel load (pass alone); `editor-leave-browser.spec.ts:224` once; CI `browser-full` can fail on the runner's `apt` step before any test (rerun once).
