# Arca.live Sanitizer-Safe Craft & Composition Recipes

Optional starting points, layout skeletons, materials, and visual tricks that obey [ARCA_LIVE.md](ARCA_LIVE.md). **None of these are mandatory templates or checklists**—mix, strip down, invert, or ignore them freely to invent whatever medium and rhythm best expresses the work.

Replace `{TOKENS}` with concrete work-derived values before delivery. When placing dark text (`< 3:1` vs `#222`) inside a Mode B light `linear-gradient()` surface, append `background-color:rgba(0,0,0,0.004)` *after* any `background:` shorthand in the same `style`.

---

## 1. Media & Medium Inspiration (Optional Starting Sparks)

Think in real-world media rather than generic "card stacks." Pick a native medium, blend two into a hybrid, or drop framing altogether:

| Family | Concrete media ideas | Natural visual move |
|---|---|---|
| **Publication** | Broadsheet newspaper, magazine feature, indie zine, cinema credits, photobook | Giant scale contrast, airy whitespace, columns, pull quotes, quiet hairlines |
| **Archive & Institutional** | Case dossier, museum accession label, medical chart, field specimen sheet, court verdict | Serial/accession codes, asymmetrical status header, crisp data rows |
| **Technical & System** | Terminal / syslog, blueprint sheet, hardware control panel, retro OS window | Monospace stream, timestamps, status lamps, engraved borders |
| **Broadcast & Signal** | Breaking bulletin, radio intercept transcript, weather/status board | Frequency header, signal strip, live lower-third, raw transcript lines |
| **Commercial & Travel** | Boarding pass / train ticket, product catalog, auction lot sheet, classified ad | Perforated dashed cutline stub, lot numbers, 2-column catalog grid |
| **Narrative & Mail** | Field journal, postal envelope & letters, mythic manuscript, scrapbook | Kraft envelope, postage stamp + postmark, sealed `<details>`, first-syllable drop cap |
| **Game & Roster** | Character select screen, quest log, achievement board, crafting recipe | 2-column responsive roster, role chips (with text labels), progress bars |
| **Tactile Craft** | Cork pinboard, pinned memo notes, parchment codex, metal plaque | Cork vignette + 3D pushpins, masking tape strips, layered shadows |
| **Social & Feed** | Community board post & comments, chat log, email thread, profile page | Authentic thread/message rhythm with speaker handles and reactions |
| **Ceremonial & Stage** | Kabuki / theater playbill, tarot record, royal proclamation, relic catalog | Act/intermission tables, vertical/centered poise, wax-seal or double-mat medallions |

---

## 2. Structural Starting Points (8 Distinct Silhouettes)

### 2-1. Frameless Adaptive Editorial (`Mode A`, Zero Outer Box)

No page fill, no outer card border—just breathing room, typography, thin rules, and artwork sitting directly on Arca's light or dark canvas.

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

Force from radical title or version scale (`56–88px`) and empty space—works on dark or guarded light surfaces. Keep stacked Korean lines to ~5–6 syllables so `360px` never leaves a 1-syllable orphan.

```html
<div style="max-width:860px;margin:0 auto;background:linear-gradient(180deg,#0b1020,#121a36);border:1px solid #2b3557;color:#d8deef;font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif;">
  <div style="background:linear-gradient(90deg,#f2a541,#ffc163);padding:8px 20px;color:#1a1206;background-color:rgba(0,0,0,0.004);font-size:11px;font-weight:900;letter-spacing:4px;">호외 · 23:59 · NO.12</div>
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

### 2-3. Postal Envelope, Postage Stamp & Sealed `<details>` (`viewer-pass`)

A kraft envelope where the version becomes the stamp value, a circular postmark overlaps via negative margin, and sealed `<details>` letters are the centerpiece.

```html
<div style="max-width:820px;margin:0 auto;padding:12px;background:linear-gradient(160deg,#d8c39b,#c9ae7f);border:1px solid #b39565;color:#3a2c1c;background-color:rgba(0,0,0,0.004);font-family:'Noto Serif KR','Nanum Myeongjo','AppleMyungjo','Batang',serif;">
  <div style="background:linear-gradient(175deg,#fffaf0,#f6ecd6);border:2px dashed #b8473b;padding:22px 20px 26px;">
    <div style="text-align:right;">
      <span style="display:inline-block;padding:10px 14px;border:3px dotted #b8473b;background:linear-gradient(180deg,#fdf3e1,#f7e3c4);text-align:center;vertical-align:top;"><span style="display:block;font-size:10px;letter-spacing:3px;color:#b8473b;background-color:rgba(0,0,0,0.004);">POSTE</span><span style="display:block;font-size:28px;line-height:1.1;font-weight:900;color:#7a2a22;background-color:rgba(0,0,0,0.004);">v1.2</span></span><span style="display:inline-block;width:66px;height:66px;line-height:66px;margin:28px 0 0 -18px;border:3px double rgba(47,63,110,0.6);border-radius:50%;text-align:center;font-size:11px;font-weight:700;letter-spacing:1px;color:#2f3f6e;background-color:rgba(0,0,0,0.004);vertical-align:top;">23:59</span>
    </div>
    <div style="font-size:38px;line-height:1.2;font-weight:900;color:#2a1f14;background-color:rgba(0,0,0,0.004);margin-top:8px;">심야 우편국</div>
    <div style="margin-top:20px;">
      <details style="margin-bottom:8px;"><summary style="padding:12px 14px;background:linear-gradient(90deg,#f3e4c6,#fbf3e2);border:1px solid #d4bc92;font-size:14px;font-weight:700;color:#3a2c1c;background-color:rgba(0,0,0,0.004);">To. 등대지기에게 <span style="float:right;font-size:11px;color:#b8473b;background-color:rgba(0,0,0,0.004);">봉인</span></summary><div style="padding:12px 14px;border:1px solid #d4bc92;border-top:0;background:linear-gradient(180deg,#fffdf7,#fbf4e4);font-size:14px;color:#4a3a28;background-color:rgba(0,0,0,0.004);">봉인을 풀면 나오는 내용</div></details>
    </div>
  </div>
