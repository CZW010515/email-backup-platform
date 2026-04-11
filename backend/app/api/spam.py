"""
垃圾邮件：违禁词正则、发件黑名单、拦截记录
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from flask import Blueprint, jsonify, request

from app import db
from app.models import SenderBlacklist, SpamKeywordRule
from app.utils.jwt_auth import login_required
from app.utils.mail_policy_sync import (
    interception_log_path,
    mail_policy_json_path,
    sync_mail_policy_file,
)

spam_bp = Blueprint("spam", __name__, url_prefix="/api/spam")


def _ok(data=None, message="ok"):
    return jsonify({"code": 200, "message": message, "data": data})


def _err(message, code=400):
    return jsonify({"code": code, "message": message, "data": None}), code


def _validate_regex(pattern: str) -> str | None:
    if not pattern or not str(pattern).strip():
        return "正则不能为空"
    try:
        re.compile(pattern)
    except re.error as e:
        return f"正则无效: {e}"
    return None


@spam_bp.route("/keywords", methods=["GET"])
@login_required
def list_keywords(current_user=None):
    rows = SpamKeywordRule.query.order_by(SpamKeywordRule.id.asc()).all()
    return _ok([r.to_dict() for r in rows])


@spam_bp.route("/keywords", methods=["POST"])
@login_required
def create_keyword(current_user=None):
    data = request.get_json(force=True) or {}
    pattern = (data.get("pattern") or "").strip()
    err = _validate_regex(pattern)
    if err:
        return _err(err, 400)
    label = (data.get("label") or "").strip()[:200]
    enabled = bool(data.get("enabled", True))
    row = SpamKeywordRule(
        pattern=pattern,
        label=label,
        enabled=enabled,
        is_builtin=False,
    )
    db.session.add(row)
    db.session.commit()
    sync_mail_policy_file()
    return _ok(row.to_dict(), "已添加")


@spam_bp.route("/keywords/<int:rule_id>", methods=["PUT"])
@login_required
def update_keyword(rule_id, current_user=None):
    row = SpamKeywordRule.query.get(rule_id)
    if not row:
        return _err("规则不存在", 404)
    data = request.get_json(force=True) or {}
    if "pattern" in data:
        p = (data.get("pattern") or "").strip()
        err = _validate_regex(p)
        if err:
            return _err(err, 400)
        row.pattern = p
    if "label" in data:
        row.label = (data.get("label") or "").strip()[:200]
    if "enabled" in data:
        row.enabled = bool(data["enabled"])
    db.session.commit()
    sync_mail_policy_file()
    return _ok(row.to_dict(), "已更新")


@spam_bp.route("/keywords/<int:rule_id>", methods=["DELETE"])
@login_required
def delete_keyword(rule_id, current_user=None):
    row = SpamKeywordRule.query.get(rule_id)
    if not row:
        return _err("规则不存在", 404)
    if row.is_builtin:
        return _err("系统内置规则不可删除，可改为禁用", 400)
    db.session.delete(row)
    db.session.commit()
    sync_mail_policy_file()
    return _ok(None, "已删除")


@spam_bp.route("/blacklist", methods=["GET"])
@login_required
def list_blacklist(current_user=None):
    rows = SenderBlacklist.query.order_by(SenderBlacklist.id.asc()).all()
    return _ok([r.to_dict() for r in rows])


def _normalize_email(email: str) -> str | None:
    e = (email or "").strip().lower()
    if not e or "@" not in e:
        return None
    return e


@spam_bp.route("/blacklist", methods=["POST"])
@login_required
def create_blacklist(current_user=None):
    data = request.get_json(force=True) or {}
    email = _normalize_email(data.get("email"))
    if not email:
        return _err("请提供有效邮箱地址", 400)
    if SenderBlacklist.query.filter_by(email=email).first():
        return _err("该邮箱已在黑名单中", 400)
    note = (data.get("note") or "").strip()[:200]
    row = SenderBlacklist(email=email, note=note)
    db.session.add(row)
    db.session.commit()
    sync_mail_policy_file()
    return _ok(row.to_dict(), "已添加")


@spam_bp.route("/blacklist/<int:bid>", methods=["DELETE"])
@login_required
def delete_blacklist(bid, current_user=None):
    row = SenderBlacklist.query.get(bid)
    if not row:
        return _err("记录不存在", 404)
    db.session.delete(row)
    db.session.commit()
    sync_mail_policy_file()
    return _ok(None, "已删除")


@spam_bp.route("/interceptions", methods=["GET"])
@login_required
def list_interceptions(current_user=None):
    limit = request.args.get("limit", 50, type=int) or 50
    offset = request.args.get("offset", 0, type=int) or 0
    limit = max(1, min(limit, 500))
    offset = max(0, offset)

    log_path = interception_log_path()
    if not log_path.is_file():
        return _ok({"total": 0, "items": []})

    lines: list[str] = []
    with open(log_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    total = len(lines)
    # 文件末尾为最新：倒序后分页
    rev = list(reversed(lines))
    page = rev[offset : offset + limit]
    items = []
    for line in page:
        line = line.strip()
        if not line:
            continue
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    return _ok({"total": total, "items": items})


@spam_bp.route("/interceptions", methods=["DELETE"])
@login_required
def clear_interceptions(current_user=None):
    log_path = interception_log_path()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if log_path.exists():
        log_path.write_text("", encoding="utf-8")
    return _ok(None, "已清空拦截记录")


@spam_bp.route("/policy-path", methods=["GET"])
@login_required
def policy_path_debug(current_user=None):
    """调试用：返回策略文件路径是否存在"""
    p = mail_policy_json_path()
    return _ok({"path": str(p), "exists": p.is_file()})
