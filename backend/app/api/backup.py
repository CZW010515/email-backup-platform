"""
备份相关API蓝图
"""

from flask import Blueprint, request, jsonify, current_app
from app import db
from app.utils.jwt_auth import login_required
from app.models import BackupRecord, MailIndex
from datetime import datetime

# 创建蓝图
backup_bp = Blueprint('backup', __name__, url_prefix='/api')

MAX_BACKUP_RANGE_DAYS = 3650


def _normalize_backup_trigger_payload(data):
    """
    校验并规范化按需备份请求体。
    返回 (options_dict, error_message)；error_message 非空表示校验失败。
    """
    if data is None:
        return {}, None
    if not isinstance(data, dict):
        return None, "请求体须为 JSON 对象"

    time_mode = (data.get("time_mode") or "incremental").strip().lower()
    if time_mode not in ("incremental", "recent_days"):
        return None, "time_mode 须为 incremental 或 recent_days"

    if time_mode == "recent_days":
        if "days" not in data or data.get("days") is None:
            return None, "time_mode 为 recent_days 时必须提供 days"
        try:
            days = int(data.get("days"))
        except (TypeError, ValueError):
            return None, "days 须为整数"
        if days < 1 or days > MAX_BACKUP_RANGE_DAYS:
            return None, f"days 须在 1～{MAX_BACKUP_RANGE_DAYS} 之间"
    else:
        days = None

    users = data.get("users")
    if users is not None:
        if not isinstance(users, list):
            return None, "users 须为字符串数组"
        for u in users:
            if not isinstance(u, str):
                return None, "users 中每项须为字符串"
        users = [u.strip() for u in users if u.strip()]
        if len(users) == 0:
            users = None

    content_mode = (data.get("content_mode") or "full").strip().lower()
    if content_mode not in ("full", "plain_body"):
        return None, "content_mode 须为 full 或 plain_body"

    until = data.get("until")
    if until is not None and until != "" and not isinstance(until, str):
        return None, "until 须为 ISO8601 字符串"

    create_zip = data.get("create_zip", False)
    if not isinstance(create_zip, bool):
        return None, "create_zip 须为布尔值"

    options = {
        "time_mode": time_mode,
        "content_mode": content_mode,
        "create_zip": create_zip,
    }
    if days is not None:
        options["days"] = days
    if users is not None:
        options["users"] = users
    if until:
        options["until"] = until.strip()
    return options, None


@backup_bp.route('/backup-records', methods=['GET'])
@login_required
def get_backup_records(current_user=None):
    """获取备份记录列表"""
    # 获取查询参数
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status', type=str)
    start_date = request.args.get('start_date', type=str)
    end_date = request.args.get('end_date', type=str)

    # 构建查询
    query = BackupRecord.query

    # 状态筛选
    if status:
        query = query.filter(BackupRecord.status == status)

    # 日期筛选
    if start_date:
        try:
            start_date_obj = datetime.fromisoformat(start_date)
            query = query.filter(BackupRecord.backup_time >= start_date_obj)
        except ValueError:
            pass

    if end_date:
        try:
            end_date_obj = datetime.fromisoformat(end_date)
            query = query.filter(BackupRecord.backup_time <= end_date_obj)
        except ValueError:
            pass

    # 排序和分页
    query = query.order_by(BackupRecord.backup_time.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "code": 200,
        "message": "success",
        "data": {
            "records": [record.to_dict() for record in pagination.items],
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": pagination.total,
                "pages": pagination.pages,
            },
        },
    })


@backup_bp.route('/backup-records/<int:id>', methods=['GET'])
@login_required
def get_backup_detail(id, current_user=None):
    """获取备份记录详情"""
    record = BackupRecord.query.get_or_404(id)
    return jsonify({"code": 200, "message": "success", "data": record.to_dict()})


@backup_bp.route('/backup-records/<int:id>/mails', methods=['GET'])
@login_required
def get_backup_mails(id, current_user=None):
    """获取备份记录中的邮件列表"""
    # 获取查询参数
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)

    # 验证备份记录存在
    backup_record = BackupRecord.query.get_or_404(id)

    # 查询邮件
    query = MailIndex.query.filter(MailIndex.backup_record_id == id)
    query = query.order_by(MailIndex.mail_date.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "code": 200,
        "message": "success",
        "data": {
            "backup_record": backup_record.to_dict(),
            "mails": [mail.to_dict() for mail in pagination.items],
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": pagination.total,
                "pages": pagination.pages,
            },
        },
    })


@backup_bp.route('/backup/imap-users', methods=['GET'])
@login_required
def get_imap_backup_users(current_user=None):
    """返回当前配置中的 IMAP 备份账号列表（只读）。"""
    users = current_app.config.get("BACKUP_IMAP_USERS")
    if isinstance(users, str):
        users = [u.strip() for u in users.split(",") if u.strip()]
    if not users or not isinstance(users, list):
        users = [current_app.config.get("MADDY_USER") or "test@localhost"]
    users = [u for u in users if u and isinstance(u, str) and u.strip()]
    return jsonify({"code": 200, "message": "success", "data": {"users": users}})


@backup_bp.route('/backup/trigger', methods=['POST'])
@login_required
def trigger_backup(current_user=None):
    """手动触发备份任务（同步执行，返回备份结果供前端展示）；支持 JSON 按需参数。"""
    from app.services.backup_service import BackupService

    raw = request.get_json(silent=True)
    options, err = _normalize_backup_trigger_payload(raw if raw is not None else {})
    if err:
        return jsonify({"code": 400, "message": err, "data": None}), 400

    result = BackupService.trigger_backup(options=options)
    status = result["status"]
    message = result["message"]
    backup_id = result["backup_id"]

    if result["ok"]:
        return jsonify({
            "code": 200,
            "message": message,
            "data": {
                "status": status,
                "message": message,
                "backup_id": backup_id,
            },
        })
    else:
        return jsonify({
            "code": 500,
            "message": message or "备份失败",
            "data": {"status": "failed", "message": message, "backup_id": None},
        }), 500
