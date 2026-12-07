---
name: ayugram-rich-notify
description: Upgrade Telegram notifications, monitoring reports, cron digests, and security alerts to single-bubble A+B Fusion using Pillow 2x Retina dashboard cards (tg_card_renderer.py) + Telegram Bot API 10.5 sendRichMessage native tables and collapsible drawers (tg_notify.py), with automatic 3-tier fallback for non-AyuGram clients.
---

# AyuGram / Telegram Bot API 10.5 A+B Rich Notify Skill

Use this skill whenever upgrading plain-text, `<pre>` ASCII table, or multi-message Telegram alerts into a crisp **single-bubble rich notification**.

## When to Activate
- User complains about misaligned CJK/Emoji `<pre>` tables in Telegram.
- User wants metrics cards + searchable/foldable tables inside **one** Telegram bubble (AyuGram Desktop `>= v7.0.1` / Bot API 10.1–10.5 `sendRichMessage`).
- User wants lightweight visual alerts without running Chromium/Playwright (`~15 MB` RAM via Pillow).

## Step-by-Step Procedure

1. **Inspect existing delivery path**:
   - Identify whether notifications currently use `curl`, `requests`, `python-telegram-bot`, or shell scripts.
   - Preserve existing throttling/cooldown/trigger logic so no critical warning gets muted.

2. **Install / vendor core modules**:
   - Ensure `Pillow>=10.0.0` is installed (`python3 -c "import PIL"`).
   - Ensure CJK fonts exist (`fonts-noto-cjk` on Debian/Ubuntu, `PingFang.ttc` on macOS, `msyh.ttc` on Windows, or configure `TG_CARD_FONT_*`).
   - Place `tg_notify.py` and `tg_card_renderer.py` alongside the script (or install into `~/.local/bin` & `~/.local/lib`).
   - Store `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, and optional `TELEGRAM_PROXY` in `chmod 600 ~/.config/telegram-notify.env`.

3. **Design the A + B payload**:
   - **Plan A (Top Visual Card)**:
     - For numeric/status dashboards -> build JSON spec (`theme`, `title`, `subtitle`, `badge`, max `4` `kpis`, `sections` of `bar_table` / `status_table` / `kv_grid`) and render with `render_card(spec, out_png)`.
     - For camera snapshots / screenshots -> frame with `render_vision_card(spec, img_input, out_path)`.
   - **Plan B (Bottom Native Rich HTML)**:
     - Keep short `<h3>` title + 1-line `<p>` summary.
     - Use `<table bordered striped compact>` with `<thead>`/`<tbody>` and `<th align="...">`. Always escape cell content with `html.escape()`.
     - Put verbose diagnostics/logs inside `<details><summary>...</summary>...</details>`.
     - Never emit `<div>`, `<span>`, `style=`, or `class=`.

4. **Send with 3-tier fallback safety**:
   ```python
   from tg_card_renderer import render_card
   from tg_notify import notify

   render_card(spec, "/tmp/card_2x.png")
   notify(rich_html, file_path="/tmp/card_2x.png", parse_mode="RICH_HTML")
   ```
   Or via CLI:
   ```bash
   python3 tg_notify.py --file /tmp/card_2x.png --rich-html < report.rich.html
   ```

5. **Verify**:
   - Run `python3 -m unittest discover -s tests -v` in this repo for offline validation.
   - Run `python3 tg_notify.py --check --json` to verify bot auth & proxy without spamming chat.
   - Check generated PNGs visually or verify non-zero file size & expected `1280px` width.
