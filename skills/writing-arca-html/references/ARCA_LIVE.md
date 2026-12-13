# Arca.live Restricted WYSIWYG Technical Profile

Hard technical constraints enforced by Arca.live's Froala HTML code view (`</>`) and viewer dark/light theme overrides. Follow these strictly so designs never break silently; everything else in visual art direction is free.

## 1. Sanitizer Contract (Hard Limits)

- **Inline `style="..."` only**: Do not use `<head>`, `<style>`, `<script>`, `<link>`, `<button>`, `<iframe>`, `<svg>`, `<form>`, `<input>`, `class`, `id`, or `on*=` event handlers.
- **Forbidden CSS**:
  - Positioning & layers: `position`, `top`, `left`, `right`, `bottom`, `z-index`
  - Modern layout: `display: flex`, `display: grid`, `justify-content`, `align-items`, `flex-wrap`, `gap`
  - Effects & motion: `transform`, `animation`, `@keyframes`, `transition`, `filter`, `backdrop-filter`
  - Opacity & clipping: `opacity` (use `rgba()` alpha on colors/borders instead), `overflow`, `overflow-x`, `overflow-y`
  - Selectors & variables: `var(...)`, pseudo-classes/elements (`:hover`, `::before`, `::after`), `@media`
  - Color syntax: 8-digit hex (`#RRGGBBAA`) and `<table bgcolor="...">` (use 6-digit `#RRGGBB`, `rgb()`, or `rgba()`)
- **Reliable building blocks**:
  - Vertical mobile-first flow (`max-width: 680px–740px; margin: 0 auto; word-break: keep-all;`)
  - Structural & inline tags: `<div>`, `<p>`, `<h1>`–`<h3>`, `<span>`, `<strong>`, `<em>`, `<code>`, `<pre>`, `<table>`/`<tbody>`/`<tr>`/`<td>`, `<a>`, `<br>`
  - Display & box model: `display: block | inline | inline-block | table`, `margin`, `padding`, `width`, `max-width`, `height`, `border`, `border-radius`, `box-shadow`, typography (`font-family`, `font-size`, `font-weight`, `font-style`, `line-height`, `letter-spacing`, `text-align`, `text-shadow`)
- **Comments**: `<!-- HTML comments -->` are stripped on paste. Omit comments cleanly (if a durable marker is ever needed, use `<p style="font-size:0;line-height:0;margin:0;padding:0;">marker</p>`).

## 2. Dual-Theme Background & Contrast Rule (Critical)

Arca.live strips or overrides `background-color` on **content-bearing containers** in Dark Mode (`#1a1b1e` canvas, `#e6e4df` default text), while many readers view posts in Light Mode (`#ffffff` canvas, `#222222` default text).

- **Never put `background-color` on content-bearing containers**, and **never hardcode near-white (`#e8dfc0`) or near-black (`#181715`) prose text**—when the platform strips the container background, single-polarity text vanishes against the opposite theme.
- **Set `color: inherit` on the root wrapper, headings, and body prose** so text automatically adapts to `#e6e4df` in Dark Mode and `#222222` in Light Mode.
- **Use borders for cards and callouts**: `border`, `border-left`, and translucent `rgba(...)` dividers hold visual structure cleanly across both themes without needing fill colors.
- **Use empty decorative `<div>` elements for solid color accents** (e.g., short centered rules, seal dividers, or accent bars—not necessarily full-width top/bottom stripes): Empty divs keep their `background-color` in both modes. Always include `font-size:0;line-height:0;` with `<br>` so the editor neither collapses an empty tag nor inflates `<br>` to one line-height:
  ```html
  <div style="height:1px;width:56px;margin:0 auto 16px;background-color:<accent-hex>;font-size:0;line-height:0;"><br></div>
  ```
- **Derive bespoke mid-luminance accent hues ($L \approx 0.17\text{–}0.23$) per work** (rather than reusing one default gold/red palette across posts) so colored labels, stamps, and highlights achieve ~3.8:1–4.6:1 contrast against **both** `#1a1b1e` and `#ffffff` simultaneously (avoid pale pastel yellows on white or deep navy/maroon on dark charcoal).

## 3. Images & Upload Ergonomics

- Do not rely on external `<img src="https://...">` URLs. Place clean visible upload slots in the HTML so the user can swap them in Arca.live's normal editor view after pasting HTML in `</>` code view:
  ```html
  <div style="border:1.5px dashed rgba(166,117,34,0.6);border-radius:8px;padding:22px 16px;margin:0 0 32px;text-align:center;font-size:13.5px;font-weight:700;color:#a67522;">【이미지 01-showcase.png】</div>
  ```
- When generating or cropping companion screenshots/art, export ready-to-upload `.png` files into an **easily accessible, gitignored workspace folder** (such as `dist/releases/<slug>/` using the work's canonical slug without version suffixes, or `output/`, not buried solely in hidden `~/.gemini/` scratch paths) so they are easy to select from the browser file picker.

## 4. Verification Pass

Before returning the HTML:
1. **Static scan**: Confirm zero matches for `<!--`, forbidden tags (`head|style|script|link|button|iframe|img|svg|form|input`), `class=`/`id=`/`on*=`, forbidden CSS properties/vars/8-digit hex/`bgcolor`, and any `background(-color)` element whose inner HTML is not `""` or `"<br>"`.
2. **Visual & responsive check (when Playwright/Chromium is available)**: Render the snippet at `960px` (desktop) and `390px` (mobile) on both `#1a1b1e` (`color:#e6e4df`) and `#ffffff` (`color:#222222`), checking `scrollWidth <= clientWidth` (`0px` overflow), exact decorative bar heights, and comfortable dual-theme contrast.
