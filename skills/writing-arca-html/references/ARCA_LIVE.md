# Arca.live Restricted WYSIWYG Technical Profile (v8.0)

Hard technical constraints and verified capabilities for Arca.live's Froala HTML code view (`</>`), sanitizer, and light/dark clients (PC web, mobile web, and mobile app), distilled from v8.0 empirical tests (`AR70`–`AR76`, `EV-ARCA-SERVED-015`, `EV-ARCA-LIVE-016..018`). Follow the hard limits so posts register and survive intact; everything outside them is open creative territory.

---

## 1. Sanitizer Contract

### 1-1. Markup, Tags & Registration Safety

- **Inline `style="..."` by default**: Never embed `<head>`, `<style>`, `<script>`, `<link>`, or external stylesheets.
- **Blocked or stripped tags**:
  - Interactive / embeds / unsafe: `button`, `form`, `input`, `select`, `textarea`, `svg`, `math`, `audio`, `object`, `picture`, `source`, `template`, `noscript`
  - Stripped semantic / layout / text tags: **`code`** (use `<pre>` or monospace `<span>`), `section`, `article`, `aside`, `map`, `area`, `meter`, `progress`, `mark`, `small`, `big`, `kbd`, `samp`, `var`, `tt`, `dl`, `dt`, `dd`, `abbr`, `cite`, `dfn`, `q`, `data`, `bdi`, `bdo`, `wbr`
  - Stripped or unwrapped table/list/interaction features (do not rely on): `tfoot` (unwrapped into a second `tbody`), `caption`, `colgroup`, `col`, `scope`, `hidden`, `contenteditable`, `usemap`, `loading`, `details[open]`, `details[name]`, `ol[start]`, `li[value]`
- **Allowed working tags**:
  - `div`, `p`, `span`, `h1`–`h6`, `strong`, `em`, `u`, `s`, `del`, `ins`, `sub`, `sup`, `pre`, `a`, `img`, `figure`, `figcaption`, `br`, `hr`, `blockquote` (style an inner wrapper), `details`, `summary`, `ul`, `ol`, `li`, `table`, `thead`, `tbody`, `tr`, `th`, `td` (`rowspan`/`colspan` survive), `ruby`, `rt`, `time`
  - `video` / `iframe` only for same-post uploads or explicitly approved trusted HTTPS embeds; never invent embed URLs.
  - Prefer `strong`, `em`, `s` over `b`, `i`, `strike`.
- **Forbidden syntax & attributes**:
  - `<!-- HTML comments -->` (stripped on paste)
  - `id="..."` (stripped, breaking fragment links), `on*=` event handlers, `javascript:` URLs, `data:` URI images, legacy `bgcolor`/`cellpadding`/`border`
  - Arbitrary custom `class="..."` (see §1-3 for the scoped host `<span>` classes and Froala `<img>` classes)
- **Registration blocker — ZERO `U+200D` (ZWJ) anywhere** *(verified)*:
  - Raw `U+200D` or entities (`&zwj;`, `&#8205;`, `&#x200D;`)—including joined emoji (`🧑‍🏫`, `👨‍👩‍👧`, `🏳️‍🌈`)—can block post registration entirely. Use single-code-point emoji (`🏫`, `📘`), numeric BMP entities (`&#9888;`, `&#10003;`, `&#9432;`, `&#10022;`, `&#9472;`, `&#9656;`), or plain text.

### 1-2. Direct Inline CSS — Blocked vs Working

- **Blocked or stripped direct CSS**:
  - `display: flex`, `display: grid`, `display: inline-grid`, `grid-*`
  - `position`, `top`, `right`, `bottom`, `left`, `inset`, `z-index`
  - `overflow`, `overflow-x`, `overflow-y`, `overflow-wrap`
  - `transform`, `animation`, `transition`, `opacity` (use `rgba()` color channels), `filter`, `backdrop-filter`, `clip-path`, `mask`, `-webkit-*`, `object-fit`
  - `cursor`, `pointer-events`, `user-select`, `resize`, `writing-mode`, `content`, `conic-gradient()`, `mix-blend-mode`, `background-blend-mode`, `isolation`, `outline`, `outline-offset`
  - Logical box shorthands stripped in tests (`margin-inline`, `padding-inline`, `border-inline-start`—use physical `margin`/`padding`/`border-left`)
  - `:hover`, `::before`, `::after`, `:nth-child`, `@media`, `@keyframes`, custom properties (`--*` declarations are stripped, so do not rely on `var()`), 8-digit hex (`#RRGGBBAA`), non-Arca `url(...)`
