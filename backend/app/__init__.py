"""
Flask应用初始化
"""

from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from app.config import Config
from sqlalchemy import inspect, text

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
                    "http://localhost:5178",
                    "http://localhost:3000",
                ],  # Vue开发服务器
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"],
            }
        },
    )

    # 初始化扩展
    db.init_app(app)

    # 注册蓝图
    from app.api import auth_bp, backup_bp, restore_bp, dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(backup_bp)
    app.register_blueprint(restore_bp)
    app.register_blueprint(dashboard_bp)

    # 创建数据库表
    with app.app_context():
        db.create_all()

        # ---- 轻量级自动迁移：确保 mail_index.folder 字段存在 ----
        # 早期版本没有 folder 字段，这里在应用启动时自动补齐，避免手动执行 SQL。
        try:
            inspector = inspect(db.engine)
            columns = [col["name"] for col in inspector.get_columns("mail_index")]
            if "folder" not in columns:
                db.session.execute(
                    text(
                        "ALTER TABLE mail_index "
                        "ADD COLUMN folder VARCHAR(100) "
                        "DEFAULT 'INBOX' "
                        "COMMENT '原始邮箱文件夹，如 INBOX/Sent/Drafts'"
                    )
                )
                db.session.commit()
        except Exception:
            # 自动迁移失败时不影响应用启动，后续插入如遇错误再人工处理
            db.session.rollback()

    return app
