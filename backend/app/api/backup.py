"""
备份相关API
"""

from flask_restful import Resource, reqparse
from flask import jsonify
from app import db, api
from app.utils.jwt_auth import login_required
from app.models import BackupRecord, MailIndex
from datetime import datetime

# GET请求的parser，从查询参数中解析
parser = reqparse.RequestParser()
parser.add_argument("page", type=int, default=1, help="页码", location='args')
parser.add_argument("per_page", type=int, default=20, help="每页数量", location='args')
parser.add_argument("status", type=str, help="备份状态筛选", location='args')
parser.add_argument("start_date", type=str, help="开始日期", location='args')
parser.add_argument("end_date", type=str, help="结束日期", location='args')


class BackupRecords(Resource):
    method_decorators = [login_required]
    """备份记录列表API"""

    def get(self):
        """获取备份记录列表"""
        args = parser.parse_args()
        page = args["page"]
        per_page = args["per_page"]

        # 构建查询
        query = BackupRecord.query

        # 状态筛选
        if args["status"]:
            query = query.filter(BackupRecord.status == args["status"])

        # 日期筛选
        if args["start_date"]:
            try:
                start_date = datetime.fromisoformat(args["start_date"])
                query = query.filter(BackupRecord.backup_time >= start_date)
            except ValueError:
                pass

        if args["end_date"]:
            try:
                end_date = datetime.fromisoformat(args["end_date"])
                query = query.filter(BackupRecord.backup_time <= end_date)
            except ValueError:
                pass

        # 排序和分页
        query = query.order_by(BackupRecord.backup_time.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)

        return {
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
        }


class BackupDetail(Resource):
    method_decorators = [login_required]
    """备份记录详情API"""

    def get(self, id):
        """获取备份记录详情"""
        record = BackupRecord.query.get_or_404(id)

        return {"code": 200, "message": "success", "data": record.to_dict()}


class BackupMails(Resource):
    method_decorators = [login_required]
    """备份中的邮件列表API"""

    def get(self, id):
        """获取备份记录中的邮件列表"""
        args = parser.parse_args()
        page = args["page"]
        per_page = args["per_page"]

        # 验证备份记录存在
        backup_record = BackupRecord.query.get_or_404(id)

        # 查询邮件
        query = MailIndex.query.filter(MailIndex.backup_record_id == id)
        query = query.order_by(MailIndex.mail_date.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)

        return {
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
        }


class TriggerBackup(Resource):
    """手动触发备份API"""
    method_decorators = [login_required]

    def post(self):
        """手动触发备份任务"""
        from app.services.backup_service import BackupService

        success = BackupService.trigger_backup()

        if success:
            return {
                "code": 200,
                "message": "备份任务已触发",
                "data": {"status": "triggered", "message": "备份任务将在后台执行"},
            }
        else:
            return {"code": 500, "message": "触发备份任务失败", "data": None}, 500
