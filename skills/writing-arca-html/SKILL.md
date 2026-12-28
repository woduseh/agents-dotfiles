---
name: writing-arca-html
description: "Design and write paste-ready inline HTML showcase and release posts for restricted WYSIWYG editors such as Arca.live (아카라이브), respecting platform sanitizer limits and dark/light dual-theme readability with full creative freedom. Do not use for RisuAI in-bot CSS/backgroundHTML, Uimori Story UI, or normal web apps."
---

# Writing HTML for Restricted WYSIWYG Editors (Arca.live)

Craft paste-ready inline HTML posts for restricted WYSIWYG editors such as **Arca.live (아카라이브)**.

Check [references/ARCA_LIVE.md](references/ARCA_LIVE.md) for the hard platform contract (sanitizer limits, dual-theme survival, media quirks, and verification checks). Browse [references/RECIPES.md](references/RECIPES.md) strictly as an **optional** idea and snippet cabinet—remix, simplify, or skip it completely whenever building from scratch feels better. Everything outside the hard technical boundaries is open creative territory. (In `uikobo`, the full v8.0 empirical log is archived at `docs/references/아카라이브_HTML_GUIDE_v8.0_개정판.md` if you ever want to verify an edge case.)

## Craft Compass

- **Concept & Hook First**: Start from what the work actually is and what the reader experiences first. Let the visual metaphor grow out of something the character, world, or tool would genuinely use rather than repeating a generic card stack, and let one focal element win the opening screen.
- **Natural Korean, Zero Buzzwords**: Write in idiomatic Korean tuned to the piece—vivid narrative or in-character voice for showcases; crisp, scannable lines for patch notes and utilities. State what features actually do in plain words instead of coining awkward compound jargon, and keep install steps, buttons, and warnings unmistakably clear even when the intro speaks in character.
- **Intentional Folds & Interactive Accents**: Use `<details>`/`<summary>` or pure-HTML toggles/reveals when they reinforce the concept or tidy up long rosters and changelogs; never hide required install steps, critical warnings, or primary download links inside a closed fold.
- **Comfortable on Narrow Mobile (`~360px`)**: Prefer responsive `inline-flex` wrapping or clean single-column flow over fragile fixed splits, and pair statuses or warnings with text labels rather than color alone.

## Before Handoff

1. **Sanitizer & dual-theme check**: Verify markup against [references/ARCA_LIVE.md](references/ARCA_LIVE.md)—zero ZWJ (`U+200D`), allowed tags/CSS and scoped `<span>` host classes, CTA button styling on an inner `inline-block` `<span>` (or a whole-card `<a><div>`), `border:0` on borderless tables (`table`/`tr`/`td`), and working light/dark survival (using Test 03 A4 if you draw fixed light paper so it survives the Arca mobile app dark mode too).
2. **Quick visual sanity pass**: Check desktop (`900px`) and narrow mobile (`360px`) in light and dark views (simulating Arca's dark-mode stripping on self-drawn surfaces) and smooth out any obvious hierarchy, contrast, or wrapping snag.
3. **Honest verification status**: Keep local/browser previews (`viewer-pass`) distinct from live Arca.live paste-save-reload observation (`verified`).
4. **Workspace handoff**:
   - For direct paste-ready requests, output clean HTML with no stray `{TOKENS}` or HTML comments.
   - When saving files or companion uploads, write to a visible workspace folder (such as `dist/releases/<slug>/` or `output/`) rather than hidden dot-directories like `~/.gemini/`.
   - In projects using `preview.html` + `npm run release:sync` (such as `uikobo`), preserve the `【이미지 <filename>】` / `【영상 <filename>】` placeholder format and run the project's sync and `lint:arca` checks.
