"""
将违禁词规则与发件黑名单写入 maddy_data/mail_policy.json，供 Maddy 出站脚本读取。
"""
from __future__ import annotations

import json
from pathlib import Path

from app import db
from app.models import SenderBlacklist, SpamKeywordRule


def project_root() -> Path:
    # backend/app/utils/mail_policy_sync.py -> 上溯四级到仓库根
    return Path(__file__).resolve().parent.parent.parent.parent


def mail_policy_json_path() -> Path:
    return project_root() / "maddy_data" / "mail_policy.json"


def interception_log_path() -> Path:
    return project_root() / "maddy_data" / "interception_log.jsonl"


def sync_mail_policy_file() -> None:
    """从数据库导出启用中的规则与黑名单。"""
    rules = (
        SpamKeywordRule.query.filter_by(enabled=True)
        .order_by(SpamKeywordRule.id.asc())
        .all()
    )
    bl = SenderBlacklist.query.order_by(SenderBlacklist.id.asc()).all()

    data = {
        "forbidden_patterns": [
            {"id": r.id, "pattern": r.pattern} for r in rules
        ],
        "sender_blacklist": [x.email.strip().lower() for x in bl if x.email],
    }

    path = mail_policy_json_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
