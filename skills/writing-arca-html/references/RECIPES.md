# Arca.live Sanitizer-Safe Craft & Composition Recipes (v8.0)

Optional starting points, layout skeletons, materials, and pure-HTML interactive tricks that obey [ARCA_LIVE.md](ARCA_LIVE.md). **None of these are mandatory templates**—mix, strip down, invert, or ignore them completely whenever a fresh structure serves the work better.

Replace `{TOKENS}` with concrete work-derived values before delivery. For dark ink on a Mode B fixed light `linear-gradient()` surface, use v8.0 Test 03 A4 (`color:transparent;text-shadow:0 0 0 #ink;background-color:rgba(0,0,0,0.004);` *after* any `background:` shorthand) so text survives PC web, mobile web, and the Arca mobile app dark mode alike.

---

## 1. Media & Medium Sparks (Optional)

Think in real-world media when a work calls for atmosphere, or drop framing altogether:

| Family | Concrete media ideas | Natural visual move |
|---|---|---|
| **Publication** | Broadsheet newspaper, magazine feature, indie zine, cinema credits, photobook | Giant scale contrast, airy whitespace, columns, pull quotes, quiet hairlines |
| **Archive & Institutional** | Case dossier, museum accession label, medical chart, field specimen sheet, court verdict | Serial/accession codes, asymmetrical status header, crisp data rows |
| **Technical & System** | Terminal / syslog, blueprint sheet, hardware control panel, retro OS window | Monospace stream, timestamps, status lamps, engraved borders |
| **Broadcast & Signal** | Breaking bulletin, radio intercept transcript, weather/status board | Frequency header, signal strip, live lower-third, raw transcript lines |
| **Commercial & Travel** | Boarding pass / train ticket, product catalog, auction lot sheet, classified ad | Perforated dashed cutline stub, lot numbers, 2-column catalog grid |
| **Narrative & Mail** | Field journal, postal envelope & letters, mythic manuscript, scrapbook | Kraft envelope, postage stamp + postmark, sealed `<details>`, first-syllable drop cap |
| **Game & Roster** | Character select screen, quest log, achievement board, crafting recipe | Responsive `inline-flex` roster, role chips with text labels, progress bars |
| **Tactile Craft** | Cork pinboard, pinned memo notes, parchment codex, metal plaque | Cork vignette + 3D pushpins, masking tape strips, layered shadows |
| **Social & Feed** | Community board post & comments, chat log, email thread, profile page | Authentic thread/message rhythm with speaker handles and reactions |
| **Ceremonial & Stage** | Theater playbill, tarot record, royal proclamation, relic catalog | Act/intermission tables, centered poise, wax-seal or double-mat medallions |

---

## 2. Structural Starting Points (Distinct Silhouettes)

### 2-1. Frameless Adaptive Editorial (`Mode A`, Zero Outer Box)

No page fill, no outer card border—breathing room, typography, thin rules, and artwork sitting natively on Arca's light or dark canvas.

```html
<div style="max-width:740px;margin:0 auto;padding:24px 8px 36px;color:inherit;font-family:'Noto Serif KR','Nanum Myeongjo','AppleMyungjo','Batang',serif;font-size:15.5px;line-height:1.95;">
  <div style="font-size:38px;line-height:1.2;letter-spacing:-1px;font-weight:900;color:inherit;">작품 제목</div>
  <div style="margin-top:8px;font-family:'Pretendard','Noto Sans KR',sans-serif;font-size:13px;color:#7a8290;">짧은 한 줄 정보 · v1.0</div>
  <div style="height:1px;background:linear-gradient(90deg,{ACCENT},rgba(128,128,128,0.15));margin:24px 0 28px;font-size:0;line-height:0;">&nbsp;</div>
  <p style="margin:0 0 22px;color:inherit;">배경색이나 카드 테두리 없이, 여백과 문장 호흡과 이미지만으로 숨 쉬는 에디토리얼 구성.</p>
  <div style="border-left:2px solid {ACCENT};padding:2px 0 2px 16px;margin:26px 0;font-size:17px;line-height:1.75;color:inherit;">&ldquo;인상적인 대사 한 줄.&rdquo;</div>
</div>
```

*(In Mode A, pick a mid-luminance `{ACCENT}` with `L ≈ 0.17–0.23` so it reads cleanly on both `#ffffff` and `#222222`.)*

### 2-2. Type-Led Poster / Giant Scale (`viewer-pass`)

Force from radical title or version scale (`56–88px`) and empty space. Keep stacked Korean lines to ~5–6 syllables so `360px` avoids 1-syllable orphans.

