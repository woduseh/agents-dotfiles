---
name: writing-arca-html
description: "Design and write paste-ready inline HTML showcase and release posts for restricted WYSIWYG editors such as Arca.live (아카라이브), respecting platform sanitizer limits and dark/light dual-theme readability with full creative freedom. Do not use for RisuAI in-bot CSS/backgroundHTML, Uimori Story UI, or normal web apps."
---

# Writing HTML for Restricted WYSIWYG Editors (Arca.live)

Create paste-ready inline HTML posts for restricted WYSIWYG editors such as **Arca.live (아카라이브)**.

Load [references/ARCA_LIVE.md](references/ARCA_LIVE.md) for the hard platform sanitizer, dual-theme contrast, and image-upload rules. Everything outside those technical constraints is open creative territory.

## Craft & Direction

- **Hook First, Pace to Fit**: Open with what the reader actually experiences or gains rather than internal plumbing or dry specs. Keep copy tight by default, and choose the pacing and format—pitch, in-world artifact, narrative teaser, or release guide—that best suits the work.
- **Use Collapsibles Intentionally**: Keep the main flow clean and scannable; if cast notes, spoilers, install steps, or detailed changelogs help the reader, tuck them into `<details>`/`<summary>` rather than dumping them inline.
- **Natural Korean**: Write directly in idiomatic Korean in the register that fits the piece (e.g., vivid narrative prose for character/world showcases, warm natural 해요체 for personal release notes), avoiding stiff manual-speak or awkward translationese.
- **Original Visual Identity**: Design each post's structure, motifs, and palette fresh for the work—never clone the DOM skeleton of an earlier post.

## Delivery

1. Verify markup against [references/ARCA_LIVE.md](references/ARCA_LIVE.md) (inline `style` only, zero forbidden tags/CSS/comments, zero `background-color` on content-bearing containers, legible on both Dark `#1a1b1e` and Light `#ffffff`, `0px` overflow at `390px`).
2. Put the paste-ready HTML directly in the reply. When exporting companion upload images or saving files for the user, write them to a visible gitignored workspace folder (such as `dist/releases/<slug>/` using the canonical slug without version suffixes, or `output/`) rather than burying them under hidden dot-directories like `~/.gemini/`.
