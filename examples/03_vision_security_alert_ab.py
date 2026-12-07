#!/usr/bin/env python3
"""Example 03: AI Vision Perimeter Alert Banner (A+B Single-Bubble Fusion).

Synthesizes a pure-vector 2x2 security camera telemetry frame via Pillow (zero real photos)
and wraps it with `render_vision_card()` + Rich HTML alert details.

Usage:
  python3 examples/03_vision_security_alert_ab.py --output-dir ./out
  python3 examples/03_vision_security_alert_ab.py --output-dir ./out --send
"""
from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tg_card_renderer import (
    FONT_CANDIDATES_MONO_BOLD,
    FONT_CANDIDATES_REG,
    _pick_font,
    render_vision_card,
)
from tg_notify import notify


def generate_synthetic_quad_camera() -> bytes:
    """Create a 100% synthetic 2x2 HUD perimeter camera mosaic in PNG bytes."""
    W, H = 1136, 620
    gap = 8
    qw = (W - gap) // 2
    qh = (H - gap) // 2

    canvas = Image.new("RGB", (W, H), "#0B1120")
    draw = ImageDraw.Draw(canvas)
    f_cam = _pick_font(FONT_CANDIDATES_MONO_BOLD, 16, "TG_CARD_FONT_MONO")
    f_tag = _pick_font(FONT_CANDIDATES_REG, 15, "TG_CARD_FONT_REGULAR")

    quads = [
        (0, 0, "CAM-01 · NORTH GATE", "2026-12-07 02:14:08", "alert"),
        (qw + gap, 0, "CAM-02 · GARAGE BAY", "2026-12-07 02:14:08", "normal"),
        (0, qh + gap, "CAM-03 · EAST WALKWAY", "2026-12-07 02:14:08", "idle"),
        (qw + gap, qh + gap, "CAM-04 · SERVER RACK", "2026-12-07 02:14:08", "rack"),
    ]

    for x0, y0, label, ts, kind in quads:
        bg = "#131C31" if kind == "alert" else "#0F172A"
        bd = "#E11D48" if kind == "alert" else "#1E293B"
        draw.rounded_rectangle([x0, y0, x0 + qw - 1, y0 + qh - 1], radius=10, fill=bg, outline=bd, width=2)

        # Subtle telemetry grid
        for gx in range(x0 + 40, x0 + qw - 20, 48):
            draw.line([(gx, y0 + 40), (gx, y0 + qh - 24)], fill="#17233B", width=1)
        for gy in range(y0 + 48, y0 + qh - 24, 48):
            draw.line([(x0 + 16, gy), (x0 + qw - 16, gy)], fill="#17233B", width=1)

        if kind == "alert":
            # Synthetic pedestrian bounding box + reticle (pure geometry, zero real photos)
            bx0, by0, bx1, by1 = x0 + 210, y0 + 88, x0 + 345, y0 + 272
            draw.rectangle([bx0, by0, bx1, by1], outline="#F43F5E", width=3)
            # Corner brackets
            for cx, cy, dx, dy in (
                (bx0 - 6, by0 - 6, 16, 16),
                (bx1 + 6, by0 - 6, -16, 16),
                (bx0 - 6, by1 + 6, 16, -16),
                (bx1 + 6, by1 + 6, -16, -16),
            ):
                draw.line([(cx, cy), (cx + dx, cy)], fill="#FB7185", width=3)
                draw.line([(cx, cy), (cx, cy + dy)], fill="#FB7185", width=3)
            # Wireframe human figure silhouette
            head_cx, head_cy = (bx0 + bx1) // 2, by0 + 38
            draw.ellipse([head_cx - 18, head_cy - 18, head_cx + 18, head_cy + 18], outline="#FDA4AF", width=3)
            draw.rounded_rectangle([head_cx - 28, head_cy + 24, head_cx + 28, by1 - 58], radius=14, outline="#FDA4AF", width=3)
            draw.line([(head_cx - 14, by1 - 58), (head_cx - 20, by1 - 12)], fill="#FDA4AF", width=4)
            draw.line([(head_cx + 14, by1 - 58), (head_cx + 20, by1 - 12)], fill="#FDA4AF", width=4)
            draw.rounded_rectangle([bx0, by0 - 34, bx0 + 178, by0 - 8], radius=6, fill="#E11D48")
            draw.text((bx0 + 12, by0 - 30), "LOITERING 0.94", font=f_cam, fill="#FFFFFF")
        elif kind == "normal":
            # Synthetic geometric vehicle outline + distance rings
            cx, cy = x0 + qw // 2, y0 + qh // 2 + 24
            draw.rounded_rectangle([cx - 110, cy - 42, cx + 110, cy + 52], radius=22, outline="#38BDF8", width=3)
            draw.rounded_rectangle([cx - 64, cy - 72, cx + 64, cy - 32], radius=14, outline="#38BDF8", width=2)
            draw.ellipse([cx - 78, cy + 36, cx - 42, cy + 72], outline="#34D399", width=3)
            draw.ellipse([cx + 42, cy + 36, cx + 78, cy + 72], outline="#34D399", width=3)
            draw.rounded_rectangle([cx - 80, y0 + 50, cx + 80, y0 + 78], radius=6, fill="#064E3B", outline="#10B981", width=1)
            draw.text((cx - 56, y0 + 55), "BAY SECURED", font=f_cam, fill="#34D399")
        elif kind == "idle":
            draw.line([(x0 + 40, y0 + 230), (x0 + qw - 40, y0 + 230)], fill="#334155", width=2)
            draw.line([(x0 + 130, y0 + 230), (x0 + 230, y0 + 110)], fill="#1E293B", width=2)
            draw.line([(x0 + qw - 130, y0 + 230), (x0 + qw - 230, y0 + 110)], fill="#1E293B", width=2)
            draw.text((x0 + qw // 2 - 90, y0 + qh // 2 - 10), "NO MOTION DETECTED", font=f_cam, fill="#64748B")
        else:
            # Synthetic server rack status LEDs
            rx0, ry0 = x0 + 140, y0 + 66
            for slot in range(5):
                sy = ry0 + slot * 38
                draw.rounded_rectangle([rx0, sy, rx0 + 280, sy + 28], radius=6, fill="#1E293B", outline="#334155", width=1)
                draw.ellipse([rx0 + 14, sy + 9, rx0 + 24, sy + 19], fill="#10B981")
                draw.line([(rx0 + 40, sy + 14), (rx0 + 220, sy + 14)], fill="#38BDF8", width=3)
            draw.text((x0 + 140, y0 + qh - 42), "23.4°C · RACK LOCK CLOSED", font=f_cam, fill="#34D399")

        # Header HUD pill in each camera frame
        draw.rounded_rectangle([x0 + 12, y0 + 10, x0 + 238, y0 + 36], radius=6, fill="#090E1A")
        dot_c = "#F43F5E" if kind == "alert" else "#10B981"
        draw.ellipse([x0 + 20, y0 + 18, x0 + 30, y0 + 28], fill=dot_c)
        draw.text((x0 + 38, y0 + 14), label, font=f_tag, fill="#F8FAFC")
        draw.text((x0 + qw - 178, y0 + 14), ts, font=f_tag, fill="#94A3B8")

    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    return buf.getvalue()


def build_vision_spec() -> dict:
    """Return spec for render_vision_card()."""
    return {
        "theme": "bad",
        "title": "智能安防 · AI 视觉越界告警",
        "subtitle": "Zone-North · 2026-12-07 02:14:08 · Event #EVT-9042 · Synthetic Demo",
        "badge": {"text": "HIGH RISK", "tone": "bad"},
        "summary": "AI 视觉分诊判定：CAM-01 北侧通道检测到夜间人员徘徊 18 秒（置信度 94%）；其余三路通道及机柜门锁状态正常，建议立即核查。",
        "footer_left": "Sentinel Vision Triage · Zero-Browser Frame Composer",
        "footer_right": "2x Retina · PNG",
    }


def build_rich_html() -> str:
    """Return Bot API 10.5 Rich HTML vision alert table."""
    return """<h3>[高危安防] 北侧通道夜间徘徊告警</h3>
<p>事件 <code>#EVT-9042</code> 已完成端侧抽帧与视觉大模型复核，详细信息如下：</p>
<table bordered striped compact>
  <thead>
    <tr>
      <th align="left">通道 / 维度</th>
      <th align="center">等级</th>
      <th align="right">置信度 / 读数</th>
      <th align="left">处置建议</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>CAM-01 北侧入口</td>
      <td align="center"><b>ALERT</b></td>
      <td align="right">94% (18s)</td>
      <td>人员徘徊 · 建议开启声光驱离</td>
    </tr>
    <tr>
      <td>CAM-02 车库泊位</td>
      <td align="center">OK</td>
      <td align="right">Parked</td>
      <td>车辆锁定 · 无近身异常</td>
    </tr>
    <tr>
      <td>CAM-04 机房门禁</td>
      <td align="center">OK</td>
      <td align="right">23.4°C</td>
      <td>门磁闭合 · 温湿度正常</td>
    </tr>
  </tbody>
</table>
<details>
  <summary>AI 视觉分诊原始时间线（3 帧采样 · 点击展开）</summary>
  <ul>
    <li><code>02:13:50</code> 触发运动检测（进入北侧电子围栏区域）</li>
    <li><code>02:14:02</code> 连续 12 秒未离开，启动 2x2 抽帧拼图并送审 Vision Triage</li>
    <li><code>02:14:08</code> 判定 <b>HIGH RISK</b>，立即绕过静音冷却推送单气泡告警卡</li>
  </ul>
</details>
<footer>A+B Hybrid Security Alert · Single-Bubble Image + Collapsible Rich HTML</footer>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render (and optionally send) Vision Security Alert A+B demo.")
    parser.add_argument("--output-dir", default="out", help="Directory to save generated PNG")
    parser.add_argument("--send", action="store_true", help="Actually send via tg_notify")
    args = parser.parse_args()

    raw_quad = generate_synthetic_quad_camera()
    out_png = Path(args.output_dir) / "demo-vision-alert-2x.png"
    render_vision_card(build_vision_spec(), raw_quad, out_png)
    print(f"Rendered: {out_png}")

    if args.send:
        mids = notify(build_rich_html(), file_path=out_png, parse_mode="RICH_HTML")
        print(f"Sent single-bubble A+B message_ids={mids}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
