"""
垃圾邮件策略：mail_policy.json 中的违禁词正则 + 发件黑名单。
供 backup 与 Maddy SMTP check 共用。
"""

from __future__ import annotations

import html as html_module
import json
import os
import re
from email.header import decode_header
from email.utils import getaddresses
from pathlib import Path


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def default_mail_policy_path() -> Path:
    return _project_root() / "maddy_data" / "mail_policy.json"


def load_mail_policy(path: Path | str | None = None) -> dict:
    """加载策略 JSON；不存在则返回空规则。"""
    p = Path(path) if path else default_mail_policy_path()
    if not p.is_file():
        return {"forbidden_patterns": [], "sender_blacklist": []}
    try:
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {"forbidden_patterns": [], "sender_blacklist": []}
        data.setdefault("forbidden_patterns", [])
        data.setdefault("sender_blacklist", [])
        return data
    except Exception:
        return {"forbidden_patterns": [], "sender_blacklist": []}


def _decode_payload_bytes(raw: bytes, charset: str | None) -> str:
    if not raw:
        return ""
    seen: set[str] = set()
    order: list[str] = []
    for c in (charset, "utf-8", "gb18030", "gbk", "latin-1"):
        if not c:
            continue
        key = c.lower()
        if key in seen:
            continue
        seen.add(key)
        order.append(c)
    for enc in order:
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", errors="replace")


def _html_to_plain(html: str) -> str:
    if not html:
        return ""
    t = re.sub(r"(?is)<script.*?>.*?</script>", " ", html)
    t = re.sub(r"(?is)<style.*?>.*?</style>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html_module.unescape(t)
    return re.sub(r"\s+", " ", t).strip()


def _plain_snippet_from_message(msg, max_chars: int = 12000) -> str:
    if msg is None:
        return ""
    chunks: list[str] = []

    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            if ctype == "text/plain":
                try:
                    p = part.get_payload(decode=True)
                    if isinstance(p, str) and p.strip():
                        chunks.append(p)
                    elif isinstance(p, bytes) and p:
                        chunks.append(
                            _decode_payload_bytes(p, part.get_content_charset())
                        )
                except Exception:
                    continue
            elif ctype == "text/html" and len("".join(chunks)) < max_chars // 2:
                try:
                    p = part.get_payload(decode=True)
                    if isinstance(p, str) and p.strip():
                        chunks.append(_html_to_plain(p))
                    elif isinstance(p, bytes) and p:
                        chunks.append(
                            _html_to_plain(
                                _decode_payload_bytes(
                                    p, part.get_content_charset()
                                )
                            )
                        )
                except Exception:
                    continue
    else:
        try:
            p = msg.get_payload(decode=True)
            raw = ""
            if isinstance(p, bytes) and p:
                raw = _decode_payload_bytes(p, msg.get_content_charset())
            elif isinstance(p, str) and p.strip():
                raw = p
            if raw:
                if msg.get_content_type() == "text/html":
                    chunks.append(_html_to_plain(raw))
                else:
                    chunks.append(raw)
        except Exception:
            pass
    blob = "\n".join(chunks).strip()
    return blob[:max_chars]


def decoded_subject(msg) -> str:
    subj = msg.get("Subject", "") or ""
    if not subj:
        return ""
    parts = decode_header(subj)
    out: list[str] = []
    for frag, enc in parts:
        if isinstance(frag, bytes):
            out.append(frag.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(frag)
    return "".join(out).strip()


def _sender_emails_lower(msg) -> list[str]:
    out: list[str] = []
    for hdr in ("From", "Sender", "Reply-To", "Return-Path"):
        v = msg.get(hdr)
        if not v:
            continue
        for _name, addr in getaddresses([v]):
            a = (addr or "").strip().lower()
            if a:
                out.append(a)
    return out


def message_sender_in_blacklist(msg, blacklist: list[str]) -> bool:
    if not blacklist:
        return False
    bl = {x.strip().lower() for x in blacklist if x and str(x).strip()}
    for a in _sender_emails_lower(msg):
        if a in bl:
            return True
    return False


def scan_forbidden_keywords(
    msg, patterns: list[dict]
) -> tuple[bool, int | None, str | None]:
    """
    对主题+正文逐条 re.search。
    返回 (命中, 规则 id, 匹配到的 pattern 字符串)。
    """
    text = f"{decoded_subject(msg)}\n{_plain_snippet_from_message(msg)}"
    for item in patterns:
        pid = item.get("id")
        pat_str = (item.get("pattern") or "").strip()
        if not pat_str:
            continue
        try:
            rx = re.compile(pat_str, re.IGNORECASE | re.UNICODE)
        except re.error:
            continue
        if rx.search(text):
            return True, pid if isinstance(pid, int) else None, pat_str
    return False, None, None


def evaluate_message_for_spam(
    msg,
    policy: dict | None = None,
    policy_path: Path | None = None,
) -> tuple[bool, str, str]:
    """
    是否应拦截，原因 keyword|blacklist|"" ，详情说明。
    """
    pol = policy if policy is not None else load_mail_policy(policy_path)
    bl = pol.get("sender_blacklist") or []
    if message_sender_in_blacklist(msg, bl if isinstance(bl, list) else []):
        return True, "blacklist", ""

    pats = pol.get("forbidden_patterns") or []
    if not isinstance(pats, list):
        pats = []
    hit, _rid, pats_str = scan_forbidden_keywords(msg, pats)
    if hit:
        return True, "keyword", (pats_str or "")[:200]
    return False, "", ""
