#!/usr/bin/env python3
"""Universal lightweight 2x Retina Midnight-Slate dashboard & vision banner renderer (Pillow-only, ~15 MB RAM).

Zero Chromium, zero Playwright, zero Node runtime required. Renders crisp 1280px 2x Retina
PNG/JPEG cards from a declarative JSON spec or wraps arbitrary camera/chart snapshots in a framed banner.

Supports both Python import (`render_card`, `render_vision_card`) and CLI:
  cat spec.json | tg_card_renderer.py -o card.png
  tg_card_renderer.py -i alert.json --image snapshot.jpg -o alert_banner.jpg
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES_BOLD = (
    # Linux Noto Sans CJK / WenQuanYi / DejaVu
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 2),
    ("/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc", 2),
    ("/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc", 2),
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0),
    # macOS PingFang / Hiragino / Arial Unicode
    ("/System/Library/Fonts/PingFang.ttc", 1),
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", 1),
    ("/Library/Fonts/Arial Unicode.ttf", 0),
    # Windows Microsoft YaHei Bold / SimHei
    ("C:/Windows/Fonts/msyhbd.ttc", 0),
    ("C:/Windows/Fonts/simhei.ttf", 0),
    # ASCII Fallback
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 0),
)

FONT_CANDIDATES_REG = (
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 2),
    ("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc", 2),
    ("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc", 2),
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0),
    ("/System/Library/Fonts/PingFang.ttc", 0),
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
    ("/Library/Fonts/Arial Unicode.ttf", 0),
    ("C:/Windows/Fonts/msyh.ttc", 0),
    ("C:/Windows/Fonts/simhei.ttf", 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0),
)

FONT_CANDIDATES_MONO_BOLD = (
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 7),
    ("/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc", 7),
    ("/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc", 7),
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 1),
    ("/System/Library/Fonts/Menlo.ttc", 1),
    ("/System/Library/Fonts/SFNSMono.ttf", 0),
    ("C:/Windows/Fonts/consolab.ttf", 0),
    ("C:/Windows/Fonts/msyhbd.ttc", 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 0),
)

FONT_CANDIDATES_MONO_REG = (
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 7),
    ("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc", 7),
    ("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc", 7),
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 1),
    ("/System/Library/Fonts/Menlo.ttc", 0),
    ("/System/Library/Fonts/SFNSMono.ttf", 0),
    ("C:/Windows/Fonts/consola.ttf", 0),
    ("C:/Windows/Fonts/msyh.ttc", 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 0),
)

# Midnight-Slate telemetry palette
BG_OUTER = "#090E1A"
BG_CARD = "#111827"
BG_SUB = "#162033"
BG_ROW_ALT = "#151F32"
BG_TH = "#1B2840"
BORDER = "#24324A"
BORDER_SOFT = "#1E293B"
FRAME_BORDER = "#334155"
TXT_PRI = "#F8FAFC"
TXT_SEC = "#94A3B8"
TXT_MUTE = "#64748B"

TONE_COLORS = {
    "good": "#10B981",
    "info": "#38BDF8",
    "warn": "#F59E0B",
    "bad": "#F43F5E",
    "purple": "#A78BFA",
    "neutral": "#94A3B8",
}

TONE_TEXT = {
    "good": "#34D399",
    "info": "#38BDF8",
    "warn": "#FBBF24",
    "bad": "#FB7185",
    "purple": "#C4B5FD",
    "neutral": "#94A3B8",
}

PILL_STYLES = {
    "good": ("#064E3B", "#059669", "#34D399", "#10B981"),
    "warn": ("#451A03", "#D97706", "#FBBF24", "#F59E0B"),
    "bad": ("#4C0519", "#E11D48", "#FB7185", "#F43F5E"),
    "info": ("#0C4A6E", "#0284C7", "#38BDF8", "#0EA5E9"),
    "purple": ("#2E1065", "#7C3AED", "#C4B5FD", "#A78BFA"),
    "neutral": ("#1E293B", "#475569", "#CBD5E1", "#94A3B8"),
}

ACCENT_GRADIENTS = {
    "good": ((16, 185, 129), (56, 189, 248), (129, 140, 248)),
    "info": ((56, 189, 248), (99, 102, 241), (168, 85, 247)),
    "warn": ((245, 158, 11), (249, 115, 22), (234, 179, 8)),
    "bad": ((244, 63, 94), (249, 115, 22), (251, 113, 133)),
    "purple": ((167, 139, 250), (192, 132, 252), (56, 189, 248)),
}


def _pick_font(
    candidates: tuple[tuple[str, int], ...],
    size: int,
    env_key: str | None = None,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if env_key:
        override = os.environ.get(env_key, "").strip()
        if override and Path(override).is_file():
            try:
                return ImageFont.truetype(override, size=size)
            except Exception:
                pass
    for path, idx in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size)
                except Exception:
                    continue
    return ImageFont.load_default()


def _text_w(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont | ImageFont.ImageFont) -> int:
    if not text:
        return 0
    b = draw.textbbox((0, 0), text, font=fnt)
    return int(b[2] - b[0])


def _truncate(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont | ImageFont.ImageFont, max_w: int) -> str:
    s = str(text or "")
    if max_w <= 20 or _text_w(draw, s, fnt) <= max_w:
        return s
    ell = "…"
    lo, hi = 0, len(s)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if _text_w(draw, s[:mid] + ell, fnt) <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return (s[:lo] + ell) if lo > 0 else ell


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    fnt: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_w: int,
    max_lines: int = 3,
) -> list[str]:
    raw = str(text or "").strip()
    if not raw:
        return []
    lines: list[str] = []
    cur = ""
    for ch in raw:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            if len(lines) >= max_lines:
                break
            continue
        trial = cur + ch
        if cur and _text_w(draw, trial, fnt) > max_w:
            lines.append(cur)
            cur = ch
            if len(lines) >= max_lines:
                break
        else:
            cur = trial
    if len(lines) < max_lines and cur:
        lines.append(cur)
    elif len(lines) == max_lines and cur:
        lines[-1] = _truncate(draw, lines[-1] + "…", fnt, max_w)
    return lines[:max_lines]


def _draw_text_aligned(
    draw: ImageDraw.ImageDraw,
    x: int,
    y_center: int,
    text: str,
    fnt: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: str,
    align: str = "left",
    max_w: int | None = None,
) -> None:
    s = _truncate(draw, text, fnt, max_w) if max_w else str(text or "")
    bbox = draw.textbbox((0, 0), s, font=fnt)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    if align == "right":
        tx = x - tw
    elif align == "center":
        tx = x - tw // 2
    else:
        tx = x
    ty = y_center - th // 2 - bbox[1]
    draw.text((tx, ty), s, font=fnt, fill=fill)


def _draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    fnt: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    tone: str,
    pad_x: int = 14,
    pad_y: int = 6,
    center_x: int | None = None,
    right_x: int | None = None,
) -> tuple[int, int]:
    bg, bd, fg, dot = PILL_STYLES.get(tone, PILL_STYLES["neutral"])
    s = str(text or "")
    bbox = draw.textbbox((0, 0), s, font=fnt)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    dot_space = 18
    w = int(tw + pad_x * 2 + dot_space)
    h = int(th + pad_y * 2 + 2)
    if center_x is not None:
        x = center_x - w // 2
    elif right_x is not None:
        x = right_x - w
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=bg, outline=bd, width=2)
    cy = y + h // 2
    tx = x + pad_x
    draw.ellipse([tx, cy - 5, tx + 10, cy + 5], fill=dot)
    tx += dot_space
    ty = y + (h - th) // 2 - bbox[1]
    draw.text((tx, ty), s, font=fnt, fill=fg)
    return w, h


def _draw_gradient_bar(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, tone: str) -> None:
    c1, c2, c3 = ACCENT_GRADIENTS.get(tone, ACCENT_GRADIENTS["good"])
    span = max(1, x1 - x0)
    for dx in range(span):
        t = dx / max(1, span - 1)
        if t < 0.5:
            u = t * 2
            rgb = tuple(int(c1[i] + (c2[i] - c1[i]) * u) for i in range(3))
        else:
            u = (t - 0.5) * 2
            rgb = tuple(int(c2[i] + (c3[i] - c2[i]) * u) for i in range(3))
        draw.line([(x0 + dx, y0), (x0 + dx, y1)], fill=rgb)


def _draw_table_frame_top(draw: ImageDraw.ImageDraw, L: int, y: int, R: int, th_h: int) -> None:
    draw.rounded_rectangle([L + 2, y + 2, R - 2, y + th_h], radius=12, fill=BG_TH)
    draw.rectangle([L + 2, y + th_h - 12, R - 2, y + th_h], fill=BG_TH)
    draw.line([(L + 2, y + th_h), (R - 2, y + th_h)], fill=BORDER, width=2)


def _draw_row_bg(draw: ImageDraw.ImageDraw, L: int, ry: int, R: int, row_h: int, idx: int, total: int) -> None:
    if idx % 2 == 1:
        if idx == total - 1:
            draw.rounded_rectangle([L + 2, ry, R - 2, ry + row_h - 2], radius=12, fill=BG_ROW_ALT)
            draw.rectangle([L + 2, ry, R - 2, ry + 14], fill=BG_ROW_ALT)
        else:
            draw.rectangle([L + 2, ry, R - 2, ry + row_h], fill=BG_ROW_ALT)
    if idx > 0:
        draw.line([(L + 2, ry), (R - 2, ry)], fill=BORDER_SOFT, width=1)


def _draw_header_block(
    draw: ImageDraw.ImageDraw,
    spec: dict[str, Any],
    *,
    L: int,
    R: int,
    IW: int,
    y: int,
    theme: str,
    f_title: Any,
    f_sub: Any,
    f_pill: Any,
) -> None:
    badge = spec.get("badge")
    badge_w = 0
    if isinstance(badge, dict) and badge.get("text"):
        bw, _ = _draw_pill(
            draw,
            0,
            y + 8,
            str(badge["text"]),
            f_pill,
            str(badge.get("tone") or theme),
            pad_x=16,
            pad_y=8,
            right_x=R,
        )
        badge_w = bw + 20
    title_max_w = IW - badge_w
    title_text = _truncate(draw, str(spec.get("title") or "Report"), f_title, title_max_w)
    draw.text((L, y), title_text, font=f_title, fill=TXT_PRI)
    sub_text = _truncate(draw, str(spec.get("subtitle") or ""), f_sub, IW)
    if sub_text:
        draw.text((L, y + 52), sub_text, font=f_sub, fill=TXT_SEC)


def _draw_footer_block(
    draw: ImageDraw.ImageDraw,
    spec: dict[str, Any],
    *,
    L: int,
    R: int,
    IW: int,
    y: int,
    default_right: str,
    f_footer: Any,
    f_mono_reg: Any,
) -> None:
    draw.line([(L, y), (R, y)], fill=BORDER, width=1)
    _draw_text_aligned(
        draw,
        L,
        y + 34,
        str(spec.get("footer_left") or "Telegram 2x Retina Dashboard"),
        f_footer,
        TXT_MUTE,
        "left",
        max_w=IW - 260,
    )
    _draw_text_aligned(
        draw,
        R,
        y + 34,
        str(spec.get("footer_right") or default_right),
        f_mono_reg,
        "#38BDF8",
        "right",
        max_w=260,
    )


def render_card(spec: dict[str, Any], out_path: str | Path) -> Path:
    """Render a declarative dashboard card JSON spec into a 1280px 2x Retina PNG."""
    out = Path(out_path)

    W = 1280
    M = 40
    PAD = 40
    L = M + PAD
    R = W - M - PAD
    IW = R - L  # 1120px

    f_title = _pick_font(FONT_CANDIDATES_BOLD, 38, "TG_CARD_FONT_BOLD")
    f_sub = _pick_font(FONT_CANDIDATES_REG, 21, "TG_CARD_FONT_REGULAR")
    f_sec = _pick_font(FONT_CANDIDATES_BOLD, 25, "TG_CARD_FONT_BOLD")
    f_sec_meta = _pick_font(FONT_CANDIDATES_REG, 18, "TG_CARD_FONT_REGULAR")
    f_kpi_lbl = _pick_font(FONT_CANDIDATES_REG, 20, "TG_CARD_FONT_REGULAR")
    f_kpi_val = _pick_font(FONT_CANDIDATES_MONO_BOLD, 40, "TG_CARD_FONT_MONO")
    f_kpi_val_sm = _pick_font(FONT_CANDIDATES_MONO_BOLD, 32, "TG_CARD_FONT_MONO")
    f_kpi_note = _pick_font(FONT_CANDIDATES_REG, 18, "TG_CARD_FONT_REGULAR")
    f_th = _pick_font(FONT_CANDIDATES_BOLD, 20, "TG_CARD_FONT_BOLD")
    f_td = _pick_font(FONT_CANDIDATES_REG, 21, "TG_CARD_FONT_REGULAR")
    f_td_bold = _pick_font(FONT_CANDIDATES_BOLD, 21, "TG_CARD_FONT_BOLD")
    f_mono = _pick_font(FONT_CANDIDATES_MONO_BOLD, 20, "TG_CARD_FONT_MONO")
    f_mono_reg = _pick_font(FONT_CANDIDATES_MONO_REG, 20, "TG_CARD_FONT_MONO")
    f_pill = _pick_font(FONT_CANDIDATES_BOLD, 18, "TG_CARD_FONT_BOLD")
    f_footer = _pick_font(FONT_CANDIDATES_REG, 18, "TG_CARD_FONT_REGULAR")

    theme = str(spec.get("theme") or "good")
    kpis: list[dict[str, Any]] = list(spec.get("kpis") or [])
    sections: list[dict[str, Any]] = list(spec.get("sections") or [])

    header_h = 110
    kpi_h = 148 if kpis else 0
    sec_title_h = 54
    th_h = 52
    row_h = 60
    footer_h = 72

    total_h = M + 8 + header_h + 22
    if kpis:
        total_h += kpi_h + 34
    for sec in sections:
        rows = sec.get("rows") or []
        kind = sec.get("kind") or "status_table"
        total_h += sec_title_h
        if kind in ("bar_table", "status_table"):
            total_h += th_h + max(1, len(rows)) * row_h + 34
        elif kind == "kv_grid":
            n_rows = (len(rows) + 1) // 2
            total_h += max(1, n_rows) * 58 + 20 + 34
    total_h += footer_h + M

    img = Image.new("RGB", (W, total_h), BG_OUTER)
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([M, M, W - M, total_h - M], radius=26, fill=BG_CARD, outline=BORDER, width=2)
    _draw_gradient_bar(draw, M + 26, M + 2, W - M - 26, M + 8, theme)

    _draw_header_block(
        draw,
        spec,
        L=L,
        R=R,
        IW=IW,
        y=M + 32,
        theme=theme,
        f_title=f_title,
        f_sub=f_sub,
        f_pill=f_pill,
    )

    y = M + 8 + header_h + 22

    if kpis:
        n_kpi = min(4, len(kpis))
        gap = 20
        kw = (IW - gap * (n_kpi - 1)) // n_kpi
        for i, kpi in enumerate(kpis[:n_kpi]):
            kx = L + i * (kw + gap)
            ktone = str(kpi.get("tone") or "info")
            accent = TONE_TEXT.get(ktone, TONE_TEXT["info"])
            draw.rounded_rectangle([kx, y, kx + kw, y + kpi_h], radius=16, fill=BG_SUB, outline=BORDER, width=2)
            draw.rounded_rectangle([kx + 16, y + 20, kx + 22, y + 48], radius=3, fill=TONE_COLORS.get(ktone, "#38BDF8"))
            draw.text(
                (kx + 34, y + 20),
                _truncate(draw, str(kpi.get("label") or ""), f_kpi_lbl, kw - 48),
                font=f_kpi_lbl,
                fill=TXT_SEC,
            )
            val_str = str(kpi.get("value") or "")
            vf = f_kpi_val if _text_w(draw, val_str, f_kpi_val) <= kw - 36 else f_kpi_val_sm
            draw.text((kx + 20, y + 56), _truncate(draw, val_str, vf, kw - 36), font=vf, fill=TXT_PRI)
            draw.text(
                (kx + 20, y + 110),
                _truncate(draw, str(kpi.get("note") or ""), f_kpi_note, kw - 36),
                font=f_kpi_note,
                fill=accent,
            )
        y += kpi_h + 34

    for sec in sections:
        kind = sec.get("kind") or "status_table"
        sec_tone = str(sec.get("tone") or "info")
        sec_color = TONE_COLORS.get(sec_tone, "#38BDF8")
        rows = list(sec.get("rows") or [])

        draw.rounded_rectangle([L, y + 6, L + 8, y + 32], radius=4, fill=sec_color)
        draw.text((L + 20, y), _truncate(draw, str(sec.get("title") or ""), f_sec, IW - 280), font=f_sec, fill=TXT_PRI)
        if sec.get("meta"):
            _draw_text_aligned(draw, R, y + 18, str(sec["meta"]), f_sec_meta, TXT_MUTE, "right", max_w=320)
        y += sec_title_h

        if kind == "bar_table":
            cols = sec.get("columns") or ["Item", "Value", "Share", "Note"]
            table_h = th_h + max(1, len(rows)) * row_h
            tbox = [L, y, R, y + table_h]
            draw.rounded_rectangle(tbox, radius=14, fill=BG_CARD, outline=BORDER, width=2)
            _draw_table_frame_top(draw, L, y, R, th_h)

            c_x = [L + 24, L + 315, L + 352, L + 628]
            th_cy = y + th_h // 2
            _draw_text_aligned(draw, c_x[0], th_cy, str(cols[0]), f_th, TXT_SEC, "left")
            _draw_text_aligned(draw, c_x[1], th_cy, str(cols[1]), f_th, TXT_SEC, "right")
            _draw_text_aligned(draw, c_x[2], th_cy, str(cols[2]), f_th, TXT_SEC, "left")
            _draw_text_aligned(draw, c_x[3], th_cy, str(cols[3]), f_th, TXT_SEC, "left")

            ry = y + th_h
            if not rows:
                _draw_text_aligned(draw, L + IW // 2, ry + row_h // 2, "No records", f_td, TXT_MUTE, "center")
            for idx, r in enumerate(rows):
                _draw_row_bg(draw, L, ry, R, row_h, idx, len(rows))
                cy = ry + row_h // 2
                rtone = str(r.get("tone") or "info")
                rcol = TONE_COLORS.get(rtone, "#38BDF8")
                draw.ellipse([c_x[0], cy - 6, c_x[0] + 12, cy + 6], fill=rcol)
                _draw_text_aligned(draw, c_x[0] + 24, cy, str(r.get("label") or ""), f_td_bold, TXT_PRI, "left", max_w=175)
                _draw_text_aligned(draw, c_x[1], cy, str(r.get("value") or ""), f_mono, TXT_PRI, "right", max_w=135)
                ratio = max(0.0, min(1.0, float(r.get("ratio") or 0.0)))
                bx0, bx1 = c_x[2], c_x[2] + 165
                draw.rounded_rectangle([bx0, cy - 7, bx1, cy + 7], radius=7, fill=BORDER_SOFT)
                if ratio > 0:
                    fw = max(14, int((bx1 - bx0) * ratio))
                    draw.rounded_rectangle([bx0, cy - 7, bx0 + fw, cy + 7], radius=7, fill=rcol)
                _draw_text_aligned(draw, bx1 + 84, cy, str(r.get("pct") or ""), f_mono_reg, TXT_SEC, "right", max_w=82)
                _draw_text_aligned(draw, c_x[3], cy, str(r.get("note") or ""), f_td, TXT_SEC, "left", max_w=R - c_x[3] - 16)
                ry += row_h
            draw.rounded_rectangle(tbox, radius=14, outline=BORDER, width=2)
            y += table_h + 34

        elif kind == "status_table":
            cols = sec.get("columns") or ["Component", "Status", "Metric", "Detail"]
            table_h = th_h + max(1, len(rows)) * row_h
            tbox = [L, y, R, y + table_h]
            draw.rounded_rectangle(tbox, radius=14, fill=BG_CARD, outline=BORDER, width=2)
            _draw_table_frame_top(draw, L, y, R, th_h)

            c_x = [L + 24, L + 340, L + 520, L + 640]
            th_cy = y + th_h // 2
            _draw_text_aligned(draw, c_x[0], th_cy, str(cols[0]), f_th, TXT_SEC, "left")
            _draw_text_aligned(draw, c_x[1], th_cy, str(cols[1]), f_th, TXT_SEC, "center")
            _draw_text_aligned(draw, c_x[2], th_cy, str(cols[2]), f_th, TXT_SEC, "center")
            _draw_text_aligned(draw, c_x[3], th_cy, str(cols[3]), f_th, TXT_SEC, "left")

            ry = y + th_h
            if not rows:
                _draw_text_aligned(draw, L + IW // 2, ry + row_h // 2, "No records", f_td, TXT_MUTE, "center")
            for idx, r in enumerate(rows):
                _draw_row_bg(draw, L, ry, R, row_h, idx, len(rows))
                cy = ry + row_h // 2
                rtone = str(r.get("tone") or "neutral")
                _draw_text_aligned(draw, c_x[0], cy, str(r.get("name") or ""), f_td_bold, TXT_PRI, "left", max_w=236)
                _draw_pill(draw, 0, cy - 18, str(r.get("status") or ""), f_pill, rtone, pad_x=14, pad_y=6, center_x=c_x[1])
                meta_col = TONE_TEXT.get(rtone, TXT_SEC) if rtone in ("good", "info", "bad") else TXT_SEC
                _draw_text_aligned(draw, c_x[2], cy, str(r.get("meta") or "—"), f_mono_reg, meta_col, "center", max_w=175)
                _draw_text_aligned(draw, c_x[3], cy, str(r.get("detail") or ""), f_td, TXT_SEC, "left", max_w=R - c_x[3] - 20)
                ry += row_h
            draw.rounded_rectangle(tbox, radius=14, outline=BORDER, width=2)
            y += table_h + 34

        elif kind == "kv_grid":
            n_rows = max(1, (len(rows) + 1) // 2)
            box_h = n_rows * 58 + 20
            draw.rounded_rectangle([L, y, R, y + box_h], radius=14, fill=BG_SUB, outline=BORDER, width=2)
            half_w = IW // 2
            for idx, r in enumerate(rows):
                col = idx % 2
                row_i = idx // 2
                gx = L + 24 + col * half_w
                gy = y + 10 + row_i * 58 + 29
                _draw_text_aligned(draw, gx, gy, str(r.get("key") or ""), f_th, TXT_SEC, "left", max_w=170)
                rtone = str(r.get("tone") or "neutral")
                vcol = TONE_TEXT.get(rtone, TXT_PRI) if rtone != "neutral" else TXT_PRI
                _draw_text_aligned(draw, gx + half_w - 48, gy, str(r.get("value") or ""), f_mono_reg, vcol, "right", max_w=half_w - 230)
            y += box_h + 34

    _draw_footer_block(
        draw,
        spec,
        L=L,
        R=R,
        IW=IW,
        y=y,
        default_right="2x Retina · PNG",
        f_footer=f_footer,
        f_mono_reg=f_mono_reg,
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, format="PNG", optimize=True)
    return out


def render_vision_card(
    spec: dict[str, Any],
    image_input: str | Path | bytes,
    out_path: str | Path,
    *,
    max_jpeg_kb: int = 420,
) -> Path:
    """Wrap any camera snapshot, chart, or screenshot in a 1280px 2x Retina Midnight-Slate alert banner."""
    out = Path(out_path)
    if isinstance(image_input, (bytes, bytearray)):
        src = Image.open(io.BytesIO(bytes(image_input))).convert("RGB")
    else:
        src = Image.open(Path(image_input)).convert("RGB")

    W = 1280
    M = 36
    PAD = 36
    L = M + PAD
    R = W - M - PAD
    IW = R - L  # 1136px

    f_title = _pick_font(FONT_CANDIDATES_BOLD, 34, "TG_CARD_FONT_BOLD")
    f_sub = _pick_font(FONT_CANDIDATES_REG, 20, "TG_CARD_FONT_REGULAR")
    f_sum = _pick_font(FONT_CANDIDATES_REG, 22, "TG_CARD_FONT_REGULAR")
    f_pill = _pick_font(FONT_CANDIDATES_BOLD, 18, "TG_CARD_FONT_BOLD")
    f_footer = _pick_font(FONT_CANDIDATES_REG, 18, "TG_CARD_FONT_REGULAR")
    f_mono_reg = _pick_font(FONT_CANDIDATES_MONO_REG, 18, "TG_CARD_FONT_MONO")

    theme = str(spec.get("theme") or "warn")
    summary = str(spec.get("summary") or "").strip()

    probe_img = Image.new("RGB", (10, 10), BG_OUTER)
    probe_draw = ImageDraw.Draw(probe_img)
    sum_lines = _wrap_text(probe_draw, summary, f_sum, IW - 52, max_lines=3) if summary else []

    resampling = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)
    img_w = IW
    img_h = max(240, int(round(src.height * (img_w / float(max(1, src.width))))))
    resized = src.resize((img_w, img_h), resampling)

    header_h = 98
    sum_box_h = (28 + len(sum_lines) * 32) if sum_lines else 0
    sum_gap = 20 if sum_lines else 0
    footer_h = 64
    total_h = M + 8 + header_h + 16 + sum_box_h + sum_gap + img_h + 22 + footer_h + M

    canvas = Image.new("RGB", (W, total_h), BG_OUTER)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle([M, M, W - M, total_h - M], radius=24, fill=BG_CARD, outline=BORDER, width=2)
    _draw_gradient_bar(draw, M + 24, M + 2, W - M - 24, M + 8, theme)

    _draw_header_block(
        draw,
        spec,
        L=L,
        R=R,
        IW=IW,
        y=M + 28,
        theme=theme,
        f_title=f_title,
        f_sub=f_sub,
        f_pill=f_pill,
    )

    y = M + 8 + header_h + 16
    if sum_lines:
        accent_c = TONE_COLORS.get(theme, "#F59E0B")
        draw.rounded_rectangle([L, y, R, y + sum_box_h], radius=14, fill=BG_SUB, outline=BORDER, width=2)
        draw.rounded_rectangle([L + 14, y + 14, L + 20, y + sum_box_h - 14], radius=3, fill=accent_c)
        sy = y + 14
        for ln in sum_lines:
            draw.text((L + 36, sy), ln, font=f_sum, fill=TXT_PRI)
            sy += 32
        y += sum_box_h + sum_gap

    canvas.paste(resized, (L, y))
    draw.rounded_rectangle([L, y, L + img_w, y + img_h], radius=12, outline=FRAME_BORDER, width=2)
    y += img_h + 22

    is_jpeg = out.suffix.lower() in {".jpg", ".jpeg"}
    _draw_footer_block(
        draw,
        spec,
        L=L,
        R=R,
        IW=IW,
        y=y,
        default_right="2x Retina · JPEG" if is_jpeg else "2x Retina · PNG",
        f_footer=f_footer,
        f_mono_reg=f_mono_reg,
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    if is_jpeg:
        limit_bytes = max(32 * 1024, max_jpeg_kb * 1024)
        best_bytes = b""
        for q in (90, 86, 82, 78, 72, 65):
            buf = io.BytesIO()
            canvas.save(buf, format="JPEG", quality=q, optimize=True)
            best_bytes = buf.getvalue()
            if len(best_bytes) <= limit_bytes:
                break
        out.write_bytes(best_bytes)
    else:
        canvas.save(out, format="PNG", optimize=True)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render a 2x Retina Telegram dashboard PNG or framed vision alert card from JSON spec."
    )
    parser.add_argument("-o", "--output", required=True, help="Output PNG/JPEG path")
    parser.add_argument("-i", "--input", default=None, help="Optional JSON spec path (defaults to stdin)")
    parser.add_argument("--image", default=None, help="Optional snapshot/chart image to frame via render_vision_card")
    parser.add_argument("--max-jpeg-kb", type=int, default=420, help="Adaptive max JPEG size in KiB for --image output")
    args = parser.parse_args()
    raw = Path(args.input).read_text(encoding="utf-8") if args.input else sys.stdin.read()
    spec = json.loads(raw)
    if args.image:
        render_vision_card(spec, args.image, args.output, max_jpeg_kb=args.max_jpeg_kb)
    else:
        render_card(spec, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