</div>
```

### 2-4. Cork Pinboard & 3D Pushpin Notes (`pattern-derived`)

Tactile cork board (`box-shadow` vignette + wood frame) pinning floating cream notes with CSS-shaded 3D pushpins. Combine with §3-1 for 2-column pinned notes on desktop.

```html
<div style="max-width:840px;margin:0 auto;padding:24px 18px;background:linear-gradient(135deg,#cba978,#a8854f);border:2px solid #785226;box-shadow:inset 0 0 100px rgba(90,60,25,0.35),inset 0 0 0 10px rgba(120,82,38,0.52);font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif;">
  <div style="max-width:440px;margin:0 auto;padding:12px 18px 20px;background:linear-gradient(170deg,#fffef8,#f4f0e2);border:1px solid #d8ccb0;box-shadow:0 8px 18px rgba(50,32,10,0.34);color:#2d251b;background-color:rgba(0,0,0,0.004);">
    <div style="text-align:center;margin-bottom:8px;font-size:0;line-height:0;"><span style="display:inline-block;width:14px;height:14px;border-radius:50%;background:linear-gradient(135deg,#e04b3e,#9e1f15);box-shadow:0 2px 4px rgba(0,0,0,0.45),inset 2px 2px 2px rgba(255,255,255,0.6),inset -2px -2px 3px rgba(0,0,0,0.28);font-size:0;line-height:0;">&nbsp;</span></div>
    <div style="font-size:17px;font-weight:900;color:#241c13;background-color:rgba(0,0,0,0.004);">게시판 메모 제목</div>
    <div style="font-size:14px;line-height:1.72;color:#3d3326;background-color:rgba(0,0,0,0.004);margin-top:6px;">압정으로 꽂아 둔 쪽지 본문.</div>
  </div>
</div>
```

### 2-5. Raw Terminal / Radio Intercept Log (`pattern-derived`)

Phosphor monospace log stream with inset screen glow—amber, cyan, white, or green; no marketing boxes needed.

```html
<div style="max-width:820px;margin:0 auto;padding:20px 20px;background:linear-gradient(180deg,#0a0e0c,#0e1512);border:1px solid #284236;box-shadow:inset 0 0 34px rgba(0,20,10,0.6);color:#d7ebe0;font-family:'Consolas','Monaco','Courier New',monospace;">
  <div style="font-size:11px;letter-spacing:2px;color:#72a38a;border-bottom:1px solid #284236;padding-bottom:10px;">RX 148.125 MHz · RECORDING</div>
  <div style="font-size:13.5px;line-height:1.95;margin-top:14px;">
    <span style="color:#f59e0b;text-shadow:0 0 6px rgba(245,158,11,0.45);">17:40:02</span> 수신 신호 포착 — 발신자 미상<br>
    <span style="color:#34d399;text-shadow:0 0 6px rgba(52,211,153,0.45);">17:40:19</span> &ldquo;북쪽 검문소요. 동생이 거기서 내려야 하는데.&rdquo;<br>
    <span style="color:#72a38a;">17:40:44</span> [CARRIER LOST]
  </div>
