"""
Flask应用初始化
"""

from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_restful import Api
from app.config import Config

# 初始化扩展
db = SQLAlchemy()


def create_app(config_class=Config):
    """应用工厂函数"""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 配置跨域 - 允许Vue前端访问
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": [
                    "http://localhost:5173",
                    "http://localhost:3000",
                ],  # Vue开发服务器
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"],
            }
        },
    )

    # 初始化扩展
    db.init_app(app)

    # 创建API实例（prefix在创建时传入）
    api = Api(app, prefix="/api")

    # 注册蓝图/路由
    from app.api import backup, restore, auth
    from app.api.backup import BackupRecords, BackupDetail, BackupMails, TriggerBackup
    from app.api.restore import RestoreMail, RestoreRecords
    from app.api.auth import Login, Logout, CurrentUser

    # 注册API资源（路径不需要包含/api前缀，因为Api已经设置了prefix）
    api.add_resource(BackupRecords, "/backup-records")
    api.add_resource(BackupDetail, "/backup-records/<int:id>")
    api.add_resource(BackupMails, "/backup-records/<int:id>/mails")
    api.add_resource(TriggerBackup, "/backup/trigger")
    api.add_resource(RestoreMail, "/restore")
    api.add_resource(RestoreRecords, "/restore-records")
    api.add_resource(Login, "/auth/login")
    api.add_resource(Logout, "/auth/logout")
    api.add_resource(CurrentUser, "/auth/me")

    # 创建数据库表
    with app.app_context():
        db.create_all()

    return app