```html
<div style="max-width:860px;margin:0 auto;background:linear-gradient(180deg,#0b1020,#121a36);border:1px solid #2b3557;color:#d8deef;font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif;">
  <div style="background:linear-gradient(90deg,#f2a541,#ffc163);padding:8px 20px;color:transparent;text-shadow:0 0 0 #1a1206;background-color:rgba(0,0,0,0.004);font-size:11px;font-weight:900;letter-spacing:4px;">호외 · 23:59 · NO.12</div>
  <div style="padding:40px 24px 8px;">
    <div style="font-size:60px;line-height:1.05;font-weight:900;color:#ffffff;letter-spacing:-2px;">심야<br>우편국</div>
    <div style="font-size:12px;letter-spacing:2px;color:#f2a541;font-weight:700;margin-top:18px;">v1.2 · 편지 3편</div>
  </div>
  <div style="height:2px;margin:26px 24px 0;background:linear-gradient(90deg,#f2a541,rgba(242,165,65,0));font-size:0;line-height:0;">&nbsp;</div>
  <div style="padding:6px 24px 28px;">
    <div style="padding:16px 0;border-bottom:1px solid #2b3557;"><span style="display:inline-block;width:46px;font-size:22px;font-weight:900;color:#f2a541;">01</span><span style="font-size:15px;font-weight:800;color:#ffffff;">등대지기에게</span><span style="font-size:13px;color:#9aa6c6;"> — 첫 메시지 A</span></div>
    <div style="padding:16px 0;"><span style="display:inline-block;width:46px;font-size:22px;font-weight:900;color:#f2a541;">02</span><span style="font-size:15px;font-weight:800;color:#ffffff;">막차 운전사에게</span><span style="font-size:13px;color:#9aa6c6;"> — 첫 메시지 B</span></div>
  </div>
</div>
```

### 2-3. Postal Envelope, Postage Stamp & Sealed `<details>` (`pattern-derived`, A4 + dark `<summary>`)

Notice `<summary>` uses a dark seal band with bright text (so its native disclosure triangle stays visible), while the cream letter body uses v8.0 Test 03 A4.

```html
<div style="max-width:820px;margin:0 auto;padding:12px;background:linear-gradient(160deg,#d8c39b,#c9ae7f);border:1px solid #b39565;font-family:'Noto Serif KR','Nanum Myeongjo','AppleMyungjo','Batang',serif;">
  <div style="background:linear-gradient(175deg,#fffaf0,#f6ecd6);border:2px dashed #b8473b;padding:22px 20px 26px;">
    <div style="text-align:right;">
      <span style="display:inline-block;padding:10px 14px;border:3px dotted #b8473b;background:linear-gradient(180deg,#fdf3e1,#f7e3c4);text-align:center;vertical-align:top;"><span style="display:block;font-size:10px;letter-spacing:3px;color:transparent;text-shadow:0 0 0 #b8473b;background-color:rgba(0,0,0,0.004);">POSTE</span><span style="display:block;font-size:28px;line-height:1.1;font-weight:900;color:transparent;text-shadow:0 0 0 #7a2a22;background-color:rgba(0,0,0,0.004);">v1.2</span></span><span style="display:inline-block;width:66px;height:66px;line-height:66px;margin:28px 0 0 -18px;border:3px double rgba(47,63,110,0.6);border-radius:50%;text-align:center;font-size:11px;font-weight:700;letter-spacing:1px;color:transparent;text-shadow:0 0 0 #2f3f6e;background-color:rgba(0,0,0,0.004);vertical-align:top;">23:59</span>
    </div>
    <div style="font-size:38px;line-height:1.2;font-weight:900;color:transparent;text-shadow:0 0 0 #2a1f14;background-color:rgba(0,0,0,0.004);margin-top:8px;">심야 우편국</div>
    <div style="margin-top:20px;">
      <details style="margin-bottom:8px;">
        <summary style="padding:12px 14px;background:linear-gradient(90deg,#5b2824,#7a352f);border:1px solid #471d1a;font-size:14px;font-weight:700;color:#fff6ea;">To. 등대지기에게 <span style="float:right;font-size:11px;color:#f3cf9b;">봉인</span></summary>
        <div style="padding:12px 14px;border:1px solid #d4bc92;border-top:0;background:linear-gradient(180deg,#fffdf7,#fbf4e4);font-size:14px;line-height:1.8;color:transparent;text-shadow:0 0 0 #3a2c1c;background-color:rgba(0,0,0,0.004);">봉인을 풀면 나오는 내용</div>
      </details>
    </div>
  </div>
</div>
```

### 2-4. Cork Pinboard & 3D Pushpin Notes (`pattern-derived`, A4)

