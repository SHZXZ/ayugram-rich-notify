# AGENTS.md — AI Agent Integration Playbook for `ayugram-rich-notify`

This repository implements the **A + B Hybrid Telegram Notification Architecture** designed for **AyuGram Desktop (`>= v7.0.1`) / Telegram Bot API 10.1–10.5** with zero-failure automatic fallback to standard Telegram clients.

If a user gives you this repository and asks you to upgrade their existing notifications, alerts, cron digests, or bots, follow this playbook step by step.

---

## 1. Core Architecture (Plan A + Plan B)

Why users switch away from `<pre>` ASCII tables and `sendPhoto` captions:
- `<pre>` monospace blocks misalign in Telegram whenever CJK characters (`~1.67x` ASCII width) or Emojis (`~2.2x` width) appear alongside numbers.
- `sendPhoto` captions are capped at `1,024` characters and often split logs across multiple noisy bubbles.
- Headless Chromium / Playwright screenshotters consume `400–800 MB RAM` and slow down lightweight timers/containers.

How **A + B Fusion** solves all three in **one message bubble**:
1. **Plan A (`tg_card_renderer.py`)**: Uses Pillow (`~15 MB` peak RAM, `~300 ms`) to render a high-DPI `1280px` 2x Retina Midnight-Slate PNG dashboard (`kpis`, `bar_table`, `status_table`, `kv_grid`) or framed camera/chart alert card (`render_vision_card`).
2. **Plan B (`tg_notify.py`)**: Sends Bot API 10.5 `sendRichMessage` in `RICH_HTML` mode (`31,500` char limit per message), embedding the Plan A card directly inside the bubble via `<img src="tg://photo?id=card"/>` + `attach://card`, followed by native searchable `<table bordered striped compact>` and collapsible `<details><summary>` drawers.
3. **Zero-Drop 3-Tier Degradation**:
   - **Tier 1**: `sendRichMessage` multipart single bubble (`card` + Rich HTML/Markdown)
   - **Tier 2** (if multipart `sendRichMessage` returns `4xx`/error): `sendPhoto` + `sendRichMessage` (text JSON)
   - **Tier 3** (if `sendRichMessage` text returns `400` / `telegram_rejected`): strips HTML tags cleanly with `strip_html_fallback()` and sends via classic `sendMessage` in `4,000`-char chunks.

---

## 2. Standard Deployment Layout

When installing into a user's Linux/macOS/container environment:
1. Copy `tg_notify.py` -> `~/.local/bin/tg-notify` (or `tg-notify.py`), `chmod +x`.
2. Copy `tg_card_renderer.py` -> `~/.local/lib/tg_card_renderer.py` (or keep alongside `tg_notify.py`), `chmod +x`.
3. Install `Pillow>=10.0.0` (either system `python3-pil` or virtualenv `pip install -r requirements.txt`).
4. Create `~/.config/telegram-notify.env` from `telegram-notify.env.example` and enforce **`chmod 600`**:
   ```env
   TELEGRAM_BOT_TOKEN=<bot-token>
   TELEGRAM_CHAT_ID=<target-chat-id>
   TELEGRAM_PROXY=
   TG_PARSE_MODE=RICH_HTML
   ```
5. Verify non-destructively (does NOT send a message):
   ```bash
   python3 tg_notify.py --env-file ~/.config/telegram-notify.env --check --json
   ```

---

## 3. Strictly Allowed `RICH_HTML` Subset (Bot API 10.5)

**IMPORTANT**: Escape every dynamic string inside HTML cells with `html.escape(str(val))`! Unescaped `<`, `>`, or `&` causes `http_400`.

### Allowed Tags & Attributes
- Block / inline text: `<h3>`, `<h4>`, `<p>`, `<b>`, `<strong>`, `<i>`, `<em>`, `<u>`, `<s>`, `<code>`, `<pre>`, `<blockquote>`, `<ul>`, `<li>`, `<hr>`, `<br>`, `<a href="https://...">`, `<footer>`
- Embedded image (top of bubble): `<img src="tg://photo?id=card"/>` (Note: `tg_notify.py --file card.png --rich-html` auto-prepends this if you omit it!)
- Native Rich tables:
  ```html
  <table bordered striped compact>
    <thead>
      <tr>
        <th align="left">Metric</th>
        <th align="center">Status</th>
        <th align="right">Value</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>CPU Load</td>
        <td align="center"><b>OK</b></td>
        <td align="right">24.6%</td>
      </tr>
    </tbody>
  </table>
  ```
