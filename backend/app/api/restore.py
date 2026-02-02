"""
恢复相关API蓝图
"""

from flask import Blueprint, request, jsonify, current_app
from app import db
from app.models import RestoreRecord, BackupRecord, MailIndex
from app.utils.jwt_auth import login_required

# 创建蓝图
restore_bp = Blueprint('restore', __name__, url_prefix='/api')


@restore_bp.route('/restore', methods=['POST'])
@login_required
def restore_mail(current_user=None):
    """执行邮件恢复"""
    # 直接从请求中获取JSON数据
    data = request.get_json(force=True) or {}
    backup_record_id = data.get('backup_record_id')
    mail_ids = data.get('mail_ids')
    
    if not backup_record_id or not mail_ids:
        return jsonify({
            'code': 400,
            'message': 'backup_record_id和mail_ids不能为空',
            'data': None
        }), 400
    
    # 确保mail_ids是列表
    if not isinstance(mail_ids, list):
        return jsonify({
            'code': 400,
            'message': 'mail_ids必须是数组',
            'data': None
        }), 400
    
    # 验证备份记录存在
    backup_record = BackupRecord.query.get_or_404(backup_record_id)
    
    # 验证邮件存在
    mails = MailIndex.query.filter(
        MailIndex.backup_record_id == backup_record_id,
        MailIndex.id.in_(mail_ids)
    ).all()
    
    if len(mails) != len(mail_ids):
        return jsonify({
            'code': 400,
            'message': '部分邮件不存在',
            'data': None
        }), 400
    
    # 执行恢复逻辑
    from app.services.restore_service import RestoreService
    
    cfg = current_app.config
    
    # 检查是否存在本地 maddy 数据库/消息目录（仅用于底层调试）
    from pathlib import Path
    project_root = Path(__file__).parent.parent.parent.parent
    maddy_db_path = project_root / "maddy_data" / "mail.db"
    maddy_messages_dir = project_root / "maddy_data" / "messages"
    use_db_mode = maddy_db_path.exists() and maddy_messages_dir.exists()
    
    restore_service = RestoreService(
        host=cfg.get("MADDY_HOST"),
        port=cfg.get("MADDY_PORT"),
        user=cfg.get("MADDY_USER"),
        password=cfg.get("MADDY_PASSWORD"),
        use_ssl=cfg.get("MADDY_USE_SSL", True),
        # 恢复场景优先走 IMAP APPEND，让客户端能直接看到恢复的邮件。
        # 即便本地存在 mail.db/messages，也不再默认走“直接写 sqlite”模式。
        maddy_db_path=None,
        maddy_messages_dir=None,
    )
    # 明确关闭数据库模式（强制使用 IMAP 模式恢复）
    restore_service.use_database_mode = False
    
    restore_user = current_user.get("username") if current_user else 'admin'
    success_count, failed_count, error_message = restore_service.restore_mails(
        backup_record_id=backup_record_id,
        mail_index_ids=mail_ids,
        restore_user=restore_user
    )
    
    if success_count > 0:
        return jsonify({
            'code': 200,
            'message': f'邮件恢复完成: 成功 {success_count} 封，失败 {failed_count} 封',
            'data': {
                'success_count': success_count,
                'failed_count': failed_count,
                'error_message': error_message
            }
        })
    else:
        return jsonify({
            'code': 500,
            'message': f'邮件恢复失败: {error_message}',
            'data': {
                'success_count': 0,
                'failed_count': failed_count,
                'error_message': error_message
            }
        }), 500


@restore_bp.route('/restore-records', methods=['GET'])
@login_required
def get_restore_records(current_user=None):
    """获取恢复记录列表，支持按状态、开始/结束日期筛选"""
    from datetime import datetime

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status', type=str)
    start_date = request.args.get('start_date', type=str)
    end_date = request.args.get('end_date', type=str)

    query = RestoreRecord.query

    if status:
        query = query.filter(RestoreRecord.status == status)
    if start_date:
        try:
            start_date_obj = datetime.fromisoformat(start_date)
            query = query.filter(RestoreRecord.restore_time >= start_date_obj)
        except ValueError:
            pass
    if end_date:
        try:
            end_date_obj = datetime.fromisoformat(end_date)
            query = query.filter(RestoreRecord.restore_time <= end_date_obj)
        except ValueError:
            pass

    query = query.order_by(RestoreRecord.restore_time.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'code': 200,
        'message': 'success',
        'data': {
            'records': [record.to_dict() for record in pagination.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': pagination.total,
                'pages': pagination.pages
            }
        }
    })
