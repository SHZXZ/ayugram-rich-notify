#!/usr/bin/env python3
"""Lightweight standalone Telegram Bot API 10.1–10.5 A+B notifier (stdlib-only).

Supports:
  - Single-bubble rich media fusion: <img src="tg://photo?id=card"/> + attach://card
  - Bot API 10.1+ sendRichMessage (RICH_HTML / RICH_MARKDOWN, 31,500-char chunks)
  - Automatic 3-tier degradation:
      sendRichMessage multipart -> sendPhoto + sendRichMessage -> stripped plaintext sendMessage
  - Classic sendMessage / sendPhoto / sendDocument modes
  - Optional HTTP proxy & fallback proxy (direct connection by default)
  - HTTP 429 Retry-After backoff

CLI examples:
  tg_notify.py --check
  tg_notify.py "Plain alert message"
  tg_notify.py --rich-html "<h3>Daily Report</h3><table bordered striped compact>...</table>"
  tg_notify.py --file card_2x.png --rich-html "<h3>Health</h3><details><summary>Details</summary>...</details>"
"""
from __future__ import annotations

import argparse
import html
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

DEFAULT_ENV_PATH = Path.home() / ".config/telegram-notify.env"
DEFAULT_PROXY = ""
DEFAULT_FALLBACK_PROXY = ""
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
MAX_TEXT_LEN = 4000
MAX_CAPTION_LEN = 1000
MAX_RICH_LEN = 31500
RICH_MODES = {"RICH_HTML", "RICH_MARKDOWN"}

HTML_TAG_RE = re.compile(r"<[^>]+>")