- **Reliable allowed direct CSS**:
  - Color & surfaces: `color`, `background`, `background-color`, `linear-gradient()`, `radial-gradient()`, `repeating-linear-gradient()`, `rgba()`, `rgb()`, 6-digit `#RRGGBB`, same-post `url('//ac.arca.live/...')`
  - Typography: `font-family`, `font-size`, `font-weight`, `font-style`, `font-variant`, `letter-spacing`, `word-spacing`, `line-height`, `text-align`, `text-indent`, `text-decoration`, `text-transform`, `vertical-align`, `word-break: keep-all` (optional; allow vertical growth)
  - Box & framing: `padding`, `margin` (including negative `margin-top` / `margin-bottom`), `border`, `border-radius` (large per-corner & elliptical), `border-collapse`, `border-spacing`, `border-image` (square frames only—do not pair with `border-radius`), `box-sizing: border-box`, `width`, `max-width`, `min-width`, `height`, `min-height`, `aspect-ratio` (on frames, not non-square `<img>`), `box-decoration-break: clone`
  - Layout: `display: block | inline | inline-block | inline-flex | table | table-cell`, `float: left | right`, `clear`, `list-style: none`
  - **Scoped `inline-flex` layout toolkit** *(verified `AR70-05`, `AR72-02`, `AR76-04`)*: on a `display:inline-flex` parent, `flex-wrap`, `flex-direction`, `gap` / `column-gap` / `row-gap`, `align-items`, `justify-content` survive; on its children, `flex`, `min-width:0`, `box-sizing:border-box`, `margin-top:auto` survive. Never normalize `display:inline-flex` to `display:flex`.
  - Effects: `box-shadow` (multi-layer, inset, ring, hard-offset), `text-shadow` (glow, engraved, and zero-blur A4 ink)
  - **Caution on `background-clip:text`**: separate `background-clip:text` turns into a solid rectangle in mobile app dark mode; shorthand `background:... text` lost accent colors on PC dark (`AR73-09`). Treat as experimental decoration only, never for essential text.
  - **Displayed code vs live CSS**: mentioning `display:flex` as text inside `<pre>` is fine; only live tags and `style="..."` are restricted.

### 1-3. Scoped Host Site Classes on `<span>` *(verified `AR71-01..04`)*

Direct CSS declarations and host classes are judged separately. Arca strips `class` on `<div>` and `<table>`, and strips custom classes—but preserves specific site/Bootstrap utility classes **on `<span>`** (and editor-owned `fr-fic fr-dii` etc. on `<img>`):

| Purpose | Host classes on `<span>` | Notes |
|---|---|---|
| One-click select & copy | `user-select-all`, `user-select-none`, `user-select-auto` | Add `style="display:block;..."` when block-shaped. Place usage instructions outside; PC clicks then Ctrl+C, mobile long-presses. |
| Viewport swap (`768px`) | `d-block d-md-none` / `d-none d-md-block` | Pair two sibling `<span>`s for narrow vs wide copy/blocks. |
| Anchored overlay / clipping | `position-relative`, `overflow-hidden`, `position-absolute`, `top-0`, `bottom-0`, `start-0`, `end-0`, `start-50`, `translate-middle-x`, `pe-none`, `z-3` | Offset with `margin-*` (inline `top`/`left` are stripped). Avoid `width:0` parents around artwork and avoid `position-fixed` banners. |
| Bounded sticky scroll | `overflow-y-auto`, `position-sticky`, `sticky-top` | Requires explicit container height and opaque panels. |
| Fixed aspect box | `ratio`, `ratio-1x1`, `ratio-4x3`, `ratio-16x9`, `ratio-21x9` | Keep a direct child inside `span.ratio`. |
| Subtle motion / hover reveal | `spinner-border`, `spinner-grow`, `progress`, `progress-bar`, `progress-bar-striped`, `progress-bar-animated`, `user-recent` > `emoticon blur` | Keep core info readable without motion or hover (touch fallback). |
| Flex/grid utilities | `d-flex`, `d-grid`, `flex-column`, `flex-md-row` | Prefer inline `display:inline-flex` for wrapping card rows so layout doesn't depend on host CSS. |

