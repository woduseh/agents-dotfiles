---
name: writing-arca-html
description: "Design and write paste-ready inline HTML showcase and release posts for restricted WYSIWYG editors such as Arca.live (아카라이브), respecting platform sanitizer limits and dark/light dual-theme readability with full creative freedom. Do not use for RisuAI in-bot CSS/backgroundHTML, Uimori Story UI, or normal web apps."
---

# Writing HTML for Restricted WYSIWYG Editors (Arca.live)

Create paste-ready inline HTML posts for restricted WYSIWYG editors such as **Arca.live (아카라이브)**.

Load [references/ARCA_LIVE.md](references/ARCA_LIVE.md) first for the hard sanitizer contract, the three dual-theme surface modes, mobile/accessibility limits, and the verification checklist. Browse [references/RECIPES.md](references/RECIPES.md) as an optional palette of media sparks, structural silhouettes, materials, and craft moves—mix, strip down, or ignore them freely. Everything outside the hard technical constraints is open creative territory.

## Craft & Direction

- **Hook First, Pace & Voice to Fit**: Open with what the reader actually experiences or gains rather than internal plumbing or dry specs. Match the pacing and register to the piece:
  - *Character & world showcases*: keep vivid narrative prose, dialogue hooks, in-world artifacts, and expressive headings freely.
  - *Patch notes, utilities & install guides*: tighten to scannable noun-phrase section headings and crisp 1–2 line bullets so readers can act fast.
- **Original Identity & Macro Silhouette**: Never clone the DOM skeleton of an earlier post. Choose a macro silhouette that fits the work's physical metaphor—Adaptive Transparent Canvas, Full-Bleed Banded Frame, Double-Mat Sheet, Spine-Bound Index Rail, or Mixed-Polarity Stage (dark hero + guarded light paper body)—before styling details. Apply the **generic test**: if swapping the proper nouns would let the exact same design introduce an unrelated work, rework the first look or signature motif.
- **One Winner per First Look**: In the opening screen, let one focal element win (title scale, key visual slot, version/stat number, or an in-world artifact). Never let eyebrow badges, titles, and CTAs shout at equal visual weight.
- **Use Collapsibles Intentionally**: Tuck long cast rosters, spoilers, or past changelogs into `<details>`/`<summary>`, but never hide required install steps, critical warnings, or the primary download link inside a closed fold.
- **Natural Korean**: Write directly in idiomatic Korean that fits the work (e.g., vivid prose for showcases, warm natural 해요체 for personal release notes), avoiding stiff manual-speak or translationese.

## Delivery & Verification

1. **Static & dark-mode check**: Verify markup against [references/ARCA_LIVE.md](references/ARCA_LIVE.md)—zero ZWJ (`U+200D`), zero forbidden tags (`<code>`, `<style>`, `<button>`, etc.) or CSS (`flex`/`grid`/`position`/`overflow`/`opacity`/`cursor`/etc.), CTA button styles on an inner `inline-block` `<span>` rather than `<a>`, `border:0` on all three levels (`table`/`tr`/`td`) of borderless layout tables, and valid dual-theme survival for the chosen surface mode.
2. **One-pass before/after critique**: Review the opening screen at desktop (`900px`) and narrow mobile (`360px`) in both light and dark modes (simulating Arca's dark-mode stripping when using self-drawn surfaces). Name the single largest layout or hierarchy flaw and fix it by adjusting scale, spacing, or competing weight before delivering.
3. **Honest verification labels**: Distinguish local/browser preview (`viewer-pass`) from real Arca.live paste-save-reload observation (`verified`). Never report a preview check as live Arca verification.
4. **Handoff & workspace convention**:
   - For direct paste-ready requests, deliver clean HTML without stray `{TOKENS}` or comments.
   - When saving files or companion upload images, write to a visible gitignored workspace folder (such as `dist/releases/<slug>/` using the canonical slug without version suffixes, or `output/`) rather than hidden dot-directories like `~/.gemini/`.
   - In projects using `preview.html` + `npm run release:sync` (such as `uikobo`), preserve the `【이미지 <filename>】` / `【영상 <filename>】` placeholder format so offline preview syncing continues to work, then run the project's sync and `lint:arca` checks.
