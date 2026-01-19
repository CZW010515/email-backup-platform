"""
恢复相关API
"""
from flask_restful import Resource, reqparse
from flask import request
from app import db
from app.models import RestoreRecord, BackupRecord, MailIndex
from app.utils.jwt_auth import login_required
import json


class RestoreMail(Resource):
    """恢复邮件API"""
    method_decorators = [login_required]
    
    def post(self, current_user=None):
        """执行邮件恢复"""
        # 直接从请求中获取JSON数据
        data = request.get_json(force=True) or {}
        backup_record_id = data.get('backup_record_id')
        mail_ids = data.get('mail_ids')
        
        if not backup_record_id or not mail_ids:
            return {
                'code': 400,
                'message': 'backup_record_id和mail_ids不能为空',
                'data': None
            }, 400
        
        # 确保mail_ids是列表
        if not isinstance(mail_ids, list):
            return {
                'code': 400,
                'message': 'mail_ids必须是数组',
                'data': None
            }, 400
        
        # 验证备份记录存在
        backup_record = BackupRecord.query.get_or_404(backup_record_id)
        
        # 验证邮件存在
        mails = MailIndex.query.filter(
            MailIndex.backup_record_id == backup_record_id,
            MailIndex.id.in_(mail_ids)
        ).all()
        
        if len(mails) != len(mail_ids):
            return {
                'code': 400,
                'message': '部分邮件不存在',
                'data': None
            }, 400
        
        # 执行恢复逻辑
        from app.services.restore_service import RestoreService
        from flask import current_app
        
        cfg = current_app.config
        restore_service = RestoreService(
            host=cfg.get("MADDY_HOST"),
            port=cfg.get("MADDY_PORT"),
            user=cfg.get("MADDY_USER"),
            password=cfg.get("MADDY_PASSWORD"),
            use_ssl=cfg.get("MADDY_USE_SSL", True)
        )
        
        restore_user = current_user.get("username") if current_user else 'admin'
        success_count, failed_count, error_message = restore_service.restore_mails(
            backup_record_id=backup_record_id,
            mail_index_ids=mail_ids,
            restore_user=restore_user
        )
        
        if success_count > 0:
            return {
                'code': 200,
                'message': f'邮件恢复完成: 成功 {success_count} 封，失败 {failed_count} 封',
                'data': {
                    'success_count': success_count,
                    'failed_count': failed_count,
                    'error_message': error_message
                }
            }
        else:
            return {
                'code': 500,
                'message': f'邮件恢复失败: {error_message}',
                'data': {
                    'success_count': 0,
                    'failed_count': failed_count,
                    'error_message': error_message
                }
            }, 500


class RestoreRecords(Resource):
    """恢复记录列表API"""
    method_decorators = [login_required]
    
    def get(self):
        """获取恢复记录列表"""
        parser = reqparse.RequestParser()
        parser.add_argument('page', type=int, default=1, location='args')
        parser.add_argument('per_page', type=int, default=20, location='args')
        args = parser.parse_args()
        
        query = RestoreRecord.query.order_by(RestoreRecord.restore_time.desc())
        pagination = query.paginate(page=args['page'], per_page=args['per_page'], error_out=False)
        
        return {
            'code': 200,
            'message': 'success',
            'data': {
                'records': [record.to_dict() for record in pagination.items],
                'pagination': {
                    'page': args['page'],
                    'per_page': args['per_page'],
                    'total': pagination.total,
                    'pages': pagination.pages
                }
            }
        }