</div>
```

### 2-6. Split Ticket / Boarding Pass (`pattern-derived`)

Asymmetric body + dashed tear-off stub. Keep the stub side compact (short serial + CTA), or stack vertically when text is long on `360px`.

```html
<div style="max-width:820px;margin:0 auto;background:linear-gradient(135deg,#fbfaf6,#f1ece0);border:1.5px solid #213654;color:#1b2636;background-color:rgba(0,0,0,0.004);font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif;">
  <div style="display:table;width:100%;">
    <div style="display:table-cell;width:66%;vertical-align:middle;padding:20px 20px;">
      <div style="font-family:'Consolas','Monaco','Courier New',monospace;font-size:10.5px;letter-spacing:2.5px;color:#213654;background-color:rgba(0,0,0,0.004);">BOARDING PASS · NO.042</div>
      <div style="font-size:24px;font-weight:900;color:#142033;background-color:rgba(0,0,0,0.004);margin-top:6px;">티켓 제목</div>
      <div style="font-size:13.5px;line-height:1.68;color:#4a5668;background-color:rgba(0,0,0,0.004);margin-top:6px;">핵심 안내 한 줄</div>
    </div>
    <div style="display:table-cell;width:34%;vertical-align:middle;padding:18px 14px;text-align:center;border-left:2px dashed #7f94b0;">
      <div style="font-family:'Consolas','Monaco','Courier New',monospace;font-size:10px;color:#5a6c85;background-color:rgba(0,0,0,0.004);">GATE</div>
      <div style="font-family:'Consolas','Monaco','Courier New',monospace;font-size:18px;font-weight:900;color:#142033;background-color:rgba(0,0,0,0.004);margin:4px 0 10px;">v1.0</div>
      <a href="{URL}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;"><span style="display:inline-block;padding:9px 14px;background:linear-gradient(135deg,#213654,#142338);border-radius:4px;"><span style="color:#ffffff;font-size:12px;font-weight:800;">탑승 · 새 탭</span></span></a>
    </div>
  </div>
</div>
```

### 2-7. System Control Panel / Dossier Header (`pattern-derived`)

Header with live status lamp + clean bordered key/value specification table (`border:0` on `table`/`tr`, explicit `border` on `th`/`td`).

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

### 2-8. Mixed-Polarity Stage (`viewer-pass`)

Dark atmospheric hero/showcase band transitioning cleanly into a guarded light reading body inside one shared frame.

```html
<div style="max-width:860px;margin:0 auto;border:2px solid #161b2e;box-shadow:5px 5px 0 #161b2e;background:linear-gradient(180deg,#fcfaf4,#f5f0e6);color:#1d2233;background-color:rgba(0,0,0,0.004);font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif;">
  <div style="padding:28px 24px 24px;background:linear-gradient(160deg,#12172a,#1c2440);border-bottom:4px solid #d94a38;">
    <div style="font-family:'Consolas','Monaco','Courier New',monospace;font-size:11px;letter-spacing:3px;font-weight:800;color:#f3a871;">ARCHIVE · v1.0</div>
    <div style="font-family:'Noto Serif KR','Nanum Myeongjo','AppleMyungjo','Batang',serif;font-size:38px;line-height:1.15;font-weight:900;letter-spacing:-1px;color:#ffffff;margin-top:10px;">작품 제목</div>
  </div>
  <div style="padding:22px 24px;">
    <div style="font-size:16px;font-weight:900;color:#161b2e;background-color:rgba(0,0,0,0.004);">섹션 제목</div>
    <div style="font-size:14px;line-height:1.8;color:#3d4456;background-color:rgba(0,0,0,0.004);margin-top:6px;">밝은 종이 표면과 남색 잉크가 다크모드에서도 그대로 유지됩니다.</div>
  </div>
</div>
```

---

## 3. Multi-Column, List & Fold Layouts

### 3-1. Responsive Two-Column Stack (No `@media`, `viewer-pass`)

Side-by-side on desktop, automatically stacked on `360px` phones. Keep column widths + spacer within the outer container width and omit horizontal margins on the columns.

```html
<div style="text-align:center;">
  <div style="display:inline-block;width:360px;max-width:100%;vertical-align:top;margin:0 0 16px;text-align:left;">Left column</div><span style="display:inline-block;width:18px;">&nbsp;</span><div style="display:inline-block;width:360px;max-width:100%;vertical-align:top;margin:0 0 16px;text-align:left;">Right column</div>
