# Arca.live Restricted WYSIWYG Technical Profile

Hard technical constraints enforced by Arca.live's Froala HTML code view (`</>`), post registration sanitizer, and viewer dark-theme overrides (`article.js`). Follow the hard limits strictly so posts register cleanly and never break silently; everything outside these boundaries is open creative territory.

---

## 1. Sanitizer Contract (Hard Limits)

### 1-1. Inline-Only Markup & Blocked Elements

- **Inline `style="..."` only**: Never use `<head>`, `<style>`, `<script>`, `<link>`, or external stylesheets.
- **Forbidden tags (stripped or unsafe)**:
  - Interactive / media / embeds: `button`, `form`, `input`, `select`, `textarea`, `svg`, `math`, `audio`, `object`, `picture`, `source`, `template`, `noscript`
  - Text / semantic tags blocked in Arca: **`code`** (use `<pre>` or monospace `<span>` instead), `mark`, `small`, `big`, `kbd`, `samp`, `var`, `tt`, `dl`, `dt`, `dd`, `abbr`, `cite`, `dfn`, `q`, `data`, `bdi`, `bdo`, `wbr`
- **Forbidden syntax & attributes**:
  - `<!-- HTML comments -->` (stripped on paste)
  - Custom `class="..."` / `id="..."` styling hooks (preserve editor-owned `class="fr-fic fr-dii"` only when revising existing editor-saved HTML)
  - `on*=` event handlers, `javascript:` URLs, `data:` URI images
  - Legacy HTML attributes such as `<table bgcolor="...">` or `cellpadding`/`border` (use inline CSS)
- **Registration-blocking character — ZERO `U+200D` (ZWJ) anywhere** *(verified)*:
  - Zero-width joiner `U+200D` (raw or as `&zwj;`, `&#8205;`, `&#x200D;`) blocks post registration entirely. This includes all ZWJ emoji sequences (`🧑‍🏫`, `👨‍👩‍👧`, `🏳️‍🌈`, etc.) anywhere in headings, body, labels, or displayed filenames.
  - Replace with single-code-point emoji (`🏫`, `📘`), numeric BMP entities (`&#9888;`, `&#10003;`, `&#9432;`, `&#10022;`, `&#9472;`, `&#9656;`), or plain text.
- **Allowed working tags**:
  - `div`, `p`, `span`, `h1`–`h6`, `strong`, `em`, `u`, `s`, `del`, `ins`, `sub`, `sup`, `pre`, `a`, `img`, `br`, `hr`, `blockquote` (style an inner wrapper), `details`, `summary`, `ul`, `ol`, `li`, `table`, `thead`, `tbody`, `tfoot`, `tr`, `th`, `td`, `ruby`, `rt`, `time`
  - `video` / `iframe` only for explicitly approved trusted HTTPS embeds; never invent embed URLs.
  - Prefer `strong`, `em`, `s` over `b`, `i`, `strike`.

### 1-2. Forbidden vs Allowed CSS

- **Forbidden CSS (stripped, broken, or unsafe)**:
  - Layout & positioning: `display: flex`, `display: grid`, `display: inline-grid`, `grid-template-*`, `justify-content`, `align-items`, `flex-wrap`, `gap`, `position`, `top`, `right`, `bottom`, `left`, `z-index`, `overflow`, `overflow-x`, `overflow-y`
  - Effects & clipping: `transform`, `animation`, `transition`, `opacity` (use `rgba()` color channels instead), `filter`, `backdrop-filter`, `clip-path`, `mask`, `-webkit-*`
  - Interaction & misc: `cursor`, `pointer-events`, `user-select`, `resize`, `writing-mode`, `content`, `conic-gradient`, `mix-blend-mode`, `isolation`, `outline`, `outline-offset`
  - Selectors, variables & color syntax: `:hover`, `::before`, `::after`, `:nth-child`, `@media`, `@keyframes`, `var(...)` (operationally unverified), 8-digit hex (`#RRGGBBAA`)
  - `url(...)` with any host other than `ac.arca.live`
- **Reliable allowed CSS**:
  - Color & surfaces: `color`, `background`, `background-color`, `linear-gradient()` (multi-stop & hard-stop stable), `radial-gradient()`, `rgba()`, `rgb()`, 6-digit `#RRGGBB`
  - Arca-hosted background image *(verified)*: `background: url('//ac.arca.live/...') 50% 50% / cover no-repeat` (see Mode C below)
  - Typography: `font-family`, `font-size`, `font-weight`, `font-style`, `font-variant`, `letter-spacing`, `word-spacing`, `line-height`, `text-align`, `text-indent`, `text-decoration`, `text-transform`, `vertical-align`
  - Box & framing: `padding`, `margin` (including negative `margin-top` overlap, *verified*), `border`, `border-radius` (large per-corner & elliptical radii *verified*), `border-collapse`, `border-spacing`, `border-image` (do not combine with `border-radius`), `width`, `max-width`, `min-width`, `height`, `min-height`
  - Layout: `display: block | inline | inline-block | inline-flex | table | table-cell`, `float: right` (inside `<summary>`), `list-style: none`
  - Effects: `box-shadow` (multi-layer, inset, ring, hard-offset all stable), `text-shadow` (multi-layer glow & engraved stable)
