#!/usr/bin/env python3
"""Offline unit tests for tg_card_renderer and tg_notify (zero network access)."""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import tg_card_renderer as renderer
import tg_notify as notifier


class TestCardRenderer(unittest.TestCase):
    def test_render_card_all_section_types(self) -> None:
        spec = {
            "theme": "good",
            "title": "Test Cluster Health",
            "subtitle": "node-01 · 2026-12-07 08:00",
            "badge": {"text": "OK", "tone": "good"},
            "kpis": [
                {"label": "CPU", "value": "18%", "note": "Idle", "tone": "good"},
                {"label": "MEM", "value": "32 GB", "note": "64 GB", "tone": "info"},
            ],
            "sections": [
                {
                    "kind": "bar_table",
                    "title": "Volumes",
                    "columns": ["Mount", "Used", "Share", "Note"],
                    "rows": [{"label": "/data", "value": "500 GB", "ratio": 0.5, "pct": "50.0%", "note": "Normal", "tone": "good"}],
                },
                {
                    "kind": "status_table",
                    "title": "Services",
                    "columns": ["Unit", "State", "Latency", "Detail"],
                    "rows": [{"name": "api", "status": "ACTIVE", "meta": "4 ms", "detail": "Healthy", "tone": "good"}],
                },
                {
                    "kind": "kv_grid",
                    "title": "Summary",
                    "rows": [
                        {"key": "Backup", "value": "OK", "tone": "good"},
                        {"key": "Alerts", "value": "0", "tone": "info"},
                    ],
                },
            ],
            "footer_left": "Synthetic Unit Test",
        }
        with tempfile.TemporaryDirectory() as tmp:
            out_png = Path(tmp) / "card.png"
            res = renderer.render_card(spec, out_png)
            self.assertEqual(res, out_png)
            self.assertTrue(out_png.is_file())
            with Image.open(out_png) as im:
                self.assertEqual(im.width, 1280)
                self.assertGreater(im.height, 700)

    def test_render_vision_card_png_and_capped_jpeg(self) -> None:
        src = Image.new("RGB", (960, 540), "#1E293B")
        buf = io.BytesIO()
        src.save(buf, format="PNG")
        raw_bytes = buf.getvalue()

        spec = {
            "theme": "bad",
            "title": "Security Vision Alert",
            "subtitle": "CAM-01 · 2026-12-07 02:14",
            "badge": {"text": "HIGH RISK", "tone": "bad"},
            "summary": "Synthetic alert banner wrapping test with multiple words to ensure wrapping calculates box height cleanly.",
        }
        with tempfile.TemporaryDirectory() as tmp:
            out_png = Path(tmp) / "vision.png"
            out_jpg = Path(tmp) / "vision.jpg"
            renderer.render_vision_card(spec, raw_bytes, out_png)
            renderer.render_vision_card(spec, raw_bytes, out_jpg, max_jpeg_kb=180)
            self.assertLessEqual(out_jpg.stat().st_size, 180 * 1024)
            with Image.open(out_png) as im:
                self.assertEqual(im.width, 1280)
                self.assertGreater(im.height, 800)


