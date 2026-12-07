#!/usr/bin/env python3
"""Example 01: Server & Cluster Health Report (A+B Single-Bubble Fusion).

Usage:
  python3 examples/01_server_health_ab.py --output-dir ./out
  python3 examples/01_server_health_ab.py --output-dir ./out --send
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tg_card_renderer import render_card
from tg_notify import notify


def build_card_spec() -> dict:
    """Return synthetic cluster health metrics in tg_card_renderer JSON format."""
    return {
        "theme": "good",
        "title": "边缘集群健康巡检日报",
        "subtitle": "prod-edge-01 · Ubuntu 24.04 LTS · Kernel 6.8.0 · 2026-12-07 08:00",
        "badge": {"text": "ALL HEALTHY", "tone": "good"},
        "kpis": [
            {"label": "CPU 平均负载", "value": "24.6%", "note": "Load 1.18 / 8 Cores", "tone": "good"},
            {"label": "内存占用", "value": "41.2 GB", "note": "64.0 GB Total · ECC OK", "tone": "info"},
            {"label": "ZFS 存储池", "value": "68.4%", "note": "5.47 TB / 8.00 TB Free", "tone": "good"},
            {"label": "容器实例", "value": "14 / 14", "note": "Zero Restarts in 24h", "tone": "good"},
        ],
        "sections": [
            {
                "kind": "bar_table",
                "title": "存储卷容量分布 Storage Pools",
                "meta": "SMART Passed · Scrub 2d ago",
                "tone": "info",
                "columns": ["挂载点 / 卷名", "已用容量", "使用率", "健康状态"],
                "rows": [
                    {
                        "label": "/nvme-fast",
                        "value": "412 GB",
                        "ratio": 0.41,
                        "pct": "41.2%",
                        "note": "NVMe Gen4 · 36°C · Wear 2%",
                        "tone": "good",
                    },
                    {
                        "label": "/pool-media",
                        "value": "4.92 TB",
                        "ratio": 0.82,
                        "pct": "82.0%",
                        "note": "RAIDZ1 · 接近 85% 扩容线",
                        "tone": "warn",
                    },
                    {
                        "label": "/backup-cold",
                        "value": "1.28 TB",
                        "ratio": 0.32,
                        "pct": "32.0%",
                        "note": "Restic Encrypted · Synced",
                        "tone": "info",
                    },
                    {
                        "label": "/var/log",
                        "value": "4.8 GB",
                        "ratio": 0.16,
                        "pct": "16.0%",
                        "note": "Journald 7d Retention",
                        "tone": "good",
                    },
                ],
            },
            {
                "kind": "status_table",
                "title": "核心守护进程状态 Core Services",
                "meta": "Systemd · Uptime 42d 11h",
                "tone": "good",
                "columns": ["服务名称", "运行状态", "响应耗时", "说明"],
                "rows": [
                    {"name": "caddy-edge.service", "status": "ACTIVE", "meta": "12 ms", "detail": "TLS 1.3 · HTTP/3 Normal", "tone": "good"},
                    {"name": "postgres-16.service", "status": "ACTIVE", "meta": "3.1 ms", "detail": "WAL Archived · 42 Conns", "tone": "good"},
                    {"name": "redis-cache.service", "status": "ACTIVE", "meta": "0.4 ms", "detail": "Hit Rate 98.4% · 1.2 GB", "tone": "info"},
                    {"name": "restic-backup.timer", "status": "SYNCED", "meta": "04:00", "detail": "Snapshot 8f31a2 Verified", "tone": "good"},
                ],
            },
        ],
        "footer_left": "Host: prod-edge-01.example.internal · 198.51.100.14",
        "footer_right": "2x Retina · PNG",
    }


def build_rich_html() -> str:
    """Return Bot API 10.5 Rich HTML companion payload with native table and details drawer."""
    return """<h3>边缘集群 · 原生真表格与审计明细</h3>
<p>核心指标已生成上方 <b>2x Retina 仪表盘</b>；下方为可复制、可折叠的 Bot API 10.5 原生明细：</p>
<table bordered striped compact>
  <thead>
    <tr>
      <th align="left">检查项</th>
      <th align="center">状态</th>
      <th align="right">实时读数</th>
      <th align="left">阈值策略</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>/pool-media</code> 容量</td>
      <td align="center"><b>WARN</b></td>
      <td align="right">82.0%</td>
      <td>≥ 85% 触发扩容告警</td>
    </tr>
    <tr>
      <td>TLS 证书有效期</td>
      <td align="center">OK</td>
      <td align="right">64 d</td>
      <td>&lt; 14 d 自动续签</td>
    </tr>
    <tr>
      <td>Restic 异地快照</td>
      <td align="center">OK</td>
      <td align="right">04:00</td>
      <td>SHA-256 校验通过</td>
    </tr>
    <tr>
      <td>异常登录拦截</td>
      <td align="center">OK</td>
      <td align="right">0 次</td>
      <td>Fail2ban 已启用</td>
    </tr>
  </tbody>
</table>
<details open>
  <summary>容器与网络端点摘要（点击折叠）</summary>
  <table bordered striped compact>
    <thead>
      <tr><th align="left">容器</th><th align="right">内存</th><th align="right">CPU</th><th align="left">健康探测</th></tr>
    </thead>
    <tbody>
      <tr><td>caddy-gateway</td><td align="right">128 MB</td><td align="right">0.8%</td><td>HTTP 200 OK</td></tr>
      <tr><td>grafana-agent</td><td align="right">94 MB</td><td align="right">1.2%</td><td>Metrics Pushed</td></tr>
      <tr><td>worker-scheduler</td><td align="right">310 MB</td><td align="right">3.4%</td><td>Queue Depth: 0</td></tr>
    </tbody>
  </table>
</details>
<details>
  <summary>最近 24 小时运维变更日志（3 条 · 点击展开）</summary>
  <ul>
    <li><code>04:00</code> Restic 增量快照上传完成（+1.42 GB，耗时 18s）</li>
    <li><code>03:15</code> Systemd journald 轮转清理 240 MB</li>
    <li><code>00:05</code> 自动安全更新检查：0 个待重启内核包</li>
  </ul>
</details>
<footer>A+B Hybrid Card · Zero-Browser Pillow 2x + Telegram Bot API 10.5 sendRichMessage</footer>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render (and optionally send) Server Health A+B demo.")
    parser.add_argument("--output-dir", default="out", help="Directory to save generated PNG")
    parser.add_argument("--send", action="store_true", help="Actually send via tg_notify using ~/.config/telegram-notify.env")
    args = parser.parse_args()

    out_png = Path(args.output_dir) / "demo-server-health-2x.png"
    render_card(build_card_spec(), out_png)
    print(f"Rendered: {out_png}")

    if args.send:
        mids = notify(build_rich_html(), file_path=out_png, parse_mode="RICH_HTML")
        print(f"Sent single-bubble A+B message_ids={mids}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
