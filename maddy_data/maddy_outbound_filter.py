#!/usr/bin/env python3
"""
Maddy SMTP check：DATA 结束后扫描；命中违禁词或发件黑名单则 exit 1，并追加拦截记录 JSONL。
"""
from __future__ import annotations

import email
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
for _p in (_HERE, "/data", _ROOT, os.path.join(_ROOT, "backup_script")):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from spam_filter import (  # noqa: E402
    decoded_subject,
    evaluate_message_for_spam,
    load_mail_policy,
)


def _policy_file() -> Path | None:
    env = os.environ.get("MAIL_POLICY_JSON")
    candidates = []
    if env:
        candidates.append(Path(env))
    candidates.extend(
        [
            Path("/data/mail_policy.json"),
            Path("/host_maddy_data/mail_policy.json"),
            Path(_HERE) / "mail_policy.json",
            Path(_ROOT) / "maddy_data" / "mail_policy.json",
        ]
    )
    for p in candidates:
        try:
            if p.is_file():
                return p
        except OSError:
            continue
    return None


def _log_file() -> Path:
    # 优先写挂载目录，便于宿主机与 Flask 读同一文件
    if Path("/host_maddy_data").is_dir():
        return Path("/host_maddy_data/interception_log.jsonl")
    if Path("/data").is_dir():
        return Path("/data/interception_log.jsonl")
    return Path(_ROOT) / "maddy_data" / "interception_log.jsonl"


def _append_interception(reason: str, detail: str, msg: email.message.Message) -> None:
    try:
        log_path = _log_file()
        subj = decoded_subject(msg)[:500]
        from_hdr = (msg.get("From") or "")[:300]
        rec = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "reason": reason,
            "detail": (detail or "")[:500],
            "from": from_hdr,
            "subject": subj,
        }
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


def main() -> int:
    raw = sys.stdin.buffer.read()
    if not raw.strip():
        return 0
    try:
        msg = email.message_from_bytes(raw)
    except Exception:
        return 0

    pf = _policy_file()
    policy = load_mail_policy(pf) if pf else load_mail_policy(None)

    blocked, reason, detail = evaluate_message_for_spam(msg, policy=policy)
    if blocked:
        _append_interception(reason, detail, msg)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