class TestTgNotify(unittest.TestCase):
    def test_strip_html_fallback_preserves_table_readability(self) -> None:
        rich = (
            "<h3>Status &amp; Limits</h3>"
            "<table bordered><tr><th>Key</th><th>Val</th></tr>"
            "<tr><td>Disk</td><td>&lt; 80%</td></tr></table>"
            "<details><summary>Logs</summary><p>Done</p></details>"
        )
        plain = notifier.strip_html_fallback(rich)
        self.assertIn("Status & Limits", plain)
        self.assertIn("Key | Val", plain)
        self.assertIn("Disk | < 80%", plain)
        self.assertNotIn("<table", plain)

    def test_proxy_candidates_empty_direct_and_override(self) -> None:
        env = {"TELEGRAM_PROXY": "http://proxy-a.local:8080", "TELEGRAM_FALLBACK_PROXY": "http://proxy-b.local:8080"}
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertEqual(notifier.proxy_candidates({}), [])
            self.assertEqual(
                notifier.proxy_candidates(env, cli_proxy="http://cli.local:3128"),
                ["http://cli.local:3128", "http://proxy-a.local:8080", "http://proxy-b.local:8080"],
            )

    def test_single_bubble_multipart_payload(self) -> None:
        calls: list[tuple[str, bytes | None, str | None]] = []

        def fake_req(token, method, proxies, data=None, content_type=None, timeout=30.0):
            calls.append((method, data, content_type))
            return {"ok": True, "result": {"message_id": 777}}

        with tempfile.TemporaryDirectory() as tmp:
            img_path = Path(tmp) / "card.png"
            Image.new("RGB", (64, 64), "#10B981").save(img_path, format="PNG")
            with mock.patch.object(notifier, "telegram_request", side_effect=fake_req):
                mids = notifier.send_rich_message(
                    "dummy-token",
                    "123456",
                    "<h3>Report</h3>",
                    "RICH_HTML",
                    [],
                    30.0,
                    embed_file=img_path,
                )
        self.assertEqual(mids, [777])
        self.assertEqual(len(calls), 1)
        method, data, ctype = calls[0]
        self.assertEqual(method, "sendRichMessage")
        self.assertIsNotNone(data)
        self.assertTrue(ctype and ctype.startswith("multipart/form-data; boundary="))
        assert data is not None
        self.assertIn(b'tg://photo?id=card', data)
        self.assertIn(b'attach://card', data)
        self.assertIn(b'\x89PNG\r\n\x1a\n', data)

    def test_three_tier_degradation_on_http_400(self) -> None:
        methods_called: list[str] = []

        def fake_req(token, method, proxies, data=None, content_type=None, timeout=30.0):
            methods_called.append(method)
            if method == "sendRichMessage":
                raise RuntimeError("http_400:Bad Request: unsupported method")
            if method == "sendPhoto":
                return {"ok": True, "result": {"message_id": 101}}
            if method == "sendMessage":
                return {"ok": True, "result": {"message_id": 102}}
            raise AssertionError(f"Unexpected method {method}")

        with tempfile.TemporaryDirectory() as tmp:
            img_path = Path(tmp) / "card.png"
            Image.new("RGB", (32, 32), "#38BDF8").save(img_path, format="PNG")
            with mock.patch.object(notifier, "telegram_request", side_effect=fake_req):
                mids = notifier.send_rich_message(
                    "dummy-token",
                    "123456",
                    "<h3>Alert</h3><table><tr><td>Disk</td><td>82%</td></tr></table>",
                    "RICH_HTML",
                    [],
                    30.0,
                    embed_file=img_path,
                )
        self.assertEqual(methods_called, ["sendRichMessage", "sendPhoto", "sendRichMessage", "sendMessage"])
        self.assertEqual(mids, [101, 102])

    def test_fused_bubble_does_not_drop_content_over_limit(self) -> None:
        calls: list[tuple[str, bytes | None, str | None]] = []

        def fake_req(token, method, proxies, data=None, content_type=None, timeout=30.0):
            calls.append((method, data, content_type))
            return {"ok": True, "result": {"message_id": len(calls)}}

        filler = "x" * (notifier.MAX_RICH_LEN + 500)
        content = "<p>" + filler + "</p>"
        with tempfile.TemporaryDirectory() as tmp:
            img_path = Path(tmp) / "card.png"
            Image.new("RGB", (32, 32), "#38BDF8").save(img_path, format="PNG")
            with mock.patch.object(notifier, "telegram_request", side_effect=fake_req):
                mids = notifier.send_rich_message(
                    "dummy-token", "123456", content, "RICH_HTML", [], 30.0, embed_file=img_path
                )
        self.assertEqual(len(calls), 2)
        self.assertEqual(mids, [1, 2])
        self.assertEqual(calls[0][0], "sendRichMessage")
        self.assertIn(b"tg://photo?id=card", calls[0][1] or b"")
        self.assertEqual(calls[1][0], "sendRichMessage")
        self.assertIsNotNone(calls[1][2])
        self.assertTrue((calls[1][2] or "").startswith("application/json"))
        # Both parts together must carry the full original content (no silent truncation).
        import json as _json
        import re as _re

        match = _re.search(rb'"html":\s*("(?:[^"\\]|\\.)*")', calls[0][1] or b"")
        self.assertIsNotNone(match)
        first_html = _json.loads((match.group(1) if match else b'""').decode("utf-8"))
        second_html = _json.loads((calls[1][1] or b"{}").decode("utf-8"))["rich_message"]["html"]
        self.assertEqual((first_html + second_html).count("x"), filler.count("x"))
        self.assertTrue(first_html.startswith('<img src="tg://photo?id=card"/>'))
        self.assertFalse(second_html.startswith('<img'))

    def test_photo_failure_still_delivers_text_via_plaintext_fallback(self) -> None:
        methods_called: list[str] = []

        def fake_req(token, method, proxies, data=None, content_type=None, timeout=30.0):
            methods_called.append(method)
            if method in ("sendRichMessage", "sendPhoto"):
                raise RuntimeError("http_400:Bad Request: payload rejected")
            if method == "sendMessage":
                return {"ok": True, "result": {"message_id": 900}}
            raise AssertionError(f"Unexpected method {method}")

        with tempfile.TemporaryDirectory() as tmp:
            img_path = Path(tmp) / "card.png"
            Image.new("RGB", (32, 32), "#F43F5E").save(img_path, format="PNG")
            with mock.patch.object(notifier, "telegram_request", side_effect=fake_req):
                mids = notifier.send_rich_message(
                    "dummy-token", "123456", "<h3>Alert</h3><p>Disk 95%</p>", "RICH_HTML", [], 30.0, embed_file=img_path
                )
        self.assertEqual(mids, [900])
        self.assertEqual(methods_called, ["sendRichMessage", "sendPhoto", "sendRichMessage", "sendMessage"])

    def test_split_chunks_never_cuts_inside_an_html_tag(self) -> None:
        row = "<tr><td>" + ("a" * 120) + "</td><td>ok</td></tr>"
        table = "<table>" + (row * 30) + "</table>"
        chunks = notifier.split_chunks(table, limit=400)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertEqual(chunk.count("<"), chunk.count(">"))
            self.assertNotIn("<td", chunk[-4:])

    def test_http_429_retry_after_respected(self) -> None:
        class _Headers(dict):
            pass

        err = urllib.error.HTTPError(
            url="https://api.telegram.org/botx/getMe",
            code=429,
            msg="Too Many Requests",
            hdrs=_Headers({"Retry-After": "1"}),
            fp=io.BytesIO(json.dumps({"ok": False, "parameters": {"retry_after": 1}}).encode("utf-8")),
        )

        class _OkResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'{"ok": true, "result": {"username": "demo_bot"}}'

        opener = mock.MagicMock()
        opener.open.side_effect = [err, _OkResp()]

        with mock.patch.object(notifier, "_build_opener", return_value=opener):
            with mock.patch.object(notifier.time, "sleep") as sleep_mock:
                res = notifier.telegram_request("dummy", "getMe", [])
        self.assertTrue(res["ok"])
        sleep_mock.assert_called_once_with(1)


if __name__ == "__main__":
    unittest.main()