### 1-4. Editor Transformations (Must-Follow Survival Rules)

1. **Links & CTAs (`<a>`)** *(verified)*: Froala strips button/color styles (and often `text-decoration:none`) from `<a>`. Keep button fill, padding, border, `border-radius`, and visible label `color` on inner `inline-block` `<span>`s. Whole-card links (`<a href="..."><div>...</div></a>`) work across photo, title, and inner padding (`AR76-02`), as long as there is a visible destination label inside the link.
2. **Tables (`<table>`)** *(verified)*: Never wrap single-column stacks in a `<table>`—use sibling `<div>`s. For borderless multi-column tables, declare **`border:0` on all three levels: `<table>`, every `<tr>`, and every `<td>`**.
3. **Empty decorative elements** *(verified)*: Froala removes empty `<div>`/`<span>`. Put `&nbsp;` with `font-size:0;line-height:0;` on dividers, dots, and spacer shapes (except intentionally empty editor screenshot `<td>` slots, and inside `user-select-all` copy blocks where `&nbsp;` could leak into clipboard text).
4. **`<pre>` inline styles** *(verified `AR70-04`)*: `<pre>` keeps spaces and line breaks, but inline `style="..."` directly on `<pre>` can be stripped. Style the wrapping `<div>` around `<pre>` instead.
5. **Sibling `inline-block` whitespace wrap** *(verified `AR72-02`)*: Re-editing inserts newlines/spaces between sibling `<div>`s, causing tight `44%+56%` (even `44%+55%`) `inline-block` rows to wrap onto two lines in the mobile app. Prefer `display:inline-flex` for paired rows (or put `font-size:0` on the parent and explicit `font-size` on each child if keeping `inline-block`).
6. **`<img>` in normal paste vs HTML mode vs `<summary>`** *(verified `EV-ARCA-IMG-006`, `AR76-01..04`, `EV-ARCA-LIVE-016`)*:
   - Normal-mode paste strips `width`/`height`/`display`/`margin` → default to `style="max-width:100%;border:0;"` (source width ≤ ~860px).
   - HTML-mode `<img>` (same-post upload edited in `</>`) retains CSS `width` (`160px`, `50%`, `100%`), `min-width`, `max-width`, `height:auto`, `border-radius`, and `box-shadow`—while HTML `width="50%"`, `object-fit`, `margin`, `display`, `filter`, `opacity`, `transform`, and `alt` are stripped or unreliable. Do not mix HTML `width`/`height` with CSS on the same axis, do not put `<img>` inside `<td>`/`<th>`/`display:table`, and always put essential captions in visible text.
   - **Never put `<img>` inside `<summary>` or under a clickable hotspot**: Arca wraps visible `<img>` in `<a target="_blank">` with `position:relative`, so tapping opens the image viewer instead of toggling `<details>`. Use a `background:url()` `<span>` icon instead.
7. **No child clipping on `border-radius`** *(verified)*: Because direct `overflow:hidden` is stripped, repeat matching `border-radius` on outer wrapper, background block, and inner overlay (or use `span.overflow-hidden`).

---

## 2. Dual-Theme Mechanics & Three Surface Modes

### Mode A — Adaptive Transparent Canvas *(Default, cleanest, zero hacks, `verified`)*

Best for clean editorial showcases, patch notes, and posts meant to feel native in both Light and Dark themes across PC web, mobile web, and mobile app.

- Omit fixed paper fills and hardcoded near-black/near-white prose colors; inherit site text (`color:inherit` or omitted).
- Use `border`, `border-left`, translucent dividers, and optional subtle `background:rgba(128,128,128,0.10)` tint.
- Pick **mid-luminance accent hues (`L ≈ 0.17–0.23`)** that hold readable contrast on both dark `#222` and white `#fff`.

### Mode B — Self-Drawn Surface *(Dark / Fixed Light Paper / Mixed-Polarity)*