```html
<div style="max-width:840px;margin:0 auto;padding:24px 18px;background:linear-gradient(135deg,#cba978,#a8854f);border:2px solid #785226;box-shadow:inset 0 0 100px rgba(90,60,25,0.35),inset 0 0 0 10px rgba(120,82,38,0.52);font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif;">
  <div style="max-width:440px;margin:0 auto;padding:12px 18px 20px;background:linear-gradient(170deg,#fffef8,#f4f0e2);border:1px solid #d8ccb0;box-shadow:0 8px 18px rgba(50,32,10,0.34);">
    <div style="text-align:center;margin-bottom:8px;font-size:0;line-height:0;"><span style="display:inline-block;width:14px;height:14px;border-radius:50%;background:linear-gradient(135deg,#e04b3e,#9e1f15);box-shadow:0 2px 4px rgba(0,0,0,0.45),inset 2px 2px 2px rgba(255,255,255,0.6),inset -2px -2px 3px rgba(0,0,0,0.28);font-size:0;line-height:0;">&nbsp;</span></div>
    <div style="font-size:17px;font-weight:900;color:transparent;text-shadow:0 0 0 #241c13;background-color:rgba(0,0,0,0.004);">게시판 메모 제목</div>
    <div style="font-size:14px;line-height:1.72;color:transparent;text-shadow:0 0 0 #3d3326;background-color:rgba(0,0,0,0.004);margin-top:6px;">압정으로 꽂아 둔 쪽지 본문.</div>
  </div>
</div>
```

### 2-5. Raw Terminal / Radio Intercept Log (`pattern-derived`)

```html
<div style="max-width:820px;margin:0 auto;padding:20px;background:linear-gradient(180deg,#0a0e0c,#0e1512);border:1px solid #284236;box-shadow:inset 0 0 34px rgba(0,20,10,0.6);color:#d7ebe0;font-family:'Consolas','Monaco','Courier New',monospace;">
  <div style="font-size:11px;letter-spacing:2px;color:#72a38a;border-bottom:1px solid #284236;padding-bottom:10px;">RX 148.125 MHz · RECORDING</div>
  <div style="font-size:13.5px;line-height:1.95;margin-top:14px;">
    <span style="color:#f59e0b;text-shadow:0 0 6px rgba(245,158,11,0.45);">17:40:02</span> 수신 신호 포착 — 발신자 미상<br>
    <span style="color:#34d399;text-shadow:0 0 6px rgba(52,211,153,0.45);">17:40:19</span> &ldquo;북쪽 검문소요. 동생이 거기서 내려야 하는데.&rdquo;<br>
    <span style="color:#72a38a;">17:40:44</span> [CARRIER LOST]
  </div>
</div>
```

### 2-6. Mixed-Polarity Stage (`pattern-derived`, Dark Hero + A4 Light Paper)

```html
<div style="max-width:860px;margin:0 auto;border:2px solid #161b2e;box-shadow:5px 5px 0 #161b2e;background:linear-gradient(180deg,#fcfaf4,#f5f0e6);font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif;">
  <div style="padding:28px 24px 24px;background:linear-gradient(160deg,#12172a,#1c2440);border-bottom:4px solid #d94a38;">
    <div style="font-family:'Consolas','Monaco','Courier New',monospace;font-size:11px;letter-spacing:3px;font-weight:800;color:#f3a871;">ARCHIVE · v1.0</div>
    <div style="font-family:'Noto Serif KR','Nanum Myeongjo','AppleMyungjo','Batang',serif;font-size:38px;line-height:1.15;font-weight:900;letter-spacing:-1px;color:#ffffff;margin-top:10px;">작품 제목</div>
  </div>
  <div style="padding:22px 24px;">
    <div style="font-size:16px;font-weight:900;color:transparent;text-shadow:0 0 0 #161b2e;background-color:rgba(0,0,0,0.004);">섹션 제목</div>
    <div style="font-size:14px;line-height:1.8;color:transparent;text-shadow:0 0 0 #3d4456;background-color:rgba(0,0,0,0.004);margin-top:6px;">밝은 종이 표면과 짙은 잉크가 PC 웹·모바일 웹·아카 앱 다크모드 모두에서 유지됩니다.</div>
  </div>
</div>
```

### 2-7. System Control Panel / Dossier Header (`pattern-derived`)

