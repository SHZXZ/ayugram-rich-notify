#!/usr/bin/env python3
"""Example 02: DevOps & AI Agent Daily Digest (A+B Single-Bubble Fusion).

Usage:
  python3 examples/02_daily_digest_ab.py --output-dir ./out
  python3 examples/02_daily_digest_ab.py --output-dir ./out --send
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
    """Return synthetic CI/automation digest metrics."""
    return {
        "theme": "info",
        "title": "DevOps 与 Agent 自动化日报",
        "subtitle": "24h Pipeline Window · 2026-12-07 08:30 UTC+8 · Synthetic Demo",
        "badge": {"text": "18 / 18 PASSED", "tone": "info"},
        "kpis": [
            {"label": "任务成功率", "value": "100%", "note": "18 Succeeded · 0 Failed", "tone": "good"},
            {"label": "平均耗时", "value": "42.3 s", "note": "P95 Latency 1m 14s", "tone": "info"},
            {"label": "Token 开销", "value": "$2.48", "note": "Daily Cap $10.00 (25%)", "tone": "purple"},
            {"label": "代码审查 PR", "value": "7", "note": "2 Security Fixes Merged", "tone": "good"},
        ],
        "sections": [
            {
                "kind": "bar_table",
                "title": "Agent 算力与成本分布 Cost Breakdown",
                "meta": "Total $2.48 / day",
                "tone": "purple",
                "columns": ["工作流 Agent", "今日花费", "占比分布", "产出说明"],
                "rows": [
                    {
                        "label": "PR Code Review",
                        "value": "$1.12",
                        "ratio": 0.45,
                        "pct": "45.2%",
                        "note": "7 PRs · 19 Inline Suggestions",
                        "tone": "purple",
                    },
                    {
                        "label": "CI Flake Triage",
                        "value": "$0.64",
                        "ratio": 0.26,
                        "pct": "25.8%",
                        "note": "Auto-bisected 2 Test Regressions",
                        "tone": "info",
                    },
                    {
                        "label": "Docs Sync Bot",
                        "value": "$0.42",
                        "ratio": 0.17,
                        "pct": "16.9%",
                        "note": "Updated OpenAPI & Changelog",
                        "tone": "good",
                    },
                    {
                        "label": "Alert Digest",
                        "value": "$0.30",
                        "ratio": 0.12,
                        "pct": "12.1%",
                        "note": "Compressed 140 Log Lines -> 3 Bullets",
                        "tone": "warn",
                    },
                ],
            },
            {
                "kind": "kv_grid",
                "title": "夜间定时任务汇总 Nightly Batch Summary",
                "meta": "All Cron Timers On Schedule",
                "tone": "good",
                "rows": [
                    {"key": "DB 逻辑备份校验", "value": "SHA256 OK", "tone": "good"},
                    {"key": "依赖漏洞扫描", "value": "0 High / 1 Low", "tone": "info"},
                    {"key": "静态站点增量构建", "value": "38.4s (Cached)", "tone": "good"},
                    {"key": "月度 Token 累计", "value": "$19.84 / $100", "tone": "purple"},
                ],
            },
        ],
        "footer_left": "Pipeline Runner: github-runner-02 · CI/CD Automation",
        "footer_right": "2x Retina · PNG",
    }


def build_rich_html() -> str:
    """Return Bot API 10.5 Rich HTML digest payload."""
    return """<h3>DevOps 与 Agent 自动化日报</h3>
<p>过去 24 小时共执行 <b>18 次</b>自动化任务，全部通过且无告警积压：</p>
<table bordered striped compact>
  <thead>
    <tr>
      <th align="left">流水线 / Job</th>
      <th align="center">结论</th>
      <th align="right">耗时</th>
      <th align="left">关键产物</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>unit-and-lint</td>
      <td align="center"><b>PASS</b></td>
      <td align="right">31s</td>
      <td>142 tests green</td>
    </tr>
    <tr>
      <td>container-build</td>
      <td align="center"><b>PASS</b></td>
      <td align="right">1m 14s</td>
      <td>multi-arch amd64/arm64</td>
    </tr>
    <tr>
      <td>nightly-db-verify</td>
      <td align="center"><b>PASS</b></td>
      <td align="right">19s</td>
      <td>Restore dry-run clean</td>
    </tr>
  </tbody>
</table>
<details>
  <summary>PR 自动审查与成本明细（点击展开）</summary>
  <table bordered striped compact>
    <thead>
      <tr><th align="left">PR 编号</th><th align="left">主题</th><th align="right">Token</th></tr>
    </thead>
    <tbody>
      <tr><td>#412</td><td>Add retry jitter on webhook client</td><td align="right">42.1k</td></tr>
      <tr><td>#413</td><td>Fix timezone offset in digest cron</td><td align="right">18.6k</td></tr>
      <tr><td>#415</td><td>Upgrade Pillow card font fallback</td><td align="right">24.9k</td></tr>
    </tbody>
  </table>
</details>
<footer>Generated by tg_card_renderer.py + Bot API 10.5 sendRichMessage</footer>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render (and optionally send) Daily Digest A+B demo.")
    parser.add_argument("--output-dir", default="out", help="Directory to save generated PNG")
    parser.add_argument("--send", action="store_true", help="Actually send via tg_notify")
    args = parser.parse_args()

    out_png = Path(args.output_dir) / "demo-daily-digest-2x.png"
    render_card(build_card_spec(), out_png)
    print(f"Rendered: {out_png}")

    if args.send:
        mids = notify(build_rich_html(), file_path=out_png, parse_mode="RICH_HTML")
        print(f"Sent single-bubble A+B message_ids={mids}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