- **Dark surface *(zero hacks, `verified`)*:** Draw surfaces with dark `linear-gradient()` (`#0b1020`, `#141926`, etc.) and bright text (`contrast >= 3` vs `#222`). Survives every client and theme untouched.
- **Fixed light paper *(v8.0 Test 03 A4 — verified on PC web, mobile app, and mobile web, Light & Dark)*:**
  - *Why v6.9's `0.004`-only guard is no longer enough*: `color:#202020;background-color:rgba(0,0,0,0.004)` defeated PC/mobile web `article.js`, **but still turned white/invisible in the Arca mobile app dark mode** (`AR72-01..03`, `AR73-08`).
  - *Verified A4 recipe*:
    ```css
    background:linear-gradient(#fff8e6,#fff8e6);color:transparent;text-shadow:0 0 0 #202020;background-color:rgba(0,0,0,0.004);
    ```
  - Always place `background-color:rgba(0,0,0,0.004)` **after** any `background:` shorthand (otherwise `background:` resets `background-color` to transparent and mobile web dark mode washes the text out). Never put it on an element that relies on an actual solid/rgba background color, and never place A4 text on bare page background without a light `linear-gradient()` behind it.
  - Same-color descendants (`div`, `span`) inherit cleanly; inline colored spans inside A4 must set all three declarations (`color:transparent;text-shadow:0 0 0 #hex;background-color:rgba(0,0,0,0.004);`).
  - **Crucial A4 caveats**:
    - Never put `color:transparent` on `<summary>` (or a `<details>` ancestor) when keeping the native disclosure triangle `▶`—the triangle disappears! Keep `<summary>` in inherited theme color or a dark bar with bright text, and apply A4 only to the opened light-paper body (or hide the marker with `display:block;list-style:none;` and put A4 on an inner `<span>`).
    - `currentColor` becomes transparent inside A4—give borders/rules explicit colors.
    - Do not stack glow `text-shadow` onto A4 text. Prefer Mode A or Mode B Dark when fixed light paper isn't essential.

### Mode C — Arca-Hosted Background Image Staging *(2-step upload, `verified`)*

Best for full-bleed hero art, arch/circle crops, seamless photo bands, sprite strips, interactive layers, and control-free animated WebP covers.

1. Upload images in normal editor mode; switch to `</>` HTML mode and copy each `src` verbatim (`//ac.arca.live/...?expires=...&key=...`).
2. Keep each uploaded `<img>` hidden in the same post via `style="width: 0px; height: 0px;"` (preserving `data-originalurl` / `class` if present).
3. Apply `background:url('//ac.arca.live/...') 50% 50% / cover no-repeat;` on a plain `<div>` or `<span>` (never `display:table`).
4. **Separate child overlay `<div>`**: Put darkening gradients in a **child `<div>`**, NEVER before `url()` in the same `background:` declaration—a gradient before `url()` can stop Arca from renewing signed `expires`/`key` parameters (`v8.0 §6-7`). (A fallback `linear-gradient()` *after* `url()` behind transparent cutouts is fine.)
5. **~1-hour `expires` TTL**: Editor-copied signed URLs expire ~1 hour after copying (`EV-ARCA-LIVE-018`). Save within an hour, and when revising an existing post later, always start from the fresh re-edit HTML instead of an old local snapshot.
6. **Animated WebP covers**: Visible `<img>` animated WebP can render playback controls (`0:00 / 0:08`) and a white rectangle behind transparency in dark mode. Putting the same-post WebP in `background:url()` with a `padding-top:(H/W*100)%` sizer plays cleanly without controls and keeps transparency (verified PC + mobile browser).

---

## 3. Media, Upload Ergonomics & Workspace Preview Contract

- **1-step paste-ready workflow (default)**: Never invent external image URLs. Use dashed upload slots that the author replaces in normal editor mode. In `uikobo` (`dist/releases/<slug>/`), preserve the exact placeholder pattern consumed by `scripts/release-preview.mjs`:
  ```html
  <div style="border:1.5px dashed rgba(49,120,223,0.6);border-radius:8px;padding:20px 16px;margin:0 0 28px;text-align:center;font-size:13.5px;font-weight:700;color:#3178df;">【이미지 01-showcase.png】</div>
  ```
  (`【이미지 <file>.png|jpg】` or `【영상 <file>.mp4 (...)】`.)