```html
<div style="max-width:840px;margin:0 auto;padding:20px;background:linear-gradient(160deg,#10131c,#1a2130);border:2px solid #3c4860;color:#edf2f8;font-family:'Consolas','Monaco','Courier New',monospace;">
  <div style="display:table;width:100%;border-bottom:1px solid #3c4860;padding-bottom:12px;">
    <div style="display:table-cell;vertical-align:middle;font-size:17px;font-weight:900;color:#ffffff;">SYSTEM PANEL</div>
    <div style="display:table-cell;vertical-align:middle;text-align:right;">
      <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:linear-gradient(#34d399,#34d399);box-shadow:0 0 8px #34d399;font-size:0;line-height:0;">&nbsp;</span><span style="font-size:10.5px;color:#9eb0c8;margin-left:7px;">ONLINE</span>
    </div>
  </div>
  <table style="width:100%;border-collapse:collapse;border:0;margin-top:14px;">
    <tbody>
      <tr style="border:0;">
        <th style="width:28%;text-align:left;padding:9px 11px;border:1px solid #3c4860;color:#9eb0c8;font-size:11px;">FORMAT</th>
        <td style="padding:9px 11px;border:1px solid #3c4860;color:#edf2f8;font-size:13px;font-family:'Pretendard','Noto Sans KR',sans-serif;">값 또는 설명</td>
      </tr>
      <tr style="border:0;">
        <th style="text-align:left;padding:9px 11px;border:1px solid #3c4860;color:#9eb0c8;font-size:11px;">VERSION</th>
        <td style="padding:9px 11px;border:1px solid #3c4860;color:#edf2f8;font-size:13px;font-family:'Pretendard','Noto Sans KR',sans-serif;">v1.0</td>
      </tr>
    </tbody>
  </table>
</div>
```

---

## 3. Responsive `inline-flex`, Lists & Folds (v8.0)

### 3-1. Wrapping `inline-flex` Card Grid (`3 → 2 → 1`, no `@media`, `verified` `AR70-05`)

Switch `flex:1 1 174px` (last card expands) to `flex:0 1 174px` + parent `justify-content:center` for fixed-width centered cards. For bottom-aligned card footers, add `align-items:stretch` on parent, `display:inline-flex;flex-direction:column` on each card, and `margin-top:auto` on the footer.

```html
<div style="display:inline-flex;flex-wrap:wrap;align-items:stretch;gap:10px;width:100%;box-sizing:border-box;vertical-align:top;">
  <div style="flex:1 1 174px;min-width:0;max-width:100%;box-sizing:border-box;padding:14px;border:1px solid {BORDER};border-radius:8px;color:inherit;">
    <div style="font-size:15px;font-weight:800;color:inherit;">카드 A</div>
    <div style="font-size:13px;line-height:1.68;margin-top:5px;color:inherit;">본문 폭에 맞춰 자동으로 열 수가 바뀝니다.</div>
  </div>
  <div style="flex:1 1 174px;min-width:0;max-width:100%;box-sizing:border-box;padding:14px;border:1px solid {BORDER};border-radius:8px;color:inherit;">
    <div style="font-size:15px;font-weight:800;color:inherit;">카드 B</div>
    <div style="font-size:13px;line-height:1.68;margin-top:5px;color:inherit;">표 테두리 누수 없이 깔끔하게 정렬됩니다.</div>
  </div>
  <div style="flex:1 1 174px;min-width:0;max-width:100%;box-sizing:border-box;padding:14px;border:1px solid {BORDER};border-radius:8px;color:inherit;">
    <div style="font-size:15px;font-weight:800;color:inherit;">카드 C</div>
    <div style="font-size:13px;line-height:1.68;margin-top:5px;color:inherit;">360px에서는 자연스럽게 쌓입니다.</div>
  </div>
</div>
```

### 3-2. Paired Two-Column Row That Stays on One Line (`verified` `AR72-02`)

Replaces fragile `44%+56%` `inline-block` splits that break in the Arca app due to re-edit whitespace.

```html
<div style="display:inline-flex;width:100%;flex-wrap:wrap;align-items:stretch;gap:6px;box-sizing:border-box;vertical-align:top;">
  <div style="flex:1 1 0;min-width:0;box-sizing:border-box;padding:9px 10px;text-align:center;font-size:14px;font-weight:700;background:rgba(128,128,128,0.10);color:inherit;">왼쪽 항목</div>
  <div style="flex:1 1 0;min-width:0;box-sizing:border-box;padding:9px 10px;text-align:center;font-size:14px;font-weight:700;background:rgba(128,128,128,0.20);color:inherit;">오른쪽 항목</div>
</div>
```

### 3-3. Hanging-Indent Lists (`display:table` on `<div>`)

Wrapped lines at `360px` stay aligned under text rather than sliding beneath badges.

```html
<div style="border-left:2px solid {ACCENT};margin-left:8px;">
  <div style="display:table;width:100%;box-sizing:border-box;padding:10px 0 10px 14px;border-bottom:1px solid {BORDER};">
    <div style="display:table-cell;width:32px;vertical-align:top;"><span style="display:inline-block;width:22px;height:22px;line-height:22px;text-align:center;border-radius:50%;background:linear-gradient(135deg,{ACCENT},{ACCENT_DARK});color:{CTA_TEXT};font-size:11px;font-weight:800;">1</span></div>
    <div style="display:table-cell;vertical-align:top;font-size:14px;line-height:1.7;color:inherit;">단계 설명 — 360px에서도 번호 아래로 떨어지지 않음</div>
  </div>
</div>

<div style="display:table;width:100%;box-sizing:border-box;padding:10px 0;border-bottom:1px solid {BORDER};">
  <div style="display:table-cell;width:62px;vertical-align:top;"><span style="display:inline-block;width:50px;padding:2px 0;text-align:center;border:1px solid {ACCENT};border-radius:4px;font-family:'Consolas','Monaco','Courier New',monospace;font-size:10px;font-weight:800;letter-spacing:1px;color:{ACCENT};">NEW</span></div>
  <div style="display:table-cell;vertical-align:top;font-size:14px;line-height:1.68;color:inherit;"><strong>항목 제목</strong> — 한 줄 요약</div>
</div>
```

