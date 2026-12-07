#!/usr/bin/env python3
"""Generate all README showcase assets into docs/assets/.

Creates 5 high-resolution synthetic assets (zero personal data or real screenshots):
  1. docs/assets/demo-server-health-2x.png
  2. docs/assets/demo-daily-digest-2x.png
  3. docs/assets/demo-vision-alert-2x.png
  4. docs/assets/hero-ab-comparison.png
  5. docs/assets/demo-ayugram-bubble-preview.png
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "docs" / "assets"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tg_card_renderer import (  # noqa: E402
    BG_OUTER,
    BG_SUB,
    BORDER,
    FONT_CANDIDATES_BOLD,
    FONT_CANDIDATES_MONO_BOLD,
    FONT_CANDIDATES_MONO_REG,
    FONT_CANDIDATES_REG,
    TXT_MUTE,
    TXT_PRI,
    TXT_SEC,
    _draw_gradient_bar,
    _draw_pill,
    _draw_text_aligned,
    _pick_font,
    render_card,
    render_vision_card,
)


def _load_example(filename: str):
    path = ROOT / "examples" / filename
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def render_hero_comparison(server_card_path: Path, out_path: Path) -> Path:
    """Render a 1600px wide Before-vs-After architecture comparison card."""
    W, H = 1600, 960
    M = 36
    img = Image.new("RGB", (W, H), BG_OUTER)
    draw = ImageDraw.Draw(img)

    f_title = _pick_font(FONT_CANDIDATES_BOLD, 38, "TG_CARD_FONT_BOLD")
    f_sub = _pick_font(FONT_CANDIDATES_REG, 20, "TG_CARD_FONT_REGULAR")
    f_panel_t = _pick_font(FONT_CANDIDATES_BOLD, 24, "TG_CARD_FONT_BOLD")
    f_pill = _pick_font(FONT_CANDIDATES_BOLD, 16, "TG_CARD_FONT_BOLD")
    f_mono = _pick_font(FONT_CANDIDATES_MONO_REG, 17, "TG_CARD_FONT_MONO")
    f_mono_b = _pick_font(FONT_CANDIDATES_MONO_BOLD, 17, "TG_CARD_FONT_MONO")
    f_td = _pick_font(FONT_CANDIDATES_REG, 17, "TG_CARD_FONT_REGULAR")
    f_td_b = _pick_font(FONT_CANDIDATES_BOLD, 17, "TG_CARD_FONT_BOLD")

    # Outer frame
    draw.rounded_rectangle([M, M, W - M, H - M], radius=26, fill="#111827", outline=BORDER, width=2)
    _draw_gradient_bar(draw, M + 26, M + 2, W - M - 26, M + 8, "info")

    # Top title + badge
    L = M + 40
    R = W - M - 40
    _draw_pill(draw, 0, M + 38, "OPEN SOURCE · AI AGENT READY", f_pill, "info", right_x=R)
    draw.text((L, M + 32), "为什么需要 A + B 融合通知模版？", font=f_title, fill=TXT_PRI)
    draw.text(
        (L, M + 84),
        "彻底解决 Telegram 中文等宽代码块 (<pre>) 错位、图文拆分成两条消息、Caption 1024 字符截断三大痛点",
        font=f_sub,
        fill=TXT_SEC,
    )

    col_top = M + 144
    col_bot = H - M - 44
    left_x0, left_x1 = L, 756
    right_x0, right_x1 = 844, R

    # Left panel: BEFORE
    draw.rounded_rectangle([left_x0, col_top, left_x1, col_bot], radius=20, fill="#15131E", outline="#7F1D1D", width=2)
    _draw_pill(draw, left_x0 + 24, col_top + 22, "BEFORE · 传统做法", f_pill, "bad")
    draw.text((left_x0 + 24, col_top + 72), "1. <pre> 中英混排必错位 + 2. 多气泡分离发送", font=f_panel_t, fill="#FECACA")

    # Simulated crooked Telegram bubble #1
    b1 = [left_x0 + 24, col_top + 122, left_x1 - 24, col_top + 382]
    draw.rounded_rectangle(b1, radius=14, fill="#182533", outline="#334155", width=1)
    draw.text((b1[0] + 18, b1[1] + 14), "监控节点   | 状态  | 占用    | 温度", font=f_mono_b, fill="#93C5FD")
    draw.text((b1[0] + 18, b1[1] + 44), "-----------+-------+---------+------", font=f_mono, fill="#475569")
    # Deliberately skewed widths showing why CJK monospace fails in real TG clients!
    skewed_lines = [
        ("edge-01     |  正常 | 41.2%   | 36°C", "#E2E8F0"),
        ("存储池-甲  |   告警  |  82.0%   | 41°C   <-- 错位", "#FCA5A5"),
        ("Restic加密 | OK     | 32.0% |  Normal  <-- 崩塌", "#FCA5A5"),
        ("AI视觉安防  | ⚠ 危险  | 94%   |  见下一条图片", "#FCD34D"),
    ]
    ly = b1[1] + 80
    for txt, col in skewed_lines:
        draw.text((b1[0] + 18, ly), txt, font=f_mono, fill=col)
        ly += 34
    draw.text((b1[0] + 18, b1[3] - 32), "[!] 1 中文 ≈ 1.67 ASCII，Emoji ≈ 2.2 宽 · 永远无法像素对齐", font=f_td, fill="#FB7185")

    # Simulated fragmented bubble #2
    b2 = [left_x0 + 24, col_top + 400, left_x1 - 24, col_top + 544]
    draw.rounded_rectangle(b2, radius=14, fill="#182533", outline="#334155", width=1)
    draw.rounded_rectangle([b2[0] + 18, b2[1] + 16, b2[0] + 162, b2[3] - 16], radius=10, fill="#1E293B", outline="#475569")
    draw.text((b2[0] + 42, b2[1] + 58), "[sendPhoto]", font=f_mono, fill="#94A3B8")
    draw.text((b2[0] + 180, b2[1] + 22), "图文被迫拆分为两条气泡", font=f_td_b, fill="#F8FAFC")
    draw.text((b2[0] + 180, b2[1] + 54), "Caption 限制 1024 字符，长日志被硬截断：", font=f_td, fill="#94A3B8")
    draw.text((b2[0] + 180, b2[1] + 84), "...02:14:08 [WARN] /pool-media [...截断]", font=f_mono, fill="#FB7185")

    # Bottom 3 failure badges
    draw.rounded_rectangle([left_x0 + 24, col_bot - 112, left_x1 - 24, col_bot - 22], radius=12, fill="#2A1219", outline="#991B1B")
    draw.text((left_x0 + 42, col_bot - 96), "[X] 需要重型 Chromium/Playwright (500MB+ RAM)", font=f_td, fill="#FDA4AF")
    draw.text((left_x0 + 42, col_bot - 64), "[X] 旧客户端/Bot 容易实体解析失败直接丢信", font=f_td, fill="#FDA4AF")

    # Center arrow badge
    mid_y = (col_top + col_bot) // 2
    draw.rounded_rectangle([766, mid_y - 44, 834, mid_y + 44], radius=18, fill="#0C4A6E", outline="#38BDF8", width=2)
    _draw_text_aligned(draw, 800, mid_y - 12, "升级", f_td_b, "#F8FAFC", "center")
    _draw_text_aligned(draw, 800, mid_y + 14, "==>", f_mono_b, "#38BDF8", "center")

    # Right panel: AFTER (A + B)
    draw.rounded_rectangle([right_x0, col_top, right_x1, col_bot], radius=20, fill="#0D192B", outline="#059669", width=2)
    _draw_pill(draw, right_x0 + 24, col_top + 22, "AFTER · A + B 单气泡融合", f_pill, "good")
    draw.text((right_x0 + 24, col_top + 72), "方案 A (2x Retina PNG) + 方案 B (原生 Rich 表格)", font=f_panel_t, fill="#A7F3D0")

    # Single fused bubble container
    rb = [right_x0 + 24, col_top + 122, right_x1 - 24, col_bot - 130]
    draw.rounded_rectangle(rb, radius=16, fill="#182533", outline="#2B425B", width=2)

    # Embedded miniature 2x card inside top of bubble
    card_src = Image.open(server_card_path).convert("RGB")
    thumb_w = (rb[2] - rb[0]) - 36
    thumb_h = 208
    resampling = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)
    thumb = card_src.resize((thumb_w, thumb_h), resampling)
    img.paste(thumb, (rb[0] + 18, rb[1] + 16))
    draw.rounded_rectangle([rb[0] + 18, rb[1] + 16, rb[0] + 18 + thumb_w, rb[1] + 16 + thumb_h], radius=10, outline="#38BDF8", width=1)

    # Embedded crisp Rich HTML table preview right underneath in same bubble
    ty = rb[1] + thumb_h + 24
    draw.text((rb[0] + 18, ty), "边缘集群 · 原生真表格明细 (同一气泡内联)", font=f_td_b, fill="#F8FAFC")
    t_box = [rb[0] + 18, ty + 30, rb[2] - 18, ty + 144]
    draw.rounded_rectangle(t_box, radius=8, fill="#111C28", outline="#2F465E", width=1)
    draw.rectangle([t_box[0] + 1, t_box[1] + 1, t_box[2] - 1, t_box[1] + 32], fill="#1D2E40")
    draw.text((t_box[0] + 14, t_box[1] + 7), "检查项               状态       读数      策略阈值", font=f_td_b, fill="#93C5FD")
    draw.text((t_box[0] + 14, t_box[1] + 42), "/pool-media 容量     WARN     82.0%     >= 85% 告警", font=f_mono, fill="#FBBF24")
    draw.rectangle([t_box[0] + 1, t_box[1] + 72, t_box[2] - 1, t_box[1] + 106], fill="#152332")
    draw.text((t_box[0] + 14, t_box[1] + 78), "Restic 异地快照      OK       04:00     SHA-256 通过", font=f_mono, fill="#34D399")
    # Collapsible <details> pill
    pill_y0, pill_y1 = ty + 154, ty + 190
    draw.rounded_rectangle([rb[0] + 18, pill_y0, rb[2] - 18, pill_y1], radius=8, fill="#1D2E40", outline="#3B82F6", width=1)
    draw.text((rb[0] + 30, pill_y0 + 7), "▶  <details> 折叠容器日志与变更 (31.5KB 上限 · 可复制)", font=f_td, fill="#60A5FA")

    # Bottom 3 win badges
    draw.rounded_rectangle([right_x0 + 24, col_bot - 112, right_x1 - 24, col_bot - 22], radius=12, fill="#064E3B", outline="#059669")
    draw.text((right_x0 + 42, col_bot - 96), "✓ 纯 Pillow 矢量直出 (~15 MB RAM / ~300 ms，无需浏览器)", font=f_td, fill="#A7F3D0")
    draw.text((right_x0 + 42, col_bot - 64), "✓ 自动三级优雅降级：sendRichMessage -> sendPhoto -> 纯文本", font=f_td, fill="#A7F3D0")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path


def render_ayugram_bubble_preview(server_card_path: Path, out_path: Path) -> Path:
    """Render a 1440px wide AyuGram Desktop dark UI mockup demonstrating a fused single bubble."""
    W = 1440
    card_src = Image.open(server_card_path).convert("RGB")
    resampling = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)

    bubble_x0, bubble_x1 = 76, 980
    pad = 22
    img_w = (bubble_x1 - bubble_x0) - pad * 2  # 860px
    img_h = int(round(card_src.height * (img_w / float(card_src.width))))
    card_resized = card_src.resize((img_w, img_h), resampling)

    top_bar_h = 74
    rich_h = 468
    bubble_y0 = top_bar_h + 28
    bubble_y1 = bubble_y0 + pad + img_h + 22 + rich_h + 20
    H = bubble_y1 + 48

    canvas = Image.new("RGB", (W, H), "#0E1621")
    draw = ImageDraw.Draw(canvas)

    f_hdr = _pick_font(FONT_CANDIDATES_BOLD, 22, "TG_CARD_FONT_BOLD")
    f_sub = _pick_font(FONT_CANDIDATES_REG, 16, "TG_CARD_FONT_REGULAR")
    f_h3 = _pick_font(FONT_CANDIDATES_BOLD, 23, "TG_CARD_FONT_BOLD")
    f_body = _pick_font(FONT_CANDIDATES_REG, 17, "TG_CARD_FONT_REGULAR")
    f_bold = _pick_font(FONT_CANDIDATES_BOLD, 17, "TG_CARD_FONT_BOLD")
    f_mono = _pick_font(FONT_CANDIDATES_MONO_REG, 16, "TG_CARD_FONT_MONO")
    f_pill = _pick_font(FONT_CANDIDATES_BOLD, 15, "TG_CARD_FONT_BOLD")

    # AyuGram top window header
    draw.rectangle([0, 0, W, top_bar_h], fill="#17212B")
    draw.line([(0, top_bar_h), (W, top_bar_h)], fill="#0B121A", width=2)
    draw.ellipse([26, 15, 70, 59], fill="#0284C7")
    _draw_text_aligned(draw, 48, 37, "AB", f_hdr, "#FFFFFF", "center")
    draw.text((88, 16), "AyuGram Desktop · @OpsAlertBot (Preview Mockup)", font=f_hdr, fill="#F8FAFC")
    draw.text((88, 46), "Bot API 10.5 Rich HTML · 单气泡图文融合实效模拟图", font=f_sub, fill="#6C7883")
    _draw_pill(draw, 0, 20, "AyuGram >= v7.0.1", f_pill, "info", right_x=W - 28)

    # Single fused message bubble
    draw.rounded_rectangle([bubble_x0, bubble_y0, bubble_x1, bubble_y1], radius=18, fill="#182533", outline="#26384B", width=2)

    # Sender label inside bubble
    draw.text((bubble_x0 + pad, bubble_y0 + 14), "OpsAlertBot", font=f_bold, fill="#38BDF8")

    # Plan A embedded card
    iy = bubble_y0 + 44
    canvas.paste(card_resized, (bubble_x0 + pad, iy))
    draw.rounded_rectangle([bubble_x0 + pad, iy, bubble_x0 + pad + img_w, iy + img_h], radius=12, outline="#334E68", width=2)

    # Plan B rendered Rich HTML section inside SAME bubble
    ry = iy + img_h + 20
    rx0, rx1 = bubble_x0 + pad, bubble_x1 - pad
    draw.text((rx0, ry), "边缘集群 · 原生真表格与审计明细", font=f_h3, fill="#F8FAFC")
    ry += 34
    draw.text((rx0, ry), "核心指标已生成上方 2x Retina 仪表盘；下方为可复制、可折叠的 Bot API 10.5 原生明细：", font=f_body, fill="#CBD5E1")
    ry += 32

    # Native <table bordered striped compact>
    row_h = 40
    cols_x = [rx0 + 16, rx0 + 310, rx0 + 470, rx0 + 610]
    th_y0, th_y1 = ry, ry + 188
    draw.rounded_rectangle([rx0, th_y0, rx1, th_y1], radius=10, fill="#131E2A", outline="#2E445B", width=1)
    draw.rectangle([rx0 + 1, th_y0 + 1, rx1 - 1, th_y0 + 36], fill="#1D2D3E")
    for cx, hdr in zip(cols_x, ["检查项", "状态", "实时读数", "阈值策略"]):
        draw.text((cx, th_y0 + 9), hdr, font=f_bold, fill="#93C5FD")

    t_rows = [
        ("/pool-media 容量", "WARN", "82.0%", ">= 85% 触发扩容告警", "#FBBF24"),
        ("TLS 证书有效期", "OK", "64 d", "< 14 d 自动续签", "#34D399"),
        ("Restic 异地快照", "OK", "04:00", "SHA-256 校验通过", "#34D399"),
        ("异常登录拦截", "OK", "0 次", "Fail2ban 已启用", "#34D399"),
    ]
    row_y = th_y0 + 36
    for i, (c1, c2, c3, c4, st_col) in enumerate(t_rows):
        if i % 2 == 1:
            draw.rectangle([rx0 + 1, row_y, rx1 - 1, row_y + 38], fill="#172433")
        draw.line([(rx0 + 1, row_y), (rx1 - 1, row_y)], fill="#233548", width=1)
        draw.text((cols_x[0], row_y + 9), c1, font=f_mono, fill="#E2E8F0")
        draw.text((cols_x[1], row_y + 9), c2, font=f_bold, fill=st_col)
        draw.text((cols_x[2], row_y + 9), c3, font=f_mono, fill="#F8FAFC")
        draw.text((cols_x[3], row_y + 9), c4, font=f_body, fill="#94A3B8")
        row_y += 38

    ry = th_y1 + 14

    # Expanded <details open> drawer
    draw.rounded_rectangle([rx0, ry, rx1, ry + 114], radius=10, fill="#152230", outline="#2E4E6E", width=1)
    draw.text((rx0 + 14, ry + 10), "▼  容器与网络端点摘要（点击折叠）", font=f_bold, fill="#60A5FA")
    draw.text((rx0 + 20, ry + 42), "caddy-gateway      128 MB    0.8%    HTTP 200 OK", font=f_mono, fill="#CBD5E1")
    draw.text((rx0 + 20, ry + 66), "grafana-agent       94 MB    1.2%    Metrics Pushed", font=f_mono, fill="#CBD5E1")
    draw.text((rx0 + 20, ry + 90), "worker-scheduler   310 MB    3.4%    Queue Depth: 0", font=f_mono, fill="#CBD5E1")
    ry += 124

    # Collapsed <details> drawer
    draw.rounded_rectangle([rx0, ry, rx1, ry + 40], radius=10, fill="#152230", outline="#2E4E6E", width=1)
    draw.text((rx0 + 14, ry + 10), "▶  最近 24 小时运维变更日志（3 条 · 点击展开）", font=f_bold, fill="#60A5FA")
    ry += 50

    # Footer & bubble timestamp
    draw.text((rx0, ry), "A+B Hybrid Card · Zero-Browser Pillow 2x + Telegram Bot API 10.5", font=f_sub, fill="#6C7883")
    draw.text((rx1 - 88, ry), "08:05 ✓✓", font=f_sub, fill="#38BDF8")

    # Right-side Architecture Callout Cards
    ax0, ax1 = 1016, W - 36
    # Callout A pointing to embedded PNG card
    ay0 = iy + 60
    draw.line([(bubble_x1 + 2, ay0 + 60), (ax0, ay0 + 60)], fill="#38BDF8", width=2)
    draw.ellipse([bubble_x1 - 4, ay0 + 54, bubble_x1 + 8, ay0 + 66], fill="#38BDF8")
    draw.rounded_rectangle([ax0, ay0, ax1, ay0 + 190], radius=16, fill="#111C2D", outline="#0284C7", width=2)
    _draw_pill(draw, ax0 + 18, ay0 + 18, "方案 A · 视觉卡片", f_pill, "info")
    draw.text((ax0 + 18, ay0 + 64), "<img src=\"tg://photo?id=card\"/>", font=f_mono, fill="#7DD3FC")
    draw.text((ax0 + 18, ay0 + 96), "• Pillow 纯矢量 1280px 2x 出图", font=f_body, fill=TXT_PRI)
    draw.text((ax0 + 18, ay0 + 124), "• 进度条 / KPI / 状态胶囊零错位", font=f_body, fill=TXT_SEC)
    draw.text((ax0 + 18, ay0 + 152), "• ~15 MB RAM，无 Headless 浏览器", font=f_body, fill=TXT_SEC)

    # Callout B pointing to native Rich HTML area
    by0 = iy + img_h + 70
    draw.line([(bubble_x1 + 2, by0 + 70), (ax0, by0 + 70)], fill="#10B981", width=2)
    draw.ellipse([bubble_x1 - 4, by0 + 64, bubble_x1 + 8, by0 + 76], fill="#10B981")
    draw.rounded_rectangle([ax0, by0, ax1, by0 + 225], radius=16, fill="#0E201B", outline="#059669", width=2)
    _draw_pill(draw, ax0 + 18, by0 + 18, "方案 B · 原生 Rich 表格", f_pill, "good")
    draw.text((ax0 + 18, by0 + 64), "sendRichMessage (RICH_HTML)", font=f_mono, fill="#6EE7B7")
    draw.text((ax0 + 18, by0 + 96), "• 真原生 <table bordered striped>", font=f_body, fill=TXT_PRI)
    draw.text((ax0 + 18, by0 + 124), "• <details> 抽屉折叠不刷屏", font=f_body, fill=TXT_SEC)
    draw.text((ax0 + 18, by0 + 152), "• 单条最高 31,500 字符且可复制", font=f_body, fill=TXT_SEC)
    draw.text((ax0 + 18, by0 + 180), "• 4xx 自动降级 sendPhoto + 纯文本", font=f_body, fill="#A7F3D0")

    # Footer note inside BG_SUB
    draw.rounded_rectangle([ax0, by0 + 246, ax1, by0 + 362], radius=14, fill=BG_SUB, outline=BORDER, width=1)
    draw.text((ax0 + 18, by0 + 262), "完整气泡合成：仅需一次 API 请求", font=f_bold, fill="#F8FAFC")
    draw.text((ax0 + 18, by0 + 294), "tg_notify.py --file card.png --rich-html", font=f_mono, fill="#94A3B8")
    _draw_text_aligned(draw, ax1 - 18, by0 + 334, "Zero Multi-Bubble Spam", f_sub, TXT_MUTE, "right")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)
    return out_path


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    ex01 = _load_example("01_server_health_ab.py")
    p_server = ASSETS_DIR / "demo-server-health-2x.png"
    render_card(ex01.build_card_spec(), p_server)
    print(f"Generated: {p_server}")

    ex02 = _load_example("02_daily_digest_ab.py")
    p_digest = ASSETS_DIR / "demo-daily-digest-2x.png"
    render_card(ex02.build_card_spec(), p_digest)
    print(f"Generated: {p_digest}")

    ex03 = _load_example("03_vision_security_alert_ab.py")
    p_vision = ASSETS_DIR / "demo-vision-alert-2x.png"
    render_vision_card(ex03.build_vision_spec(), ex03.generate_synthetic_quad_camera(), p_vision)
    print(f"Generated: {p_vision}")

    p_hero = ASSETS_DIR / "hero-ab-comparison.png"
    render_hero_comparison(p_server, p_hero)
    print(f"Generated: {p_hero}")

    p_bubble = ASSETS_DIR / "demo-ayugram-bubble-preview.png"
    render_ayugram_bubble_preview(p_server, p_bubble)
    print(f"Generated: {p_bubble}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
