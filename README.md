<div align="center">

# ayugram-rich-notify

**Telegram Bot API 10.1–10.5 (`sendRichMessage`) + Pillow 2x Retina 零浏览器单气泡美化通知模版**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](#快速开始-3-分钟接入)
[![Pillow Only](https://img.shields.io/badge/Renderer-Pillow%20~15MB%20RAM-10B981)](#核心架构为什么选择-ab-融合方案)
[![AyuGram 7.0+](https://img.shields.io/badge/AyuGram-%3E%3D%20v7.0.1-38BDF8)](#客户端兼容性与三级自动降级)
[![AI Agent Ready](https://img.shields.io/badge/AI%20Agent-AGENTS.md%20%2B%20SKILL.md-A78BFA)](#发给你的-ai-agent-一键抄作业)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B)](LICENSE)

*Zero Chromium · Zero Node.js · Single-Bubble Image + Native HTML Table Fusion · 3-Tier Auto Fallback*

</div>

---

![Before vs After Comparison](docs/assets/hero-ab-comparison.png)

> **解决什么问题？**
> 在 Telegram 中推送运维巡检、AI 日报、监控告警时，传统的 `<pre>` 等宽代码块会因 **中文全角（≈1.67 字符宽）与 Emoji（≈2.2 字符宽）** 导致表格永远错位；而 `sendPhoto` 的 `caption` 上限仅有 `1,024` 字符，长明细被迫拆成多条刷屏消息。
>
> **A + B 融合方案** 用 **~15 MB 内存纯 Pillow** 出 1280px 高清仪表盘图（**方案 A**），再通过 Bot API 10.5 **`sendRichMessage`** 将图片与原生 `<table bordered striped compact>` / `<details>` 折叠抽屉缝合进 **同一条消息气泡**（**方案 B**），并内置全自动三级降级，保证任何情况下都不丢告警。

---

## 发给你的 AI Agent 一键抄作业

想把这套推送效果直接套用到你自己的服务器脚本、家庭实验室（Homelab）、Docker 监控或 AI 自动化任务中？把下面这段提示词直接发给 **Claude Code / Codex / Cursor / Antigravity / Pi / OpenClaw**：

```text
请读取并参考仓库 https://github.com/SHZXZ/ayugram-rich-notify 中的 AGENTS.md、SKILL.md、tg_notify.py 和 tg_card_renderer.py，帮我把当前项目/脚本里的 Telegram 通知升级为「A+B 单气泡融合」架构：

1. 将核心脚本 tg_notify.py 与 tg_card_renderer.py 集成到我的项目中（仅依赖 Python 3 标准库 + Pillow，不引入无头浏览器），Bot 凭据严格从 ~/.config/telegram-notify.env (0600) 或现有安全环境变量加载，绝不硬编码 Token/ChatID；
2. 先审计我现有的 Telegram 推送逻辑与阈值规则，完整保留原有触发条件、去重冷却与安全告警策略，不要漏报；
3. 按「方案 A」设计 1280px 2x Retina Midnight-Slate 仪表盘卡片 JSON（kpis / bar_table / status_table / kv_grid，若含摄像头/图表抓拍则用 render_vision_card 包裹成高危告警横幅）；
4. 按「方案 B」编写严格符合 Bot API 10.5 白名单的 RICH_HTML（使用 <table bordered striped compact> 展示核心对照，长日志放入 <details><summary> 折叠抽屉，严禁使用 div/span/style=，所有单元格字符串必须 html.escape()）；
5. 通过 notify(rich_html, file_path=card_png, parse_mode="RICH_HTML") 实现「单气泡图文融合」发送，并保留 4xx 自动降级到 sendPhoto + 纯文本 sendMessage 的兜底能力；
6. 最后先离线运行生成示例图验证无乱码与错位，再通过 --check 确认配置就绪。
```

---

## AyuGram 单气泡实效示意图

![AyuGram Single Bubble Preview](docs/assets/demo-ayugram-bubble-preview.png)

**单气泡内部的双层分工：**
- **顶部视觉锚点（方案 A · `<img src="tg://photo?id=card"/>`）**：使用 Pillow 纯矢量绘制圆角 KPI 卡、渐变比例条、状态胶囊、斑马纹表格，或用 `render_vision_card()` 为任意安防抓拍图套上风险横幅与多行 AI 摘要框。
- **底部原生 HTML（方案 B · `sendRichMessage` `RICH_HTML`）**：支持真原生表格 `<table bordered striped compact>`（文字可直接长按复制、全局搜索）、可折叠/默认展开抽屉 `<details>` / `<details open>`，单条容量高达 **`31,500` 字符**，告别 `1,024` 字符硬截断。

---

## 场景效果展示（全合成无隐私示例）

本仓库 `examples/` 目录内置三个可直接离线出图的完整示例脚本，展示不同推送场景的 A+B 视觉效果：

### 1. 服务器与边缘集群健康巡检 (`examples/01_server_health_ab.py`)
`kpis` 概览卡 + `bar_table` 存储卷容量分布 + `status_table` 守护进程状态。

<img src="docs/assets/demo-server-health-2x.png" alt="Server Health 2x Demo" width="760" />

```bash
python3 examples/01_server_health_ab.py --output-dir ./out
# 配置好 ~/.config/telegram-notify.env 后追加 --send 即可推送单气泡真实效果
```

### 2. DevOps 与 AI Agent 自动化日报 (`examples/02_daily_digest_ab.py`)
任务成功率 + Token 花费占比 `bar_table` + `kv_grid` 双列摘要栅格。

<img src="docs/assets/demo-daily-digest-2x.png" alt="Daily Digest 2x Demo" width="760" />

```bash
python3 examples/02_daily_digest_ab.py --output-dir ./out
```

### 3. 智能安防 · AI 视觉越界告警横幅 (`examples/03_vision_security_alert_ab.py`)
通过 `render_vision_card()` 将任意抓拍图/四宫格监控帧包裹成带警报色阶徽章与 AI 研判摘要的高危横幅（支持自适应 JPEG 体积压缩上限）。

<img src="docs/assets/demo-vision-alert-2x.png" alt="Vision Security Alert 2x Demo" width="760" />

```bash
python3 examples/03_vision_security_alert_ab.py --output-dir ./out
```

---

## 核心架构：为什么选择 A+B 融合方案

| 维度 | 传统 `<pre>` + `sendPhoto` | Headless Chromium / Playwright | **本模版 (Pillow 2x + Bot API 10.5)** |
| :--- | :--- | :--- | :--- |
| **中英数字对齐** | CJK 1.67x 宽度必错位 | 完美对齐 | **Pillow 精确像素坐标，100% 零错位** |
| **运行时内存** | ~10 MB | 400 – 800 MB+（易 OOM） | **~15 MB 峰值内存，stdlib + Pillow** |
| **出图延迟** | 无 | 2 – 6 秒 | **~300 毫秒** |
| **气泡形态** | 图片 + 文字拆分两条消息 | 纯图片，文字不可选中/搜索 | **单气泡图文融合，表格可复制可搜索** |
| **长日志承载** | `caption` 限 1,024 字符 | 必须截断或再发多条 | **`31,500` 字符 + `<details>` 抽屉折叠** |
| **旧客户端兼容** | 纯文本兜底 | 仅图片 | **3 级自动降级，告警零丢失** |

---

## 快速开始（3 分钟接入）

### 1. 克隆仓库并安装唯一依赖 `Pillow`

```bash
git clone https://github.com/SHZXZ/ayugram-rich-notify.git
cd ayugram-rich-notify
pip install -r requirements.txt
```

> **Linux 服务器字体提示**：Debian/Ubuntu 推荐安装 `sudo apt-get install -y fonts-noto-cjk`，可避免中文变成方块（`□`）。macOS 默认自带 PingFang SC，Windows 默认自带微软雅黑，也支持环境变量 `TG_CARD_FONT_BOLD` / `TG_CARD_FONT_REGULAR` / `TG_CARD_FONT_MONO` 指定字体路径。

### 2. 配置凭据（仅本地读取，严禁提交 Git）

```bash
mkdir -p ~/.config
cp telegram-notify.env.example ~/.config/telegram-notify.env
chmod 600 ~/.config/telegram-notify.env
# 填入你的 TELEGRAM_BOT_TOKEN 与 TELEGRAM_CHAT_ID
# 如处于需代理访问 api.telegram.org 的网络环境，按需填写 TELEGRAM_PROXY=http://127.0.0.1:7890
```

先只读自检连通性与 Bot 身份（不会发消息打扰聊天）：

```bash
python3 tg_notify.py --check --json
```

### 3. 一行 CLI 推送 A+B 单气泡消息

```bash
# 1) 根据 JSON 规格渲染 2x 高清仪表盘卡
python3 tg_card_renderer.py -i spec.json -o /tmp/card_2x.png

# 2) 将卡片与 Rich HTML 缝合进同一条气泡推送
cat <<'HTML' | python3 tg_notify.py --file /tmp/card_2x.png --rich-html
<h3>每日巡检报告</h3>
<table bordered striped compact>
  <thead><tr><th align="left">服务</th><th align="center">状态</th><th align="right">延迟</th></tr></thead>
  <tbody>
    <tr><td>API Gateway</td><td align="center"><b>OK</b></td><td align="right">12 ms</td></tr>
    <tr><td>PostgreSQL</td><td align="center"><b>OK</b></td><td align="right">3.1 ms</td></tr>
  </tbody>
</table>
<details><summary>展开详细日志</summary><p>All health probes passed.</p></details>
HTML
```

### 4. Python 代码直接调用

```python
from tg_card_renderer import render_card
from tg_notify import notify

spec = {
    "theme": "good",
    "title": "Backup Completed",
    "subtitle": "node-01 · Daily Snapshot",
    "badge": {"text": "SUCCESS", "tone": "good"},
    "kpis": [
        {"label": "Duration", "value": "18.4 s", "note": "Fast incremental", "tone": "good"},
        {"label": "Uploaded", "value": "1.42 GB", "note": "Deduplicated 4.1x", "tone": "info"},
    ],
    "sections": [],
}

card_path = render_card(spec, "/tmp/backup_card.png")
rich_html = "<h3>快照校验通过</h3><p>SHA-256 校验与异地同步均已完成。</p>"
message_ids = notify(rich_html, file_path=card_path, parse_mode="RICH_HTML")
```

### 5. Systemd 定时任务范例

```ini
# /etc/systemd/system/ops-daily-digest.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /opt/ayugram-rich-notify/examples/01_server_health_ab.py --output-dir /tmp/tg-cards --send
```

---

## 客户端兼容性与三级自动降级

`tg_notify.py` 针对不同客户端能力与接口限制内置了全自动 **3 级降级链**，确保关键告警 **100% 送达不丢失**：

| 降级层级 | 调用方法 | 呈现效果 | 触发条件 |
| :--- | :--- | :--- | :--- |
| **Tier 1（最佳）** | `sendRichMessage` (multipart `attach://card`) | **单气泡图文融合**：顶部 2x 卡片 + 底部原生表格与折叠抽屉（**AyuGram Desktop `>= v7.0.1`**, 推荐 `v7.2.9+` 原生完整渲染） | 默认首发路径 |
| **Tier 2** | `sendPhoto` + `sendRichMessage` (JSON) | 拆分为图片气泡 + Rich HTML 气泡 | `sendRichMessage` multipart 附件接口失败时自动回退 |
| **Tier 3（兜底）** | `sendMessage` (Plaintext) | `strip_html_fallback()` 自动剥离标签为 `col1 \| col2 \| col3` 纯文本分段发送（兼容所有官方/第三方客户端） | 目标桥接/接口拒绝 `sendRichMessage` 返回 `400` 时自动触发 |

---

## 仓库文件结构

| 文件 / 目录 | 说明 |
| :--- | :--- |
| [`tg_notify.py`](tg_notify.py) | 零三方依赖轻量级发送器 CLI + Python API（`sendRichMessage` 图文融合、代理故障转移、429 退避、三级降级） |
| [`tg_card_renderer.py`](tg_card_renderer.py) | 纯 Pillow 1280px 2x 仪表盘 (`render_card`) 与视觉横幅包装器 (`render_vision_card`) |
| [`AGENTS.md`](AGENTS.md) | 面向 AI 编程助手的详尽集成指南（HTML 标签白名单、JSON Spec、避坑清单） |
| [`SKILL.md`](SKILL.md) | 标准 Agent Skill 定义文件（可直接放进 `~/.agents/skills/` 使用） |
| [`telegram-notify.env.example`](telegram-notify.env.example) | 脱敏环境变量示例文件（支持可选代理与自定义字体路径） |
| [`examples/`](examples/) | 3 个可离线运行的全合成场景 Demo + README 展示图生成脚本 |
| [`tests/`](tests/) | 离线单元测试（覆盖卡片渲染、单气泡 multipart 构造、400 三级降级与 429 重试） |

---

## 本地测试与重新生成展示图

```bash
python3 -m unittest discover -s tests -v
python3 examples/generate_readme_showcase.py
```

## License

[MIT License](LICENSE)