### 3-4. Collapsible Section (`<details>` / `<summary>`)

Keep `<summary>` in inherited theme color (or dark fill + bright text) so the native disclosure arrow stays visible. Never put `cursor:pointer` or `<img>` inside `<summary>`.

```html
<details style="margin:14px 0;border:1px solid rgba(128,128,128,0.42);border-radius:6px;">
  <summary style="padding:11px 14px;background:rgba(128,128,128,0.10);font-size:14px;font-weight:700;color:inherit;">
    접기 제목 <span style="float:right;font-size:11px;font-weight:400;color:#7a8290;">펼쳐 보기</span>
  </summary>
  <div style="padding:12px 14px;font-size:14px;line-height:1.8;color:inherit;">세부 내용</div>
</details>
```

---

## 4. Anchor-Safe CTAs & Whole-Card Links

Never put button/color styles on `<a>`; put them on inner `inline-block` `<span>`s.

### Single CTA & Table-Free Dual CTA Pair

```html
<div style="text-align:center;padding:16px 0;">
  <a href="{URL}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;"><span style="display:inline-block;padding:12px 32px;background:linear-gradient(135deg,{ACCENT},{ACCENT_DARK});border:1px solid {ACCENT};border-radius:8px;"><span style="color:{CTA_TEXT};font-size:14px;font-weight:800;">다운로드 · 새 탭</span></span></a>
</div>

<div style="text-align:center;padding:12px 0;">
  <a href="{URL_A}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;"><span style="display:inline-block;width:42%;min-width:136px;margin:4px;padding:12px 8px;background:linear-gradient(135deg,{ACCENT},{ACCENT_DARK});border-radius:8px;text-align:center;"><span style="color:{CTA_TEXT};font-size:13px;font-weight:800;">본편 다운로드 · 새 탭</span></span></a>
  <a href="{URL_B}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;"><span style="display:inline-block;width:42%;min-width:136px;margin:4px;padding:11px 8px;border:1.5px solid {ACCENT};border-radius:8px;text-align:center;"><span style="color:{ACCENT};font-size:13px;font-weight:800;">동반 모듈 · 새 탭</span></span></a>
</div>
```

### Whole-Card Link (`<a><div>`, `verified` `AR76-02`)

Photo, title, and inner padding all act as one clickable link; always include a visible destination label because `img alt` is stripped.

```html
<a href="{URL}" target="_blank" rel="noopener noreferrer"><div style="padding:14px 18px;border:1px solid {BORDER};border-left:5px solid {ACCENT};background:rgba(128,128,128,0.10);color:inherit;">
  <div style="width:160px;max-width:100%;line-height:0;"><img src="{IMG_URL}" alt="표지" style="max-width:100%;border:0;"></div>
  <div style="margin-top:10px;font-size:16px;font-weight:800;line-height:1.45;">자료집 열기 · 새 탭</div>
</div></a>
```

---

## 5. Images, Media & Background-Image Staging (v8.0)

### 1-Step Upload Placeholder (`uikobo` `release:sync` Compatible)

```html
<div style="border:1.5px dashed rgba(49,120,223,0.6);border-radius:8px;padding:20px 16px;margin:0 0 28px;text-align:center;font-size:13.5px;font-weight:700;color:#3178df;">【이미지 01-showcase.png】</div>
```

### Square Letterboxed Photo Frame & `<figure>` Caption (`verified` `AR76-01`, `AR76-04`)

Fits a landscape photo cleanly inside a 1:1 square without stretching (since `object-fit` is stripped).

```html
<div style="text-align:center;">
  <div style="display:inline-flex;box-sizing:content-box;width:160px;max-width:100%;aspect-ratio:1 / 1;align-items:center;justify-content:center;vertical-align:top;border:2px solid {BORDER};background:linear-gradient(#12172a,#12172a);font-size:0;line-height:0;">
    <img src="{IMG_URL}" alt="가로 사진" style="width:100%;max-width:100%;height:auto;border:0;">
  </div>
</div>

<figure style="margin:0 auto;max-width:360px;padding:12px;line-height:0;text-align:center;border:1px solid {BORDER};">
  <img src="{IMG_URL}" alt="장면" style="max-width:100%;border:0;">
  <figcaption style="padding:12px 2px 2px;font-size:14px;line-height:1.55;color:inherit;">장면 설명</figcaption>
</figure>
```

