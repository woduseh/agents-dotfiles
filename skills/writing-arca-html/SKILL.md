---
name: writing-arca-html
description: "Design and write paste-ready inline HTML showcase and release posts for restricted WYSIWYG editors such as Arca.live (아카라이브), with Steam-store-level copywriting punch, dual-theme readability, and full creative freedom. Do not use for RisuAI in-bot CSS/backgroundHTML, Uimori Story UI, or normal web apps."
---

# Writing HTML for Restricted WYSIWYG Editors (Arca.live)

Create magnetic, paste-ready inline HTML posts for restricted WYSIWYG editors such as **Arca.live (아카라이브)**.

Load [references/ARCA_LIVE.md](references/ARCA_LIVE.md) for the non-negotiable platform sanitizer, dual-theme contrast, and image-staging rules. Everything outside those hard technical limits is open creative territory.

## Creative & Copywriting Compass

- **Frame It Like a Great Steam Store Page**:
  - For a character card, world, or preset, ask: *"If this work launched on Steam today—whether as a bishōjo visual novel (미연시), hardboiled action noir, chaotic club rom-com, survival mystery, or xianxia romance—how would its store page hook a player in 30 seconds?"*
  - Hook the reader in the first screenful—whether through an in-world artifact (a voided contract, love letter, wanted notice, receipt, or dossier) or a sharp Steam-capsule pitch—planting the premise, tension, and core choice immediately without defaulting to a fixed `[masthead + left-border quote + summary + tag pills]` opening formula.
  - Pitch **what the player lives and feels inside the world**, not UI widget coordinates or internal prompt/Lua plumbing (for software or app release posts such as Uimori, keep the same concise reader-benefit clarity in a natural release-note voice rather than forcing game roleplay narration).
- **Short, Punchy, Zero Minutiae**:
  - Aim for a tight, atmospheric read (~30–45 seconds) where every line earns its space. Cut exhaustive mechanic tutorials and repetitive feature bullets so the reader finishes wanting to play right away.
- **No Collapsible Lore or Roster Dumps**:
  - Omit `details`/`summary` ("펼쳐보기") character encyclopedias, faction spreadsheets, and spoiler lists unless the user explicitly asks for them. Hint at cast or factions lightly when they sharpen the mood, leaving deeper secrets for players to discover in-play.
- **Idiomatic, Native Korean**:
  - Write Korean directly in a natural register suited to the work (e.g., crisp narrative `~다` or vivid in-character hooks for game-style bot showcases; warm natural `해요체` for personal release notes).
  - Never mix stiff manual-speak (`집행합니다`, `판독해 맞물립니다`), generic AI hype, or English translation calques (e.g., *sharp suit* → `잘 재단된 슈트`, never `날카로운 슈트`; *sever immortality* → `괴물을 단칼에 베어 넘기다`, never `불사를 베어 넘기다`). Read the finished Korean aloud once to catch awkward phrasing before delivery.
- **Full Visual Freedom Beyond Sanitizer Limits**:
  - There is **no** fixed section count, mandatory table/pill formula, or house layout template, and you must **never clone the DOM skeleton of an earlier `dist/releases/*` post** (avoid repeating stock patterns like top/bottom 3-bar rules, `[漢字] ENGLISH` section headers, or 2-column glossary tables across unrelated works). Within the inline-HTML rules in [references/ARCA_LIVE.md](references/ARCA_LIVE.md), design each post's silhouette and palette from scratch around the work's own physical motifs—double-ruled deeds, wax-sealed letters, train tickets, playbills, receipts, dossiers, or crisp editorial typography.

## Delivery Checklist

1. Verify markup against [references/ARCA_LIVE.md](references/ARCA_LIVE.md) (inline `style` only, zero forbidden tags/CSS/comments, zero `background-color` on content-bearing containers, legible across both Dark `#1a1b1e` and Light `#ffffff` canvases, `0px` mobile overflow at `390px`).
2. Keep the paste-ready HTML directly in the reply (and save a copy alongside any prepared upload images in a visible workspace folder such as `dist/releases/<slug>/` using the work's canonical slug without version suffixes, or `output/`, never hidden only under dot-directories like `~/.gemini/`).