- **Non-blocking fallback caution**:
  - Do not make layout survival depend on `calc()`, `clamp()`, `word-break: keep-all`, `box-sizing: border-box`, or `overflow-wrap: anywhere` alone. For oversized Korean display titles, add deliberate `<br>` breaks so `360px` never leaves a 1-syllable orphan even if `word-break` is dropped.

### 1-3. Editor Transformations (Must-Follow Survival Rules)

1. **CTA Anchors (`<a>`)** *(verified)*:
   - Froala/Arca strips inline styles on `<a>` or overrides them with the host link color.
   - Keep only `href`, `target`, `rel`, and `style="text-decoration:none;"` on `<a>`. Put button background, padding, border, `border-radius`, and **the visible label `color`** on a child `display:inline-block` `<span>` (or an inner label `<span>`) inside `<a>`.
2. **Tables (`<table>`)** *(verified)*:
   - **Single-column stacks** (feature lists, notices, step lists, changelogs) MUST use sibling `<div>` blocks, never a `<table>`.
   - Use `<table>` only for genuinely tabular data or unavoidable multi-column visual rows. When no editor lines should appear, declare **`border:0` on all three levels: `<table>`, every `<tr>`, and every `<td>`**.
   - For side-by-side CTA pairs, prefer centered table-free `inline-block` children instead of a layout table.
   - Card grids need `border-collapse:separate; border-spacing:...; border:0;` on `<table>`, `border:0` on `<tr>`, and an explicit `border` on every `<td>`.
3. **Decorative empty elements** *(verified)*:
   - Froala removes empty `<div>`/`<span>`. Always include `&nbsp;` with `font-size:0;line-height:0;` on thin dividers, status dots, and decorative shapes (the sole exception is an intentionally empty editor screenshot `<td>` slot).
4. **Images (`<img>`) & `display:table` overflow** *(verified)*:
   - Arca reduces pasted `<img>` inline style to `max-width` and `border` (dropping `width`, `height`, `display`, `margin`, `border-radius`, `box-shadow`). Keep `<img>` strictly `style="max-width:100%;border:0;"` and style the wrapping `<div>`/`<span>` instead.
   - Never place a pre-filled `<img>` inside `<td>`, `<th>`, or a `display:table` wrapper narrower than the image—even `table-layout:fixed` lets the image blow past the mobile viewport.
5. **No child clipping on `border-radius`** *(verified)*:
   - Because `overflow` is blocked, `border-radius` clips the element's own background (`linear-gradient()` / `url()`), not its children. Repeat the same `border-radius` on outer wrapper, background block, and inner gradient overlay.
6. **Displayed code vs live CSS**:
   - Showing blocked tokens like `display:flex` as visible text inside `<pre>` is fine; only live tags and `style="..."` attributes are constrained.

---

## 2. Dual-Theme Mechanics & Three Surface Modes

### How Arca.live's Dark Mode Script Works *(verified: `article.js`)*

In Dark Mode (canvas `#222222`, or `#000000` in black theme), Arca scans each element's computed `background-color` and `color` against the dark page background:

1. If computed `background-color` is **fully transparent (`alpha = 0`)**, OR its RGB contrast against `#222` is **above 6** (in which case Arca also resets `background-color: initial`, erasing solid light paper!), the element becomes a candidate.
2. If a candidate has an inline `color` whose contrast against `#222` is **below 3**, Arca removes that inline `color`, turning dark ink into theme gray.
3. **`linear-gradient()`, `radial-gradient()`, and `background:url()` are background images**, not `background-color`: Arca never erases them, AND their computed `background-color` stays transparent unless guarded.

Choose one of three surface strategies per post (or combine Dark + Guarded Light inside Mode B):

### Mode A — Adaptive Transparent Canvas *(Default, `verified`)*

Best for clean editorial showcases, patch notes, and posts meant to blend natively with both `#1a1b1e`/`#222` Dark Mode and `#ffffff` Light Mode.