### Mode C — Animated WebP Cover Without Player Controls (`verified` `AR75-01`, `EV-ARCA-LIVE-018`)

Keep the hidden `0px` source `<img>` in the post. For non-square ratios, set `padding-top:(H / W * 100)%` (e.g. `56.25%` for 16:9).

```html
<div style="background:url('{ARCA_IMG}') 50% 50% / cover no-repeat;">
  <div style="padding-top:100%;font-size:0;line-height:0;">&nbsp;</div>
</div>
<div style="font-size:0;line-height:0;"><img src="{ARCA_IMG}" alt="" style="width: 0px; height: 0px;"></div>
```

### Mode C — 1-Upload Multi-Frame Sprite Strip (`verified` `EV-ARCA-LIVE-018`)

Upload one horizontal strip of `N` equal tiles (e.g. 5 character expressions) and slice each slot via `background-size: (N*100)% 100%` and `background-position: ((k-1)/(N-1)*100)% 50%` (for 5 tiles: `0%`, `25%`, `50%`, `75%`, `100%`).

```html
<div style="display:inline-flex;width:100%;box-sizing:border-box;gap:8px;vertical-align:top;font-size:0;line-height:0;">
  <div style="flex:1 1 0;min-width:0;border-radius:12px;background:url('{ARCA_IMG}') 0% 50% / 500% 100% no-repeat;"><div style="padding-top:100%;">&nbsp;</div></div>
  <div style="flex:1 1 0;min-width:0;border-radius:12px;background:url('{ARCA_IMG}') 25% 50% / 500% 100% no-repeat;"><div style="padding-top:100%;">&nbsp;</div></div>
  <div style="flex:1 1 0;min-width:0;border-radius:12px;background:url('{ARCA_IMG}') 50% 50% / 500% 100% no-repeat;"><div style="padding-top:100%;">&nbsp;</div></div>
  <div style="flex:1 1 0;min-width:0;border-radius:12px;background:url('{ARCA_IMG}') 75% 50% / 500% 100% no-repeat;"><div style="padding-top:100%;">&nbsp;</div></div>
  <div style="flex:1 1 0;min-width:0;border-radius:12px;background:url('{ARCA_IMG}') 100% 50% / 500% 100% no-repeat;"><div style="padding-top:100%;">&nbsp;</div></div>
</div>
```

### Mode C — Arch Hero, Overlapping Dome & Arch Portrait Card (`verified` / `viewer-pass`)

Always keep gradient overlays in a **child `<div>`**, never before `url()` in the same `background:`.

```html
<div style="max-width:860px;margin:0 auto;border-radius:430px 430px 0 0;background:linear-gradient(175deg,#34352a,#25261b);color:#ece6d8;">
  <div style="border-radius:430px 430px 0 0;background:url('{ARCA_IMG}') 50% 0% / cover no-repeat;">
    <div style="border-radius:430px 430px 0 0;padding:420px 16px 140px;text-align:center;background:linear-gradient(to top,rgba(30,31,22,0.97),rgba(30,31,22,0.72) 34%,rgba(30,31,22,0.05) 64%,rgba(30,31,22,0));">
      <div style="font-size:17px;letter-spacing:5px;color:#ece6d8;">HERO TITLE</div>
    </div>
  </div>
</div>
<div style="max-width:860px;margin:-100px auto 0;padding:46px 20px 24px;border-radius:50% 50% 0 0 / 100px 100px 0 0;background:linear-gradient(180deg,#3a3b2e,#2f3025);color:#ece6d8;">
  다음 섹션 내용
</div>
```

Arch portrait card (crops a rectangular upload into an arch without editing the image):

```html
<div style="text-align:center;">
  <div style="display:inline-block;width:168px;max-width:44%;vertical-align:top;margin:0 4px 18px;">
    <div style="padding:3px;border-radius:84px 84px 14px 14px;background:linear-gradient(180deg,#b9853f,#7a4a1c);">
      <div style="border-radius:81px 81px 0 0;background:url('{ARCA_IMG}') 50% 0% / cover no-repeat;font-size:0;line-height:0;"><div style="height:200px;">&nbsp;</div></div>
      <div style="padding:7px 4px;border-radius:0 0 11px 11px;background:linear-gradient(#4a1a1c,#4a1a1c);font-size:16px;font-weight:700;color:#f0d9a0;">인물 이름</div>
    </div>
    <div style="margin-top:6px;font-size:13px;color:inherit;">짧은 소개</div>
  </div>
</div>
```

---

## 6. Pure-HTML Interactive & Copyable Devices (v8.0)

Use only when the interaction adds real character or utility—keep essential info readable even without clicking.

### 6-1. One-Click Copyable Note (`span.user-select-all`, `verified` `AR71-01`)