</div>
```

### 3-2. Two-Column Catalog / Roster Grid (`pattern-derived`)

Uses `border-collapse:separate` with explicit `border:0` on `table`/`tr` and explicit cell `border` on every `td`. Keep text cards to 2 columns max so `360px` stays readable.

```html
<table style="width:100%;border-collapse:separate;border-spacing:10px 0;border:0;">
  <tbody>
    <tr style="border:0;">
      <td style="width:50%;vertical-align:top;padding:15px;background:linear-gradient(165deg,#241d15,#1e1b2a);border:1px solid #f0a840;color:#e8e4f0;">
        <span style="display:inline-block;padding:2px 7px;border:1px solid #f0a840;color:#f0a840;font-size:10px;font-weight:800;letter-spacing:1.5px;">분류 A</span>
        <div style="font-size:16px;font-weight:800;color:#ffffff;margin-top:8px;">항목 A</div>
        <div style="font-size:13px;line-height:1.7;color:#cfc8de;margin-top:5px;">짧은 설명</div>
      </td>
      <td style="width:50%;vertical-align:top;padding:15px;background:linear-gradient(165deg,#14211f,#1e1b2a);border:1px solid #4ec9b0;color:#e8e4f0;">
        <span style="display:inline-block;padding:2px 7px;border:1px solid #4ec9b0;color:#4ec9b0;font-size:10px;font-weight:800;letter-spacing:1.5px;">분류 B</span>
        <div style="font-size:16px;font-weight:800;color:#ffffff;margin-top:8px;">항목 B</div>
        <div style="font-size:13px;line-height:1.7;color:#cfc8de;margin-top:5px;">짧은 설명</div>
      </td>
    </tr>
  </tbody>
</table>
```

### 3-3. Compact 3-Column Meta Strip (`pattern-derived`)

Short tokens/numbers only (never long prose).

```html
<table style="width:100%;border-collapse:collapse;border:0;">
  <tbody>
    <tr style="border:0;">
      <td style="width:33%;padding:10px;border:1px solid {BORDER};text-align:center;color:inherit;"><strong>VERSION</strong><br><span style="font-size:12px;color:{META};">v1.0</span></td>
      <td style="width:34%;padding:10px;border:1px solid {BORDER};text-align:center;color:inherit;"><strong>FORMAT</strong><br><span style="font-size:12px;color:{META};">.charx</span></td>
      <td style="width:33%;padding:10px;border:1px solid {BORDER};text-align:center;color:inherit;"><strong>LANG</strong><br><span style="font-size:12px;color:{META};">KR / EN</span></td>
    </tr>
  </tbody>
</table>
```

### 3-4. Hanging-Indent Lists (`display:table` on `<div>`, `viewer-pass`)

Wrapped lines at `360px` stay aligned under the text column instead of sliding beneath numbers or tags, with zero `<table>` border leakage.

Numbered step row:

```html
<div style="border-left:2px solid {ACCENT};margin-left:8px;">
  <div style="display:table;width:100%;padding:10px 0 10px 14px;border-bottom:1px solid {BORDER};">
    <div style="display:table-cell;width:32px;vertical-align:top;"><span style="display:inline-block;width:22px;height:22px;line-height:22px;text-align:center;border-radius:50%;background:linear-gradient(135deg,{ACCENT},{ACCENT_DARK});color:{CTA_TEXT};font-size:11px;font-weight:800;">1</span></div>
    <div style="display:table-cell;vertical-align:top;font-size:14px;line-height:1.7;color:inherit;">단계 설명 — 360px에서도 배지 아래로 떨어지지 않음</div>
  </div>
</div>
```

Semantic tagged row:

```html
<div style="display:table;width:100%;padding:10px 0;border-bottom:1px solid {BORDER};">
  <div style="display:table-cell;width:62px;vertical-align:top;"><span style="display:inline-block;width:50px;padding:2px 0;text-align:center;border:1px solid {ACCENT};border-radius:4px;font-family:'Consolas','Monaco','Courier New',monospace;font-size:10px;font-weight:800;letter-spacing:1px;color:{ACCENT};">NEW</span></div>
  <div style="display:table-cell;vertical-align:top;font-size:14px;line-height:1.68;color:inherit;"><strong>항목 제목</strong> — 한 줄 요약</div>
</div>
```

### 3-5. Collapsible Section (`<details>` / `<summary>`)

Never put `cursor:pointer` on `<summary>`.

```html
<details style="margin:14px 0;">
  <summary style="padding:12px 16px;border:1px solid {BORDER};border-radius:6px;font-size:13.5px;font-weight:700;color:{ACCENT};">
    접기 제목 <span style="float:right;font-size:11px;font-weight:400;color:{META};">펼쳐 보기</span>
  </summary>
  <div style="padding:14px 16px;border:1px solid {BORDER};border-top:0;font-size:14px;line-height:1.8;color:inherit;">
    세부 내용
  </div>
</details>
```

---

## 4. Anchor-Safe CTAs

Never style `<a>` beyond `text-decoration:none;`; put button fill, padding, border, radius, and label `color` on inner `inline-block` `<span>` children. (If `{CTA_TEXT}` is dark ink on a bright button, append `background-color:rgba(0,0,0,0.004);` to the label `<span>`.)

### Single CTA

```html
<div style="text-align:center;padding:18px 0;">
  <a href="{URL}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;"><span style="display:inline-block;padding:12px 32px;background:linear-gradient(135deg,{ACCENT},{ACCENT_DARK});border:1px solid {ACCENT};border-radius:8px;"><span style="color:{CTA_TEXT};font-size:14px;font-weight:800;">다운로드 · 새 탭</span></span></a>
