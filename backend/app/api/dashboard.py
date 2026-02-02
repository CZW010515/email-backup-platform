"""
仪表盘统计 API - 供首页图表使用
"""
import json
from flask import Blueprint, jsonify
from app import db
from app.models import BackupRecord, RestoreRecord
from app.utils.jwt_auth import login_required
from datetime import datetime, timedelta
from sqlalchemy import func

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api")


@dashboard_bp.route("/dashboard/stats", methods=["GET"])
@login_required
def get_dashboard_stats(current_user=None):
    """获取仪表盘统计数据：备份/恢复汇总、按日趋势、状态与加密方式分布"""
    # 近 30 天起点
    days = 30
    start = datetime.utcnow() - timedelta(days=days)

    # ----- 备份统计 -----
    backup_total = BackupRecord.query.count()
    backup_success = BackupRecord.query.filter(BackupRecord.status == "success").count()
    backup_failed = BackupRecord.query.filter(BackupRecord.status == "failed").count()
    backup_q = db.session.query(
        func.sum(BackupRecord.mail_count).label("mail_count"),
        func.sum(BackupRecord.backup_size).label("backup_size"),
    ).first()
    total_mail_count = (backup_q.mail_count or 0)
    total_backup_size = (backup_q.backup_size or 0)

    # 按日期聚合（近 N 天）
    backup_by_date = (
        db.session.query(
            func.date(BackupRecord.backup_time).label("dt"),
            func.count(BackupRecord.id).label("cnt"),
            func.sum(BackupRecord.mail_count).label("mail_total"),
            func.sum(BackupRecord.backup_size).label("size_total"),
        )
        .filter(BackupRecord.backup_time >= start)
        .group_by(func.date(BackupRecord.backup_time))
        .order_by(func.date(BackupRecord.backup_time))
        .all()
    )
    date_map = {}
    for r in backup_by_date:
        key = r.dt.isoformat() if hasattr(r.dt, "isoformat") else str(r.dt)
        date_map[key] = r
    by_date_list = []
    for i in range(days):
        d = (datetime.utcnow() - timedelta(days=days - 1 - i)).date()
        key = d.isoformat()
        r = date_map.get(key)
        if r:
            by_date_list.append({
                "date": key,
                "count": r.cnt,
                "mail_count": int(r.mail_total or 0),
                "backup_size_mb": round((r.size_total or 0) / 1024 / 1024, 2),
            })
        else:
            by_date_list.append({
                "date": key,
                "count": 0,
                "mail_count": 0,
                "backup_size_mb": 0,
            })

    # 加密方式分布
    encryption_q = (
        db.session.query(BackupRecord.encryption_method, func.count(BackupRecord.id).label("cnt"))
        .group_by(BackupRecord.encryption_method)
        .all()
    )
    backup_by_encryption = [{"name": r.encryption_method or "未设置", "value": r.cnt} for r in encryption_q]

    # ----- 恢复统计 -----
    restore_total = RestoreRecord.query.count()
    restore_success = RestoreRecord.query.filter(RestoreRecord.status == "success").count()
    restore_failed = RestoreRecord.query.filter(RestoreRecord.status == "failed").count()
    restore_records = RestoreRecord.query.filter(RestoreRecord.restore_time >= start).all()
    restore_date_map = {}
    for r in restore_records:
        key = r.restore_time.date().isoformat() if hasattr(r.restore_time, "date") else str(r.restore_time)[:10]
        if key not in restore_date_map:
            restore_date_map[key] = {"count": 0, "mail_count": 0}
        restore_date_map[key]["count"] += 1
        try:
            ids = json.loads(r.mail_ids) if r.mail_ids else []
            restore_date_map[key]["mail_count"] += len(ids)
        except (TypeError, json.JSONDecodeError):
            pass
    restore_by_date = []
    for i in range(days):
        d = (datetime.utcnow() - timedelta(days=days - 1 - i)).date()
        key = d.isoformat()
        row = restore_date_map.get(key, {"count": 0, "mail_count": 0})
        restore_by_date.append({"date": key, "count": row["count"], "mail_count": row["mail_count"]})

    return jsonify({
        "code": 200,
        "message": "success",
        "data": {
            "backup": {
                "total_count": backup_total,
                "success_count": backup_success,
                "failed_count": backup_failed,
                "total_mail_count": int(total_mail_count),
                "total_size_mb": round(total_backup_size / 1024 / 1024, 2),
                "by_date": by_date_list,
                "by_encryption": backup_by_encryption,
            },
            "restore": {
                "total_count": restore_total,
                "success_count": restore_success,
                "failed_count": restore_failed,
                "by_date": restore_by_date,
            },
        },
    })