Keep instructions and decorations outside `span.user-select-all` so copied plain text stays spotless. For composable prompt builders, nest sibling `<details>` inside `span.user-select-all` with `<span class="user-select-none">` around each `<summary>` title.

```html
<div style="margin:12px 0;">
  <div style="margin-bottom:6px;font-size:13px;font-weight:700;color:inherit;">PC는 클릭 후 Ctrl+C, 모바일은 길게 눌러 복사하세요.</div>
  <span class="user-select-all" style="display:block;padding:12px 16px;border-left:4px solid {ACCENT};line-height:1.7;background:rgba(128,128,128,0.10);color:inherit;">복사할 첫 줄<br>복사할 둘째 줄</span>
</div>
```

### 6-2. Off-to-On Toggle Switch (`box-shadow` active layer, `verified` `EV-ARCA-LIVE-018`)

The "ON" pill is drawn purely with `box-shadow` shifted upward (`-(switchHeight + summaryBottomPadding)` = `-42px`), so clicks pass straight through the shadow back to `<summary>` to toggle off again! Keep the title on one line at `360px`.

```html
<details style="display:block;background:linear-gradient(#2c1d3a,#2c1d3a);border-radius:10px;">
  <summary style="display:block;list-style:none;padding:12px 16px;"><div style="display:inline-flex;width:100%;box-sizing:border-box;align-items:center;gap:10px;vertical-align:top;"><div style="flex:1 1 0;min-width:0;font-size:16px;line-height:30px;font-weight:700;color:#ffffff;">옵션 스위치</div><span style="display:inline-block;width:54px;height:30px;box-sizing:border-box;padding:3px;border-radius:15px;background:linear-gradient(#5a4569,#5a4569);font-size:0;line-height:0;"><span style="display:inline-block;width:24px;height:24px;border-radius:50%;background:linear-gradient(#cdbbd8,#cdbbd8);vertical-align:top;">&nbsp;</span></span></div></summary>
  <div style="height:0;padding:0 16px;text-align:right;font-size:0;line-height:0;"><span style="display:inline-block;width:54px;height:30px;box-sizing:border-box;padding:3px;border-radius:15px;text-align:right;vertical-align:top;box-shadow:0 -42px 0 #cf62ae;"><span style="display:inline-block;width:24px;height:24px;border-radius:50%;vertical-align:top;box-shadow:0 -42px 0 #ffffff;">&nbsp;</span></span></div>
  <div style="padding:0 16px 16px;font-size:14.5px;line-height:1.7;color:#fff1fa;">켜졌을 때 나타나는 내용</div>
</details>
```

### 6-3. In-Place Door / Envelope Reveal (`verified` `EV-ARCA-LIVE-018`)

Opens *in place* over the door/cover graphic while leaving the top ~10% strip (`160% - 150%`) clickable to close again. (`url()` comes before fallback `linear-gradient()`.)

```html
<div style="max-width:420px;margin:0 auto;font-size:0;line-height:0;">
  <details style="display:block;">
    <summary style="display:block;list-style:none;background:url('{ARCA_IMG}') 50% 0% / 100% 100% no-repeat,linear-gradient(#3767c0,#3767c0);"><div style="padding-top:160%;">&nbsp;</div></summary>
    <div style="display:inline-flex;width:100%;box-sizing:border-box;align-items:stretch;vertical-align:top;margin-top:-150%;background:linear-gradient(#0b1433,#070d22);">
      <div style="flex:0 0 0px;min-width:0;padding-top:150%;">&nbsp;</div>
      <div style="flex:1 1 0;min-width:0;box-sizing:border-box;padding:16px;font-size:15px;line-height:1.7;color:#eef3ff;">문을 열면 같은 자리에 나타나는 안쪽 내용</div>
    </div>
  </details>
</div>
```

### 6-4. Bounded Sticky Scroll Stage (`span.overflow-y-auto` + `position-sticky`, `pattern-derived`)

```html
<span class="overflow-y-auto position-relative" style="display:block;height:132px;border:1px solid {BORDER};border-radius:10px;">
  <span class="position-sticky top-0" style="display:block;box-sizing:border-box;height:132px;padding:20px;background:linear-gradient(#13263e,#2c5268);color:#ffffff;">01 · 첫 장면<br>이 창 안에서 아래로 스크롤하세요.</span>
  <span class="position-sticky top-0" style="display:block;box-sizing:border-box;height:132px;padding:20px;background:linear-gradient(#163d44,#235a4f);color:#ffffff;">02 · 둘째 장면<br>다음 장면이 위를 덮습니다.</span>
</span>
```

---

## 7. Materials, Shadows & Expressive Details

### Tactile Surface Recipes