</div>
```

### Gradient-Border Ghost CTA (`pattern-derived`)

Outer `padding:2px` draws a gradient border; outer `border-radius` exceeds inner by `2px`.

```html
<div style="text-align:center;padding:18px 0;">
  <a href="{URL}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;"><span style="display:inline-block;padding:2px;border-radius:14px;background:linear-gradient(135deg,{ACCENT},{ACCENT_DARK});"><span style="display:inline-block;padding:11px 36px;border-radius:12px;background:linear-gradient({SURFACE},{SURFACE});"><span style="color:{ACCENT};font-size:14px;font-weight:800;letter-spacing:1px;">다운로드 · 새 탭</span></span></span></a>
</div>
```

### Table-Free Dual CTA Pair (`pattern-derived`)

```html
<div style="text-align:center;padding:12px 0;">
  <a href="{URL_A}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;"><span style="display:inline-block;width:42%;min-width:136px;margin:4px;padding:12px 8px;background:linear-gradient(135deg,{ACCENT},{ACCENT_DARK});border-radius:8px;text-align:center;"><span style="color:{CTA_TEXT};font-size:13px;font-weight:800;">본편 다운로드 · 새 탭</span></span></a>
  <a href="{URL_B}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;"><span style="display:inline-block;width:42%;min-width:136px;margin:4px;padding:11px 8px;border:1.5px solid {ACCENT};border-radius:8px;text-align:center;"><span style="color:{ACCENT};font-size:13px;font-weight:800;">동반 모듈 · 새 탭</span></span></a>
</div>
```

### Release Dock CTA (Filename Chip + Primary Button)

```html
<div style="margin:20px 0 0;padding:22px 18px;background:linear-gradient(180deg,{SURFACE},{BG});border:1px solid {BORDER};border-top:3px solid {ACCENT};text-align:center;">
  <div><span style="display:inline-block;padding:4px 11px;border:1px solid {BORDER};font-family:'Consolas','Monaco','Courier New',monospace;font-size:12px;color:{TEXT};">work-name.charx</span></div>
  <div style="margin-top:14px;"><a href="{URL}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;"><span style="display:inline-block;padding:12px 34px;background:linear-gradient(135deg,{ACCENT},{ACCENT_DARK});border-radius:8px;box-shadow:0 6px 16px rgba(0,0,0,0.22);"><span style="color:{CTA_TEXT};font-size:14px;font-weight:900;">다운로드 · 새 탭</span></span></a></div>
  <div style="font-size:12px;color:{META};margin-top:10px;">최신판 링크</div>