def load_dotenv(path: Path) -> dict[str, str]:
    """Load key=value pairs from an env file without mutating os.environ."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    return values


def resolve_chat_id(env: dict[str, str], override: str | None = None) -> str:
    """Resolve a numeric Telegram chat ID from override, environment, or env file."""
    for candidate in (
        override or "",
        os.environ.get("TELEGRAM_CHAT_ID", ""),
        env.get("TELEGRAM_CHAT_ID", ""),
        os.environ.get("TELEGRAM_HOME_CHANNEL", ""),
        env.get("TELEGRAM_HOME_CHANNEL", ""),
    ):
        val = candidate.strip()
        if val and val.lstrip("-").isdigit():
            return val
    allowed = os.environ.get("TELEGRAM_ALLOWED_USERS") or env.get("TELEGRAM_ALLOWED_USERS") or ""
    for item in allowed.replace(";", ",").split(","):
        cand = item.strip()
        if cand and cand.lstrip("-").isdigit():
            return cand
    return ""


def proxy_candidates(env: dict[str, str], cli_proxy: str | None = None) -> list[str]:
    """Return deduplicated non-empty proxy URLs in priority order (empty = direct)."""
    seen: set[str] = set()
    out: list[str] = []
    for raw in (
        cli_proxy or "",
        os.environ.get("TELEGRAM_PROXY", ""),
        env.get("TELEGRAM_PROXY", ""),
        DEFAULT_PROXY,
        os.environ.get("TELEGRAM_FALLBACK_PROXY", ""),
        env.get("TELEGRAM_FALLBACK_PROXY", ""),
        DEFAULT_FALLBACK_PROXY,
    ):
        val = raw.strip()
        if val and val not in seen:
            seen.add(val)
            out.append(val)
    return out


def _find_safe_cut(text: str, limit: int) -> int:
    """Return a cut index <= limit that never lands inside an HTML tag.

    Prefers the last newline outside a tag in the second half of the window,
    then the last complete tag boundary; falls back to a hard cut at `limit`
    (plain text) or the legacy newline behaviour when a '<' is left unclosed.
    """
    if limit <= 0:
        return 0
    lower = limit // 2
    in_tag = False
    tag_start = 0
    last_newline = -1
    last_tag_end = -1
    for i in range(min(len(text), limit)):
        ch = text[i]
        if ch == "<":
            in_tag = True
            tag_start = i
        elif ch == ">" and in_tag:
            in_tag = False
            tag = text[tag_start:i + 1]
            # Prefer boundaries after a closing or self-closing tag so chunks stay well-formed.
            if (tag.startswith("</") or tag.endswith("/>")) and i + 1 >= lower:
                last_tag_end = i + 1
        elif ch == "\n" and not in_tag and i >= lower:
            last_newline = i
    if in_tag:
        cut = text.rfind("\n", 0, limit)
        return cut if cut >= lower else limit
    if last_newline >= 0:
        return last_newline
    if last_tag_end >= 0:
        return last_tag_end
    return limit


def split_chunks(text: str, limit: int = MAX_TEXT_LEN) -> list[str]:
    """Split text into chunks of at most `limit` characters, preferring newline boundaries."""
    text = text.strip()
    if len(text) <= limit:
        return [text]
    chunks: list[str] = []
    remaining = text
    while len(remaining) > limit:
        cut = _find_safe_cut(remaining, limit)
        if cut <= 0:
            cut = limit
        chunks.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip("\n")
    if remaining:
        chunks.append(remaining)
    return chunks


def encode_multipart(fields: dict[str, str], file_field: str, file_path: Path) -> tuple[bytes, str]:
    """Build an RFC 7578 multipart/form-data payload for text fields + one file."""
    boundary = f"----tgnotify{uuid.uuid4().hex}"
    body = bytearray()
    for name, value in fields.items():
        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        body.extend(value.encode("utf-8"))
        body.extend(b"\r\n")
    mime_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'.encode("utf-8")
    )
    body.extend(f"Content-Type: {mime_type}\r\n\r\n".encode("utf-8"))
    body.extend(file_path.read_bytes())
    body.extend(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def _build_opener(proxy: str | None) -> urllib.request.OpenerDirector:
    if proxy:
        return urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    return urllib.request.build_opener()


def _parse_retry_after(exc: urllib.error.HTTPError, body: str) -> int:
    header_val = exc.headers.get("Retry-After") if exc.headers else None
    if header_val and header_val.strip().isdigit():
        return min(max(1, int(header_val.strip())), 10)
    try:
        parsed = json.loads(body)
        val = parsed.get("parameters", {}).get("retry_after")
        if isinstance(val, (int, float)) and val > 0:
            return min(max(1, int(val)), 10)
    except Exception:
        pass
    return 2


def telegram_request(
    token: str,
    method: str,
    proxies: list[str] | list[str | None],
    data: bytes | None = None,
    content_type: str | None = None,
    timeout: float = 30.0,
) -> dict:
    """Call a Telegram Bot API method with proxy/direct failover and 429 Retry-After handling."""
    url = f"https://api.telegram.org/bot{token}/{method}"
    targets: list[str | None] = list(proxies) if proxies else [None]
    last_error = "unknown_error"
    rate_limit_waited = False

    for attempt in range(2):
        for proxy in targets:
            opener = _build_opener(proxy)
            headers = {"Content-Type": content_type} if content_type else {}
            req = urllib.request.Request(
                url,
                data=data,
                headers=headers,
                method="POST" if data is not None else "GET",
            )
            try:
                with opener.open(req, timeout=timeout) as resp:
                    payload = json.loads(resp.read().decode("utf-8", errors="replace"))
                if payload.get("ok"):
                    return payload
                desc = str(payload.get("description") or "api_rejected")[:180]
                last_error = f"telegram_rejected:{desc}"
                raise RuntimeError(last_error)
            except urllib.error.HTTPError as exc:
                body = ""
                try:
                    body = exc.read().decode("utf-8", errors="replace")[:220]
                except Exception:
                    pass
                last_error = f"http_{exc.code}:{body}"
                if exc.code == 429:
                    if not rate_limit_waited and attempt == 0:
                        time.sleep(_parse_retry_after(exc, body))
                        rate_limit_waited = True
                        break
                    raise RuntimeError(last_error) from None
                if 400 <= exc.code < 500:
                    raise RuntimeError(last_error) from None
            except RuntimeError:
                raise
            except Exception as exc:
                last_error = type(exc).__name__
        if attempt == 0 and not rate_limit_waited:
            time.sleep(1.5)
    raise RuntimeError(last_error)


def strip_html_fallback(text: str) -> str:
    """Convert Rich HTML / HTML into readable plain text for legacy client fallback."""
    normalized = re.sub(
        r"</?(?:tr|p|h[1-6]|li|hr|br|summary|footer|details|table|blockquote)[^>]*>",
        "\n",
        text,
        flags=re.I,
    )
    normalized = re.sub(r"</(?:td|th)>", " | ", normalized, flags=re.I)
    plain = html.unescape(HTML_TAG_RE.sub("", normalized))
    plain = re.sub(r"[ \t]+\n", "\n", plain)
    plain = re.sub(r"\n{3,}", "\n\n", plain)
    return plain.strip()


def send_text_chunk(
    token: str,
    chat_id: str,
    chunk: str,
    proxies: list[str],
    parse_mode: str | None,
    disable_preview: bool,
    timeout: float,
) -> dict:
    """Send a classic sendMessage chunk, falling back to plain text on entity parse 400."""
    form: dict[str, str] = {"chat_id": chat_id, "text": chunk}
    if parse_mode:
        form["parse_mode"] = parse_mode
    if disable_preview:
        form["disable_web_page_preview"] = "true"
    try:
        return telegram_request(
            token,
            "sendMessage",
            proxies,
            data=urllib.parse.urlencode(form).encode("utf-8"),
            content_type="application/x-www-form-urlencoded",
            timeout=timeout,
        )
    except RuntimeError as exc:
        if parse_mode and ("can't parse entities" in str(exc).lower() or "http_400" in str(exc).lower()):
            fallback_form = {
                "chat_id": chat_id,
                "text": strip_html_fallback(chunk) if parse_mode.upper() == "HTML" else chunk,
            }
            if disable_preview:
                fallback_form["disable_web_page_preview"] = "true"
            return telegram_request(
                token,
                "sendMessage",
                proxies,
                data=urllib.parse.urlencode(fallback_form).encode("utf-8"),
                content_type="application/x-www-form-urlencoded",
                timeout=timeout,
            )
        raise


def _send_rich_chunks(
    token: str,
    chat_id: str,
    content: str,
    mode: str,
    proxies: list[str],
    timeout: float,
) -> list[int]:
    """Send Rich HTML/Markdown text chunks via sendRichMessage, degrading to plaintext on 400."""
    field_key = "markdown" if mode.upper() == "RICH_MARKDOWN" else "html"
    message_ids: list[int] = []
    for chunk in split_chunks(content, limit=MAX_RICH_LEN):
        if not chunk:
            continue
        req_body = json.dumps(
            {
                "chat_id": chat_id,
                "rich_message": {field_key: chunk},
            },
            ensure_ascii=False,
        ).encode("utf-8")
        try:
            payload = telegram_request(
                token,
                "sendRichMessage",
                proxies,
                data=req_body,
                content_type="application/json",
                timeout=timeout,
            )
            mid = payload.get("result", {}).get("message_id")
            if isinstance(mid, int):
                message_ids.append(mid)
        except RuntimeError as exc:
            # Tier 3 fallback: strip HTML to clean plaintext via classic sendMessage
            if "http_400" in str(exc).lower() or "telegram_rejected" in str(exc).lower():
                fallback_text = strip_html_fallback(chunk) if field_key == "html" else chunk
                for sub in split_chunks(fallback_text, limit=MAX_TEXT_LEN):
                    if not sub:
                        continue
                    p2 = send_text_chunk(token, chat_id, sub, proxies, None, True, timeout)
                    m2 = p2.get("result", {}).get("message_id")
                    if isinstance(m2, int):
                        message_ids.append(m2)
            else:
                raise
    return message_ids


def send_rich_message(
    token: str,
    chat_id: str,
    content: str,
    mode: str,
    proxies: list[str],
    timeout: float,
    embed_file: Path | None = None,
) -> list[int]:
    """Send Bot API 10.1+ sendRichMessage (HTML or Markdown) with optional single-bubble photo fusion."""
    field_key = "markdown" if mode.upper() == "RICH_MARKDOWN" else "html"
    message_ids: list[int] = []

    if embed_file is not None and embed_file.suffix.lower() in IMAGE_SUFFIXES:
        media_id = "card"
        prefix = ""
        if field_key == "html" and "tg://photo?id=" not in content:
            prefix = f'<img src="tg://photo?id={media_id}"/>\n'
        elif field_key == "markdown" and "tg://photo?id=" not in content:
            prefix = f"![](tg://photo?id={media_id})\n\n"
        first_part = content
        rest = ""
        if len(prefix) + len(content) > MAX_RICH_LEN:
            cut = _find_safe_cut(content, MAX_RICH_LEN - len(prefix))
            if cut <= 0:
                cut = max(0, MAX_RICH_LEN - len(prefix))
            first_part = content[:cut].rstrip()
            rest = content[cut:].lstrip("\n")
        rich_obj = {
            field_key: prefix + first_part,
            "media": [
                {
                    "id": media_id,
                    "media": {"type": "photo", "media": f"attach://{media_id}"},
                }
            ],
        }
        fields = {
            "chat_id": chat_id,
            "rich_message": json.dumps(rich_obj, ensure_ascii=False),
        }
        body, ctype = encode_multipart(fields, media_id, embed_file)
        try:
            payload = telegram_request(
                token,
                "sendRichMessage",
                proxies,
                data=body,
                content_type=ctype,
                timeout=max(timeout, 45.0),
            )
            mid = payload.get("result", {}).get("message_id")
            if isinstance(mid, int):
                message_ids.append(mid)
            if rest:
                message_ids.extend(_send_rich_chunks(token, chat_id, rest, mode, proxies, timeout))
            return message_ids
        except RuntimeError:
            # Tier 2 fallback: separate sendPhoto, then continue to rich text (with Tier 3 plaintext guard).
            # An image failure must never block the text alert from being delivered.
            try:
                p_body, p_ctype = encode_multipart({"chat_id": chat_id}, "photo", embed_file)
                p_resp = telegram_request(
                    token,
                    "sendPhoto",
                    proxies,
                    data=p_body,
                    content_type=p_ctype,
                    timeout=max(timeout, 45.0),
                )
                pmid = p_resp.get("result", {}).get("message_id")
                if isinstance(pmid, int):
                    message_ids.append(pmid)
            except RuntimeError:
                pass
        # Tier 2/3 text delivery (always runs when the fused bubble failed)
        message_ids.extend(_send_rich_chunks(token, chat_id, content, mode, proxies, timeout))
        return message_ids

    message_ids.extend(_send_rich_chunks(token, chat_id, content, mode, proxies, timeout))
    return message_ids


def _dispatch_notification(
    token: str,
    chat_id: str,
    proxies: list[str],
    text: str,
    *,
    file_path: Path | None = None,
    caption: str | None = None,
    parse_mode: str | None = None,
    split_photo: bool = False,
    disable_preview: bool = False,
    timeout: float = 30.0,
) -> list[int]:
    is_rich = bool(parse_mode and parse_mode.upper() in RICH_MODES)
    message_ids: list[int] = []

    if is_rich:
        assert parse_mode is not None
        rich_text = (caption if (file_path and caption is not None and not text) else text).strip()
        if file_path is not None:
            if not file_path.is_file():
                raise FileNotFoundError(f"file not found: {file_path}")
            is_image = file_path.suffix.lower() in IMAGE_SUFFIXES
            if split_photo or not is_image:
                method = "sendPhoto" if is_image else "sendDocument"
                file_field = "photo" if is_image else "document"
                body, ctype = encode_multipart({"chat_id": chat_id}, file_field, file_path)
                payload = telegram_request(
                    token,
                    method,
                    proxies,
                    data=body,
                    content_type=ctype,
                    timeout=max(timeout, 45.0),
                )
                mid = payload.get("result", {}).get("message_id")
                if isinstance(mid, int):
                    message_ids.append(mid)
                if rich_text:
                    message_ids.extend(send_rich_message(token, chat_id, rich_text, parse_mode, proxies, timeout))
            else:
                if not rich_text:
                    rich_text = "<p></p>"
                message_ids.extend(
                    send_rich_message(token, chat_id, rich_text, parse_mode, proxies, timeout, embed_file=file_path)
                )
        else:
            if not rich_text:
                raise ValueError("empty message")
            message_ids.extend(send_rich_message(token, chat_id, rich_text, parse_mode, proxies, timeout))
        return message_ids

    if file_path is not None:
        if not file_path.is_file():
            raise FileNotFoundError(f"file not found: {file_path}")
        eff_caption = (caption if caption is not None else text).strip()
        fields: dict[str, str] = {"chat_id": chat_id}
        if eff_caption:
            fields["caption"] = eff_caption[:MAX_CAPTION_LEN]
        if parse_mode:
            fields["parse_mode"] = parse_mode
        is_image = file_path.suffix.lower() in IMAGE_SUFFIXES
        method = "sendPhoto" if is_image else "sendDocument"
        file_field = "photo" if is_image else "document"
        body, ctype = encode_multipart(fields, file_field, file_path)
        payload = telegram_request(
            token,
            method,
            proxies,
            data=body,
            content_type=ctype,
            timeout=max(timeout, 45.0),
        )
        mid = payload.get("result", {}).get("message_id")
        if isinstance(mid, int):
            message_ids.append(mid)
        if eff_caption and len(eff_caption) > MAX_CAPTION_LEN:
            for chunk in split_chunks(eff_caption[MAX_CAPTION_LEN:]):
                p2 = send_text_chunk(token, chat_id, chunk, proxies, parse_mode, disable_preview, timeout)
                m2 = p2.get("result", {}).get("message_id")
                if isinstance(m2, int):
                    message_ids.append(m2)
        return message_ids

    if not text.strip():
        raise ValueError("empty message")
    for chunk in split_chunks(text):
        if not chunk:
            continue
        payload = send_text_chunk(token, chat_id, chunk, proxies, parse_mode, disable_preview, timeout)
        mid = payload.get("result", {}).get("message_id")
        if isinstance(mid, int):
            message_ids.append(mid)
    return message_ids


def notify(
    text: str = "",
    *,
    file_path: str | Path | None = None,
    caption: str | None = None,
    parse_mode: str | None = "RICH_HTML",
    chat_id: str | None = None,
    env_file: str | Path | None = None,
    proxy: str | None = None,
    split_photo: bool = False,
    disable_preview: bool = False,
    timeout: float = 30.0,
) -> list[int]:
    """High-level Python helper for sending an A+B rich notification or classic message."""
    resolved_env_path = Path(env_file or os.environ.get("TG_NOTIFY_ENV") or DEFAULT_ENV_PATH)
    env = load_dotenv(resolved_env_path)
    token = (os.environ.get("TELEGRAM_BOT_TOKEN") or env.get("TELEGRAM_BOT_TOKEN") or "").strip()
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN missing")
    resolved_chat = resolve_chat_id(env, chat_id)
    if not resolved_chat:
        raise ValueError("TELEGRAM_CHAT_ID missing")
    proxies = proxy_candidates(env, proxy)
    fpath = Path(file_path) if file_path is not None else None
    return _dispatch_notification(
        token,
        resolved_chat,
        proxies,
        text,
        file_path=fpath,
        caption=caption,
        parse_mode=parse_mode,
        split_photo=split_photo,
        disable_preview=disable_preview,
        timeout=timeout,
    )


def parse_cli(argv: list[str]) -> argparse.Namespace:
    cleaned = list(argv)
    if cleaned and cleaned[0] == "send":
        cleaned = cleaned[1:]

    parser = argparse.ArgumentParser(
        prog="tg_notify",
        description="Lightweight Telegram Bot API 10.1–10.5 A+B Rich Notifier (stdlib-only)",
    )
    parser.add_argument("--to", default="telegram", help="Target selector ('telegram' or numeric chat_id)")
    parser.add_argument("--chat-id", dest="chat_id", default=None, help="Override target Telegram chat_id")
    parser.add_argument("--env-file", dest="env_file", default=None, help="Override credentials env file path")
    parser.add_argument("--proxy", default=None, help="Optional HTTP proxy URL, e.g. http://127.0.0.1:7890")
    parser.add_argument("--file", dest="file_path", default=None, help="Attach image or document file")
    parser.add_argument("--caption", default=None, help="Optional caption when sending --file")
    parser.add_argument(
        "--parse-mode",
        dest="parse_mode",
        default=None,
        help="Telegram parse mode: HTML, MarkdownV2, RICH_HTML, RICH_MARKDOWN",
    )
    parser.add_argument("--rich-html", action="store_true", help="Shorthand for --parse-mode RICH_HTML")
    parser.add_argument("--rich-markdown", action="store_true", help="Shorthand for --parse-mode RICH_MARKDOWN")
    parser.add_argument("--split-photo", action="store_true", help="Send --file via separate sendPhoto before Rich text")
    parser.add_argument("--disable-preview", action="store_true", help="Disable web link previews")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output compact JSON result")
    parser.add_argument("--check", action="store_true", help="Verify Telegram bot token & proxy via getMe without sending")
    parser.add_argument("--timeout", type=float, default=30.0, help="HTTP timeout in seconds")
    parser.add_argument("message", nargs="*", help="Message body (reads stdin when omitted)")
    return parser.parse_args(cleaned)


def main(argv: list[str] | None = None) -> int:
    args = parse_cli(sys.argv[1:] if argv is None else argv)
    env_path = Path(args.env_file or os.environ.get("TG_NOTIFY_ENV") or DEFAULT_ENV_PATH)
    env = load_dotenv(env_path)
    token = (os.environ.get("TELEGRAM_BOT_TOKEN") or env.get("TELEGRAM_BOT_TOKEN") or "").strip()
    chat_override = args.chat_id or (args.to if args.to and args.to.lstrip("-").isdigit() else None)
    chat_id = resolve_chat_id(env, chat_override)
    proxies = proxy_candidates(env, args.proxy)

    if not token:
        print("tg-notify error: TELEGRAM_BOT_TOKEN missing", file=sys.stderr)
        return 2

    if args.check:
        try:
            payload = telegram_request(token, "getMe", proxies, timeout=args.timeout)
            user = payload.get("result", {})
            out = {
                "ok": True,
                "username": user.get("username"),
                "chat_id_configured": bool(chat_id),
                "proxies": proxies or ["direct"],
            }
            if args.as_json:
                print(json.dumps(out, ensure_ascii=False))
            else:
                print(f"ok username=@{user.get('username')} chat_id_configured={bool(chat_id)}")
            return 0
        except Exception as exc:
            print(f"tg-notify check failed: {exc}", file=sys.stderr)
            return 1

    if not chat_id:
        print("tg-notify error: TELEGRAM_CHAT_ID missing", file=sys.stderr)
        return 2

    effective_pm = args.parse_mode
    if args.rich_html:
        effective_pm = "RICH_HTML"
    elif args.rich_markdown:
        effective_pm = "RICH_MARKDOWN"
    if not effective_pm:
        effective_pm = os.environ.get("TG_PARSE_MODE", "").strip() or env.get("TG_PARSE_MODE", "").strip() or None

    text = " ".join(args.message).strip() if args.message else ""
    if not text and not sys.stdin.isatty():
        text = sys.stdin.read().strip()

    try:
        fpath = Path(args.file_path) if args.file_path else None
        message_ids = _dispatch_notification(
            token,
            chat_id,
            proxies,
            text,
            file_path=fpath,
            caption=args.caption,
            parse_mode=effective_pm,
            split_photo=args.split_photo,
            disable_preview=args.disable_preview,
            timeout=args.timeout,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"tg-notify error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"tg-notify failed: {exc}", file=sys.stderr)
        return 1

    if args.as_json:
        print(json.dumps({"ok": True, "message_ids": message_ids}, ensure_ascii=False))
    else:
        print("notification sent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