- Collapsible drawers (works both above or wrapping inner `<table bordered striped compact>` / `<ul>`):
  ```html
  <details>
    <summary>Click to expand diagnostics (24h)</summary>
    <table bordered striped compact>...</table>
  </details>
  ```
  Use `<details open>` if you want the drawer expanded initially on open.

### Forbidden Markup (Do NOT Emit)
- **Never** use `<div>`, `<span>`, `<h1>`–`<h2>` unless tested, `style="..."`, `class="..."`, `id="..."`, `<svg>`, or `<script>`.
- **Never** put giant `<pre>` ASCII art tables inside `RICH_HTML` when a native `<table>` + Pillow 2x card is appropriate.

---

## 4. `tg_card_renderer.py` JSON Spec Reference

### A. Dashboard Card (`render_card(spec, out_path)`)
```json
{
  "theme": "good | info | warn | bad | purple",
  "title": "Main Header Title",
  "subtitle": "Host · Timestamp · Environment",
  "badge": {"text": "ALL HEALTHY", "tone": "good"},
  "kpis": [
    {"label": "Metric A", "value": "99.8%", "note": "Delta note", "tone": "good"}
  ],
  "sections": [
    {
      "kind": "bar_table",
      "title": "Section Title",
      "meta": "Right-aligned subtitle",
      "tone": "info",
      "columns": ["Name", "Value", "Usage", "Note"],
      "rows": [
        {"label": "/nvme", "value": "412 GB", "ratio": 0.41, "pct": "41.2%", "note": "Healthy", "tone": "good"}
      ]
    },
    {
      "kind": "status_table",
      "title": "Services",
      "tone": "good",
      "columns": ["Service", "State", "Latency", "Detail"],
      "rows": [
        {"name": "caddy", "status": "ACTIVE", "meta": "12 ms", "detail": "HTTP/3 OK", "tone": "good"}
      ]
    },
    {
      "kind": "kv_grid",
      "title": "Summary Flags",
      "tone": "info",
      "rows": [
        {"key": "Backup", "value": "Verified", "tone": "good"},
        {"key": "Security", "value": "0 Alerts", "tone": "info"}
      ]
    }
  ],
  "footer_left": "Host metadata",
  "footer_right": "2x Retina · PNG"
}
```
Limits to keep the visual card crisp on mobile & desktop:
- Max `4` items in `kpis`.
- Recommended `3–6` rows per section; overflow detail rows belong in the Rich HTML `<details>` drawer below the image!

### B. Framed Vision / Chart Alert Banner (`render_vision_card(spec, image_input, out_path)`)
Use when pushing a camera frame, chart screenshot, or diagnostic snapshot with headline telemetry:
```python
from tg_card_renderer import render_vision_card
from tg_notify import notify

render_vision_card(
    {
        "theme": "bad",
        "title": "Perimeter Alert",
        "subtitle": "CAM-01 · 2026-12-07 02:14:08",
        "badge": {"text": "HIGH RISK", "tone": "bad"},
        "summary": "Unusual motion persisted 18s at north gate; all other channels normal.",
        "footer_left": "Vision Triage · 2x Frame",
    },
    snapshot_bytes,
    "/tmp/alert_banner.jpg",
    max_jpeg_kb=420,
)
notify(rich_html_body, file_path="/tmp/alert_banner.jpg", parse_mode="RICH_HTML")
```

---

## 5. Font & Container Troubleshooting

In slim Debian/Ubuntu/Alpine containers where Noto Sans CJK is missing:
- Debian/Ubuntu: `sudo apt-get install -y fonts-noto-cjk`
- Or pass explicit paths via environment variables:
  `TG_CARD_FONT_BOLD`, `TG_CARD_FONT_REGULAR`, `TG_CARD_FONT_MONO`.

Note on **non-AyuGram / official Telegram clients**:
Official Telegram servers may accept or reject `sendRichMessage` depending on client/API bridge capabilities; `tg_notify.py` handles this safely:
- Always keep the `<table bordered striped compact>` concise and valid HTML so `strip_html_fallback()` renders legible `col1 | col2 | col3` rows on Tier-3 fallback!
- Never drop an alert just because a visual upgrade fails: Tier-2 (`sendPhoto`) and Tier-3 (`sendMessage`) ensure every alert reaches the user.

---

## 6. Agent Audit Checklist Before Finishing User Integration

1. Read existing user notification code first (cron scripts, Python jobs, systemd services).
2. Confirm no secrets, bot tokens, or private IPs are hardcoded in scripts (load from `~/.config/telegram-notify.env` `0600`).
3. Verify offline rendering cleanly produces PNG/JPEG without `□` missing glyphs.
4. Send **one** test message only if the user explicitly asks to verify live delivery; otherwise test offline with `--help`, `--check`, or unit tests (`python3 -m unittest`).