- **Pre-filled `<img>` & square framing**: Keep `<img>` out of `<td>`/`<th>`/`display:table`. To fit a landscape photo inside a square frame without stretching (`object-fit` is stripped), put `display:inline-flex;aspect-ratio:1 / 1;align-items:center;justify-content:center;` on the parent `<div>` and `width:100%;max-width:100%;height:auto;border:0;` on `<img>`.
- **Uploaded MP4 `<video>`**: External MP4 hosts can be rewritten to `/blocked.mp4`; upload MP4 (and optional poster image) to the same post and preserve their exact `src`s. Arca strips `autoplay` and auto-adds `loop` on re-edit (`AR76-02`), so keep `controls muted playsinline preload="metadata"` and manual-play guidance.

---

## 4. Mobile (`~360px`), Typography & Accessibility

- **Column budget at `360px`**: Text cards/profiles 1–2 cols max; short metadata up to 3 cols; long prose, dialogue, and code strictly 1 col.
- **Responsive `inline-flex` wrapping**: For wrapping card grids, a row fits `N` cards when inner parent width ≥ `cardWidth × N + gap × (N - 1)` (with `box-sizing:border-box;min-width:0;max-width:100%` on each card).
- **Spacing & reading comfort**: Keep combined left + right padding across nested wrappers ≤ `48–56px` (`~290–310px` readable width at `360px`). Body copy ≥ `14px` (`line-height: 1.65–2.0`), metadata ≥ `11–12px`. Use `display:table` / `display:table-cell` on `<div>` rows for hanging-indent steps and tagged changelogs.
- **Korean font stacks**:
  - Sans: `'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif`
  - Serif: `'Noto Serif KR','Nanum Myeongjo','AppleMyungjo','Batang',serif`
  - Mono: `'Consolas','Monaco','Courier New',monospace`
  - For oversized Hangul display titles (`32–64px`), tighten tracking (`-1px` to `-2px`) and add intentional `<br>` breaks so `360px` avoids 1-syllable orphans.
- **Links & accessibility**: CTA tap target ≥ `24×24px`; note `새 탭` alongside `target="_blank" rel="noopener noreferrer"`; prefer durable links (`.../releases/latest`) in evergreen showcases; pair color states with text/symbols; use device-neutral verbs (`누르면`, `선택하면`).

---

## 5. Verification Labels & Quick Troubleshooting

- **Status labels**: `verified` (observed after live Arca paste-save-reload) · `viewer-pass` (local `900px`/`360px` light + dark-replica render with `0px` overflow) · `pattern-derived` (allowed vocabulary, untested as a whole) · `experimental` (unproven or client-sensitive).
- **Static & visual checklist** (inspect live tags/`style`, not `<pre>` code text):
  1. Zero `U+200D` ZWJ characters/entities anywhere.
  2. Zero HTML comments, blocked tags (`code`, `section`, `article`, `aside`, `map`, `area`, `button`, `style`, `script`, etc.), `id=`/`on*=`/`javascript:`/`data:`, or unreplaced `{TOKENS}`.
  3. Zero blocked CSS (`display:flex`/`grid`, `position`, `overflow`, `transform`, `opacity`, `filter`, `cursor`, `object-fit`, `var()`, 8-digit hex, non-Arca `url()`), with `flex*`/`gap`/`align-items`/`justify-content` confined to `inline-flex` layouts and host classes confined to allowed `<span>` utilities / Froala `<img>` classes.
  4. CTA button styling on inner `inline-block` `<span>`s (or whole-card `<a><div>` with visible label); `border:0` on all three levels (`table`/`tr`/`td`) of borderless tables; no single-column layout `<table>`; no `<img>` inside `<td>`/`<th>`/`display:table`/`<summary>`.
  5. Surface mode intact: Mode A has no fixed light/dark text or solid light containers; Mode B light paper uses Test 03 A4 (`color:transparent;text-shadow:0 0 0 #ink;background-color:rgba(0,0,0,0.004)`) *after* `background:` and leaves `<summary>` markers visible; Mode C never places a gradient *before* `url()` on the same element and pairs every `url()` with a hidden `0px` source `<img>` and child text overlay.
  6. Visual check at `900px` and `360px`, light and dark: `scrollWidth <= clientWidth` (`0px` overflow), legible contrast, clear focal hierarchy.
- **Registration failure**: Back up title, HTML, and signed `//ac.arca.live/...` URLs before reloading. Check for `U+200D` ZWJ first; `CSRF error` is usually a session/login issue—confirm sign-in and paste into a fresh editor page.