- **No `background-color` on content-bearing containers**, and **no hardcoded near-white or near-black prose text**.
- Set `color: inherit` on root wrapper, headings, and body prose so text adapts automatically to both themes.
- Structure cards and callouts with `border`, `border-left`, and translucent `rgba(...)` dividers.
- Derive **mid-luminance accent hues (`L ≈ 0.17–0.23`)** that hold ~3.8:1–4.6:1 contrast on **both** dark charcoal and pure white.
- Solid accent bars/dots live in decorative empty `<div>`/`<span>` elements with `font-size:0;line-height:0;` and `&nbsp;`.

### Mode B — Self-Drawn Gradient Surface *(Dark / Guarded Light Paper / Mixed-Polarity)*

Best for atmospheric posters, terminals, tactile paper/dossier/envelope artifacts, and mixed-polarity layouts (dark hero cap + crisp light reading body).

- **Dark base** *(no guard needed)*: Draw surfaces with dark `linear-gradient()` (`#0b1020`, `#131926`, etc.) and light text (`contrast >= 3` against `#222`). Survives both Light and Dark themes untouched.
- **Light paper surface or light band in mixed-polarity** *(verified on Arca.live PC dark mode save/reload, 2026-12-28)*:
  1. Draw every light surface with **`linear-gradient()`**, never a solid light `background` / `background-color` (solid `#fffdf6` has contrast > 6 against `#222` and gets erased).
  2. On every element with an inline dark `color` (contrast < 3 against `#222`), append **`background-color:rgba(0,0,0,0.004)`** *after* any `background:` shorthand in the same `style`. Why `0,0,0` + `0.004`: non-zero alpha fails the transparency check, black RGB keeps contrast ≤ 6, and 0.4% alpha is visually invisible.
  3. Never add the guard to an element that already relies on a solid or `rgba()` background color (it would overwrite that color).
  4. Never place guarded dark text directly on the bare Arca page—the guard preserves ink, not paper; it must sit inside a post-drawn light `linear-gradient()` wrapper.

### Mode C — Arca-Hosted Background Image Staging *(Advanced 2-step workflow, `verified`)*

Best when the user will perform a 2-step Arca upload to put photography/key art behind text (full-bleed cover hero, arch hero, seamless photo bands).

1. Upload images in normal editor mode; switch to `</>` HTML mode and copy each `//ac.arca.live/...` `src` verbatim (preserving `?expires=...&key=...`).
2. Keep the uploaded `<img>` in the post hidden via `style="width: 0px; height: 0px;"`.
3. Apply `background:url('//ac.arca.live/...') 50% 50% / cover no-repeat;` on a plain `<div>` (never `display:table`).
4. Always place readable text on an **inner `linear-gradient()` overlay**—never directly over a raw photo. Because `url()` leaves `background-color` transparent, Mode B's dark-mode rules still apply if dark text is used.

---

## 3. Images, Upload Ergonomics & Workspace Preview Contract

- **1-step paste-ready workflow (default)**: Do not invent external `<img src="https://...">` URLs. Place visible dashed upload slots in the HTML so the author replaces them in Arca's normal editor view:
  - In `uikobo` release kits (`dist/releases/<slug>/`), keep the exact placeholder pattern consumed by `scripts/release-preview.mjs` and `preview.html`:
    ```html
    <div style="border:1.5px dashed rgba(49,120,223,0.6);border-radius:8px;padding:20px 16px;margin:0 0 28px;text-align:center;font-size:13.5px;font-weight:700;color:#3178df;">【이미지 01-showcase.png】</div>
    ```
    (`【이미지 <file>.png|jpg】` or `【영상 <file>.mp4 (...)】`.)
- **Pre-filled `<img>` workflow**: Keep `<img src="..." alt="..." style="max-width:100%;border:0;">`, source width ≤ ~860px (or 2× display width inside a fixed-width `inline-block` `<span>` wrapper), framed by a wrapping `<div>`, with its short caption placed directly above. Never put a pre-filled `<img>` inside `<td>` or `display:table`.
- Export companion images to a visible gitignored workspace folder (`dist/releases/<slug>/`, `output/`, etc.).

---

## 4. Mobile (`360px`), Typography & Accessibility

- **Column budget at `360px`**:
  - Text cards / profiles: 1–2 columns max.
  - Short metadata cells: up to 3 columns.
  - Long prose, dialogue, code: strictly 1 column.
  - Fixed asymmetric splits (e.g., `68% / 32%`) are safe only for short tokens/badges; switch to a vertical stack when either side holds long Korean text or a wide CTA.
  - For two blocks that sit side by side on desktop and stack on mobile without `@media`, use sibling `inline-block` blocks with `width:Npx;max-width:100%` (see `RECIPES.md`).