</div>
```

---

## 5. Image & Background-Image Staging

### 1-Step Upload Placeholder (`uikobo` `release:sync` Compatible)

```html
<div style="border:1.5px dashed rgba(49,120,223,0.6);border-radius:8px;padding:20px 16px;margin:0 0 28px;text-align:center;font-size:13.5px;font-weight:700;color:#3178df;">【이미지 01-showcase.png】</div>
```

### Pre-Filled Image Frames (`div` wrapper, never inside `td` or `display:table`)

Studio Window Chrome (for UI/tool screenshots):

```html
<div style="margin:16px 0;border:1px solid {BORDER};border-radius:8px;background:linear-gradient(180deg,{SURFACE},{BG});box-shadow:0 8px 20px rgba(0,0,0,0.18);">
  <div style="display:table;width:100%;padding:8px 12px;border-bottom:1px solid {BORDER};">
    <div style="display:table-cell;width:54px;vertical-align:middle;"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:linear-gradient(#e06c75,#e06c75);margin-right:5px;font-size:0;line-height:0;">&nbsp;</span><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:linear-gradient(#e5c07b,#e5c07b);margin-right:5px;font-size:0;line-height:0;">&nbsp;</span><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:linear-gradient(#98c379,#98c379);font-size:0;line-height:0;">&nbsp;</span></div>
    <div style="display:table-cell;vertical-align:middle;font-family:'Consolas','Monaco','Courier New',monospace;font-size:11px;font-weight:700;color:{META};">FIG.01 — 화면 설명</div>
  </div>
  <div style="padding:8px;text-align:center;font-size:0;line-height:0;"><img src="{IMG_URL}" alt="화면 설명" style="max-width:100%;border:0;"></div>
</div>
```

Museum Mat / 2× Retina Display-Width Wrapper (`viewer-pass`):

```html
<div style="margin:18px 0;padding:12px;border:1px solid {BORDER};border-radius:8px;">
  <div style="padding:0 2px 8px;font-size:12px;font-weight:700;color:{META};">&#9656; 화면 설명 한 줄</div>
  <div style="text-align:center;font-size:0;line-height:0;"><img src="{IMG_URL}" alt="화면 설명 한 줄" style="max-width:100%;border:0;"></div>
</div>

<span style="display:inline-block;width:390px;max-width:100%;vertical-align:bottom;font-size:0;line-height:0;"><img src="{IMG_URL}" alt="설명" style="max-width:100%;border:0;"></span>
```

### Mode C — Arca-Hosted Background-Image Staging (`verified` on `ac.arca.live`)

Keep the uploaded `<img src="{ARCA_IMG}" style="width: 0px; height: 0px;">` in the post. Repeat `border-radius` across outer wrapper, image block, and inner overlay.

Arch Hero + Overlapping Dome Card:

```html
<div style="max-width:860px;margin:0 auto;border-radius:430px 430px 0 0;background:linear-gradient(175deg,#34352a,#25261b);color:#ece6d8;">
  <div style="border-radius:430px 430px 0 0;background:url('{ARCA_IMG}') 50% 0% / cover no-repeat;">
    <div style="border-radius:430px 430px 0 0;padding:420px 16px 140px;text-align:center;background:linear-gradient(to top,rgba(30,31,22,0.97),rgba(30,31,22,0.72) 34%,rgba(30,31,22,0.05) 64%,rgba(30,31,22,0));">
      <div style="font-size:17px;letter-spacing:5px;color:#ece6d8;">HERO TITLE</div>
    </div>
  </div>
</div>
<div style="max-width:860px;margin:-100px auto 0;padding:46px 20px 24px;border-radius:50% 50% 0 0 / 100px 100px 0 0;background:linear-gradient(180deg,#3a3b2e,#2f3025);color:#ece6d8;">
  다음 섹션 내용 (히어로 하단 padding에 겹침 높이만큼 여유 확보)
</div>
```

Seamless Photo Band Edges (fading top & bottom into solid section color `#2f3025`):

```html
<div style="background:url('{ARCA_IMG}') 50% 50% / cover no-repeat;">
  <div style="background:linear-gradient(180deg,#2f3025 0px,rgba(47,48,37,0.75) 70px,rgba(47,48,37,0.1) 230px,rgba(37,38,27,0.05) 50%,rgba(37,38,27,0.25));">
    <div style="padding:70px 18px 0;color:#ece6d8;">Section content</div>
    <div style="height:150px;background:linear-gradient(180deg,rgba(47,48,37,0),rgba(47,48,37,0.8) 65%,#2f3025);font-size:0;line-height:0;">&nbsp;</div>
  </div>
</div>
```

---

## 6. Material, Shadow & Text-Effect Vocabulary

### Tactile Surface Recipes (Adapt Hues to the Work)

| Material | Starting CSS |
|---|---|
| **Cream paper** *(guard dark ink)* | `background:linear-gradient(170deg,#fffef8,#f4f0e2);border:1px solid #e0d6bd;box-shadow:0 9px 18px rgba(50,32,10,0.34);` |
| **Cork board** | `background:linear-gradient(135deg,#cba978,#a8854f);box-shadow:inset 0 0 110px rgba(90,60,25,0.35),inset 0 0 0 12px rgba(120,82,38,0.52);` |
| **Masking tape** *(gradient, dark-safe)* | `background:linear-gradient(rgba(230,215,170,0.72),rgba(230,215,170,0.72));border:1px dashed rgba(150,130,85,0.55);` |
| **Dark parchment** | `background:linear-gradient(170deg,#1a1408,#1e180e);border:1px solid #3a2a18;box-shadow:inset 0 0 30px rgba(20,10,0,0.5);` |
| **Terminal glass** | `background:linear-gradient(180deg,#0a0a0a,#0d120d);box-shadow:inset 0 0 40px rgba(0,20,0,0.5);` |
| **Velvet** | `background:linear-gradient(160deg,#1a0020,#0a0010);box-shadow:inset 0 0 50px rgba(80,0,60,0.32);` |
| **Metal plaque** | `background:linear-gradient(180deg,#3a3a3a,#1a1a1a);border:2px solid #666666;text-shadow:0 1px 0 #000000;` |
| **Glass-like panel** | `background:linear-gradient(165deg,rgba(255,255,255,0.09),rgba(255,255,255,0.03));border:1px solid rgba(255,255,255,0.18);box-shadow:0 4px 20px rgba(0,0,0,0.28);` |

### Layered `box-shadow` & `text-shadow` Moves (`verified` primitives)

- **Hard-offset print/zine**: `box-shadow:5px 5px 0 #161b2e;`
- **Soft layered paper**: `box-shadow:0 2px 8px rgba(0,0,0,0.28),0 8px 24px rgba(0,0,0,0.18);`
- **Carved inset**: `box-shadow:inset 0 2px 8px rgba(0,0,0,0.6),inset 0 -1px 4px rgba(255,255,255,0.06);`
- **Double ring aura**: `box-shadow:0 0 0 2px #ffffff,0 0 0 5px #e74c3c,0 0 20px rgba(231,76,60,0.4);`
- **Divine / neon / glitch / phosphor `text-shadow`**:
  - Divine: `text-shadow:0 0 12px #ffd700,0 0 30px rgba(255,215,0,0.4);`
  - Engraved: `text-shadow:0 1px 0 #000000,0 -1px 0 #333333;`
  - Glitch: `text-shadow:2px 0 #ff2a2a,-2px 0 #00e5ff;`
  - Phosphor: `text-shadow:0 0 6px currentColor;`

---

## 7. Expressive Graphic & Editorial Details

Pick only what serves the piece—every snippet is self-contained and ready to adapt.

- **First-syllable drop cap** (`viewer-pass`):
  ```html
  <div style="font-family:'Noto Serif KR','Nanum Myeongjo','Batang',serif;color:#2a1f14;background-color:rgba(0,0,0,0.004);"><span style="font-size:44px;line-height:1;font-weight:900;color:#b8473b;background-color:rgba(0,0,0,0.004);">첫</span><span style="font-size:20px;font-weight:800;color:#2a1f14;background-color:rgba(0,0,0,0.004);"> 번째 편지</span></div>
  ```
- **Overhang border tab** (negative `margin-top` inside a known background surface):
  ```html
  <div style="margin-top:12px;border:1px solid #f2a541;padding:0 18px 18px;">
    <div style="margin-top:-11px;"><span style="display:inline-block;padding:2px 10px;background:linear-gradient(180deg,#0b1020,#0b1020);color:#f2a541;font-size:12px;font-weight:800;letter-spacing:3px;">CHAPTER 02</span></div>
    <div style="font-size:15px;color:#d8deef;margin-top:10px;">프레임 테두리를 걸치고 앉은 라벨</div>
  </div>
  ```
- **Swallowtail ribbon end** (two `border` triangles adding up to label height `line-height + vertical padding`):
  ```html
  <span style="display:inline-block;padding:6px 12px 6px 16px;line-height:18px;font-size:12px;font-weight:900;letter-spacing:2px;background:linear-gradient(#b8473b,#b8473b);color:#fff6ea;vertical-align:top;">NEW LETTER</span><span style="display:inline-block;width:0;height:0;border-top:15px solid #b8473b;border-bottom:15px solid #b8473b;border-right:12px solid transparent;font-size:0;line-height:0;vertical-align:top;">&nbsp;</span>
  ```
- **Offset-shadow dots** (constellation, rivets, punch holes — reserve space with `margin-right`, decorative only):
  ```html
  <span style="display:inline-block;width:4px;height:4px;border-radius:50%;background:linear-gradient(#ffffff,#ffffff);box-shadow:16px -6px 0 #ffffff,32px 5px 0 rgba(255,255,255,0.7),50px -9px 0 #ffffff,68px 3px 0 rgba(255,255,255,0.6);margin:10px 72px 10px 0;font-size:0;line-height:0;">&nbsp;</span>
  ```
- **Layered radial light with fallback** (decorative only):
  ```html
  <div style="padding:36px 24px;background:linear-gradient(180deg,#0b1020,#121a36);background:radial-gradient(circle at 18% 0%,rgba(255,193,99,0.32),rgba(255,193,99,0) 55%),linear-gradient(180deg,#0b1020,#121a36);color:#ffffff;font-size:34px;font-weight:900;">빛이 스며드는 헤더</div>
  ```
- **Viewfinder / proof crop marks** (no `position:absolute`):
  ```html
  <div style="display:table;width:100%;">
    <div style="display:table-cell;width:20%;vertical-align:top;"><span style="display:inline-block;width:16px;height:16px;border-top:2px solid #17161b;border-left:2px solid #17161b;font-size:0;line-height:0;">&nbsp;</span></div>
    <div style="display:table-cell;width:60%;vertical-align:top;text-align:center;font-family:'Consolas','Monaco','Courier New',monospace;font-size:10px;letter-spacing:3px;color:#6a6658;background-color:rgba(0,0,0,0.004);">PROOF · SHEET 01</div>
    <div style="display:table-cell;width:20%;vertical-align:top;text-align:right;"><span style="display:inline-block;width:16px;height:16px;border-top:2px solid #17161b;border-right:2px solid #17161b;font-size:0;line-height:0;">&nbsp;</span></div>
  </div>
  ```
- **Single-div double-mat frame** (`inset box-shadow`):
  ```html
  <div style="padding:24px 20px;background:linear-gradient(170deg,#18131d,#231b2b);border:1px solid #d4af68;box-shadow:inset 0 0 0 5px #18131d,inset 0 0 0 6px rgba(212,175,104,0.65);text-align:center;color:#f8f1e1;">내용</div>
  ```
- **Square gradient `border-image` frame** (do not combine with `border-radius`):
  ```html
  <div style="border:3px solid {ACCENT};border-image:linear-gradient(45deg,{ACCENT},{ACCENT_DARK}) 1;padding:20px;color:inherit;">내용</div>
  ```
- **Marker highlighter underline** (Mode B light surface; guard dark text):
  ```html
  <span style="display:inline-block;padding:0 8px;background:linear-gradient(180deg,rgba(210,63,47,0) 60%,rgba(210,63,47,0.28) 60%,rgba(210,63,47,0.28) 92%,rgba(210,63,47,0) 92%);"><span style="font-size:30px;font-weight:900;color:#1d2740;background-color:rgba(0,0,0,0.004);">강조 제목</span></span>
  ```
- **Hard-stop color bar & hazard tape** (hazard tape uses `repeating-linear-gradient` with solid fallback; decorative only):
  ```html
  <div style="height:6px;background:linear-gradient(90deg,#11a3d0 0%,#11a3d0 25%,#d6246e 25%,#d6246e 50%,#f3d21b 50%,#f3d21b 75%,#17161b 75%,#17161b 100%);font-size:0;line-height:0;">&nbsp;</div>

  <div style="height:12px;background:linear-gradient(90deg,#f2c230,#f2c230);background:repeating-linear-gradient(45deg,#f2c230 0px,#f2c230 12px,#1a1a1a 12px,#1a1a1a 24px);font-size:0;line-height:0;">&nbsp;</div>
  ```
- **Dividers — ornament rule, gradient fade, hairline-flanked chapter**:
  ```html
  <div style="padding:18px 0;text-align:center;font-size:12px;letter-spacing:8px;color:{ACCENT};">&#9472;&#9472;&#9472; &#10022; &#9472;&#9472;&#9472;</div>

  <div style="height:2px;background:linear-gradient(90deg,rgba(0,0,0,0),{ACCENT},rgba(0,0,0,0));margin:22px 0;font-size:0;line-height:0;">&nbsp;</div>

  <div style="display:table;width:100%;margin:22px 0;">
    <div style="display:table-cell;vertical-align:middle;"><div style="height:1px;background:linear-gradient(90deg,rgba(0,0,0,0),{ACCENT});font-size:0;line-height:0;">&nbsp;</div></div>
    <div style="display:table-cell;width:120px;vertical-align:middle;text-align:center;font-family:'Consolas','Monaco','Courier New',monospace;font-size:11px;font-weight:800;letter-spacing:3px;color:{ACCENT};">CHAPTER 02</div>
    <div style="display:table-cell;vertical-align:middle;"><div style="height:1px;background:linear-gradient(90deg,{ACCENT},rgba(0,0,0,0));font-size:0;line-height:0;">&nbsp;</div></div>
  </div>
  ```
- **Code block (`<pre>` only, never `<code>`)** — optional 4-color syntax roles: keyword `#ff7b72`, string `#fbbf24`, identifier `{ACCENT}`, comment `#768390`:
  ```html
  <div style="background:linear-gradient(180deg,#121620,#0d1018);border:1px solid #2b3448;margin:16px 0;">
    <div style="padding:7px 12px;border-bottom:1px solid #2b3448;font-family:'Consolas','Monaco','Courier New',monospace;font-size:11px;color:#9aa8c7;">snippet.txt</div>
    <pre style="margin:0;padding:14px;background:linear-gradient(180deg,#121620,#0d1018);color:#e6ecf8;font-family:'Consolas','Monaco','Courier New',monospace;font-size:12px;line-height:1.75;border:0;">code line here</pre>
  </div>
  ```
- **Metric delta + bar gauge & Ruby furigana**:
  ```html
  <div style="padding:14px 16px;border:1px solid {BORDER};border-top:2px solid {ACCENT};">
    <div style="display:table;width:100%;">
      <div style="display:table-cell;vertical-align:bottom;"><strong style="font-size:24px;color:inherit;">132KB</strong> <span style="font-size:12px;color:{META};">이전 824KB</span></div>
      <div style="display:table-cell;width:64px;vertical-align:bottom;text-align:right;"><span style="display:inline-block;padding:2px 7px;border:1px solid {ACCENT};border-radius:4px;font-size:11px;font-weight:800;color:{ACCENT};">-84%</span></div>
    </div>
    <div style="padding:1px;margin-top:10px;border:1px solid {BORDER};border-radius:4px;font-size:0;line-height:0;"><div style="width:16%;height:6px;background:linear-gradient(90deg,{ACCENT},{ACCENT_DARK});border-radius:3px;font-size:0;line-height:0;">&nbsp;</div></div>
  </div>

  <ruby>東<rt>ひがし</rt></ruby><ruby>京<rt>きょう</rt></ruby>
  ```
