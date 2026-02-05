"""
备份相关API蓝图
"""

from flask import Blueprint, request, jsonify
from app import db
from app.utils.jwt_auth import login_required
from app.models import BackupRecord, MailIndex
from datetime import datetime

# 创建蓝图
backup_bp = Blueprint('backup', __name__, url_prefix='/api')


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


@backup_bp.route('/backup/trigger', methods=['POST'])
@login_required
def trigger_backup(current_user=None):
    """手动触发备份任务（同步执行，返回备份结果供前端展示）"""
    from app.services.backup_service import BackupService

    result = BackupService.trigger_backup()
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