- **Spacing & rhythm**:
  - Keep combined left + right padding across nested wrappers ≤ `48–56px` so `360px` screens preserve `~290–310px` of readable text width.
  - Body text ≥ `14px`, `line-height: 1.65–2.0`; metadata ≥ `11–12px`.
  - Use a clear 3-step spacing ratio: inside component (`6–10px`) < between sibling items (`14–20px`) < major scene break (`32–44px`).
  - Use `display:table` / `display:table-cell` on `<div>` rows (hanging indent) for numbered steps and tagged changelogs so wrapped lines stay aligned under text rather than sliding under badges.
- **Korean typography**:
  - Sans stack: `'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif`
  - Serif stack: `'Noto Serif KR','Nanum Myeongjo','AppleMyungjo','Batang',serif`
  - Mono stack: `'Consolas','Monaco','Courier New',monospace`
  - Pair tight tracking (`-1px` to `-2px`) on big Hangul display titles (`32–64px`), and—when using compact uppercase eyebrows (`10–11px`)—give them wide tracking (`2–5px`). Never add wide tracking to Korean body prose.
- **Links & accessibility**:
  - Primary CTA clickable area ≥ `24×24px` (owned by the `inline-block` child inside `<a>`).
  - When using `target="_blank"`, mention `새 탭` (or equivalent) in the label or surrounding context, and always add `rel="noopener noreferrer"`.
  - Prefer durable release links (`.../releases/latest` or a stable page) over version-pinned asset URLs in evergreen showcase posts.
  - Never convey warnings, statuses, or categories by color alone—pair with a text label or symbol.
  - Use device-neutral action verbs (`누르면`, `선택하면`) unless behavior truly differs by device.

---

## 5. Verification Pass & Troubleshooting

### 5-1. Verification Status Labels

- **`verified`**: Observed after actual Arca.live paste, save, and reload.
- **`viewer-pass`**: Rendered locally at desktop (`900px`) and mobile (`360px`) in light and dark-replica themes with `0px` horizontal overflow and intact colors. Does *not* prove Arca editor save/reload survival.
- **`pattern-derived`**: Composed strictly from allowed vocabulary without unit field test.
- **`experimental`**: Unproven or editor-sensitive (e.g., empty screenshot `<td>` height, multi-layer `background`, `repeating-linear-gradient`).

### 5-2. Static & Visual Checklist

Inspect live tags and `style="..."` attributes (do not flag literal words inside `<pre>` code text):

1. Zero `U+200D` ZWJ characters or entities (`&zwj;`, `&#8205;`, `&#x200D;`) anywhere in the file.
2. Zero HTML comments (`<!--`), forbidden tags (including `<code>`), `class=`/`id=`/`on*=`, `javascript:`/`data:` URIs, or unreplaced `{TOKENS}`.
3. Zero forbidden CSS properties (`flex`/`grid`/`position`/`overflow`/`gap`/`transform`/`opacity`/`filter`/`cursor`/`outline`/`var()`/8-digit hex/non-Arca `url()`).
4. Zero button/color styling directly on `<a>` (all CTA styling lives on child `inline-block` `<span>`s).
5. Zero single-column layout `<table>`s; every borderless `<table>`, `<tr>`, and `<td>` declares `border:0`.
6. Zero pre-filled `<img>` elements inside `<td>`/`<th>`/`display:table`, and no stripped `<img>` styles beyond `max-width:100%;border:0;` (except Mode C hidden `width:0px;height:0px`).
7. Surface-mode compliance:
   - *Mode A*: Zero `background-color` on content-bearing containers; `color: inherit` on prose/headings.
   - *Mode B (light surface)*: Zero solid light `background`/`background-color`; every dark inline `color` (< 3:1 vs `#222`) declares `background-color:rgba(0,0,0,0.004)` *after* `background:` and sits inside a post-drawn light `linear-gradient()`.
   - *Mode C*: Every `background:url()` uses an `ac.arca.live` URL with an inner gradient overlay behind text and repeated `border-radius` on outer/image/overlay wrappers.
8. Visual & responsive pass (`900px` and `360px`, light `#ffffff` + dark `#222`/`#1a1b1e` with `article.js` dark-mode simulation): `scrollWidth <= clientWidth` (`0px` overflow), crisp contrast, clear first-look winner.

### 5-3. Registration Failure Troubleshooting

If Arca refuses to register or save a post:

1. Immediately back up the title, HTML source, and uploaded image URLs (with signed `?expires=...&key=...` query strings) before reloading.
2. Search the HTML for `U+200D` / `&zwj;` / `&#8205;` / `&#x200D;` (the confirmed HTML cause of registration blocking).
3. `CSRF error` is usually a session/login state issue, not an HTML bug—confirm login and paste the backup into a fresh write page.