| Material | Starting CSS |
|---|---|
| **Cream paper** *(use A4 text)* | `background:linear-gradient(170deg,#fffef8,#f4f0e2);border:1px solid #e0d6bd;box-shadow:0 9px 18px rgba(50,32,10,0.34);` |
| **Cork board** | `background:linear-gradient(135deg,#cba978,#a8854f);box-shadow:inset 0 0 110px rgba(90,60,25,0.35),inset 0 0 0 12px rgba(120,82,38,0.52);` |
| **Dark parchment** | `background:linear-gradient(170deg,#1a1408,#1e180e);border:1px solid #3a2a18;box-shadow:inset 0 0 30px rgba(20,10,0,0.5);` |
| **Terminal glass** | `background:linear-gradient(180deg,#0a0a0a,#0d120d);box-shadow:inset 0 0 40px rgba(0,20,0,0.5);` |
| **Velvet** | `background:linear-gradient(160deg,#1a0020,#0a0010);box-shadow:inset 0 0 50px rgba(80,0,60,0.32);` |
| **Metal plaque** | `background:linear-gradient(180deg,#3a3a3a,#1a1a1a);border:2px solid #666666;text-shadow:0 1px 0 #000000;` |
| **Glass-like panel** | `background:linear-gradient(165deg,rgba(255,255,255,0.09),rgba(255,255,255,0.03));border:1px solid rgba(255,255,255,0.18);box-shadow:0 4px 20px rgba(0,0,0,0.28);` |

### Handy Micro-Tricks

- **Hard-offset / double-mat / glow shadows**: `box-shadow:5px 5px 0 #161b2e;` · `box-shadow:inset 0 0 0 5px #18131d,inset 0 0 0 6px rgba(212,175,104,0.65);` · `text-shadow:0 0 12px #ffd700,0 0 30px rgba(255,215,0,0.4);`
- **Multi-line inline highlighter pill (`box-decoration-break:clone`)**:
  ```html
  <div style="line-height:2.25;font-size:15px;"><span style="box-decoration-break:clone;padding:3px 9px;border:1px solid #9c563e;border-radius:14px;background:linear-gradient(#f0be7a,#f0be7a);color:transparent;text-shadow:0 0 0 #583221;background-color:rgba(0,0,0,0.004);">줄이 바뀌어도 양쪽 끝이 둥글게 이어지는 강조 문장.</span></div>
  ```
- **Overhang border tab** (negative `margin-top` over known background):
  ```html
  <div style="margin-top:12px;border:1px solid #f2a541;padding:0 18px 18px;">
    <div style="margin-top:-11px;"><span style="display:inline-block;padding:2px 10px;background:linear-gradient(180deg,#0b1020,#0b1020);color:#f2a541;font-size:12px;font-weight:800;letter-spacing:3px;">CHAPTER 02</span></div>
    <div style="font-size:15px;color:#d8deef;margin-top:10px;">프레임 테두리를 걸치고 앉은 라벨</div>
  </div>
  ```
- **Code block (style wrapper `<div>`, never directly on `<pre>` or `<code>`)**:
  ```html
  <div style="background:linear-gradient(180deg,#121620,#0d1018);border:1px solid #2b3448;margin:16px 0;">
    <div style="padding:7px 12px;border-bottom:1px solid #2b3448;font-family:'Consolas','Monaco','Courier New',monospace;font-size:11px;color:#9aa8c7;">snippet.txt</div>
    <div style="padding:14px;color:#e6ecf8;font-family:'Consolas','Monaco','Courier New',monospace;font-size:12px;line-height:1.75;"><pre>code line here</pre></div>
  </div>
  ```
- **Dividers, Metric Gauge & Ruby**:
  ```html
  <div style="height:2px;background:linear-gradient(90deg,rgba(0,0,0,0),{ACCENT},rgba(0,0,0,0));margin:22px 0;font-size:0;line-height:0;">&nbsp;</div>

  <div style="padding:14px 16px;border:1px solid {BORDER};border-top:2px solid {ACCENT};">
    <div style="display:table;width:100%;">
      <div style="display:table-cell;vertical-align:bottom;"><strong style="font-size:24px;color:inherit;">132KB</strong> <span style="font-size:12px;color:{META};">이전 824KB</span></div>
      <div style="display:table-cell;width:64px;vertical-align:bottom;text-align:right;"><span style="display:inline-block;padding:2px 7px;border:1px solid {ACCENT};border-radius:4px;font-size:11px;font-weight:800;color:{ACCENT};">-84%</span></div>
    </div>
    <div style="padding:1px;margin-top:10px;border:1px solid {BORDER};border-radius:4px;font-size:0;line-height:0;"><div style="width:16%;height:6px;background:linear-gradient(90deg,{ACCENT},{ACCENT_DARK});border-radius:3px;font-size:0;line-height:0;">&nbsp;</div></div>
  </div>

  <ruby>東<rt>ひがし</rt></ruby><ruby>京<rt>きょう</rt></ruby>
  ```
