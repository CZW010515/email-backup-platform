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
    from app.api import auth_bp, backup_bp, restore_bp, dashboard_bp, spam_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(backup_bp)
    app.register_blueprint(restore_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(spam_bp)

    # 创建数据库表
    with app.app_context():
        db.create_all()

        # ---- 轻量级自动迁移：spam 相关表与模型不一致时重建（create_all 不会 ALTER）----
        try:
            inspector = inspect(db.engine)
            table_names = set(inspector.get_table_names())

            def _cols(name):
                if name not in table_names:
                    return set()
                return {c["name"] for c in inspector.get_columns(name)}

            _bl_expected = {"id", "email", "note", "created_at"}
            _kw_expected = {
                "id",
                "pattern",
                "label",
                "enabled",
                "is_builtin",
                "created_at",
            }
            bl_cols = _cols("sender_blacklist")
            kw_cols = _cols("spam_keyword_rules")
            if bl_cols and not _bl_expected.issubset(bl_cols):
                db.session.execute(text("DROP TABLE sender_blacklist"))
                db.session.commit()
                db.create_all()
                inspector = inspect(db.engine)
                table_names = set(inspector.get_table_names())
            if kw_cols and not _kw_expected.issubset(kw_cols):
                db.session.execute(text("DROP TABLE spam_keyword_rules"))
                db.session.commit()
                db.create_all()
        except Exception:
            db.session.rollback()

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

        # 违禁词内置种子 + 同步 mail_policy.json
        try:
            from app.models import SpamKeywordRule
            from app.utils.builtin_spam_keywords import ensure_builtin_spam_keyword_seeds
            from app.utils.mail_policy_sync import sync_mail_policy_file

            ensure_builtin_spam_keyword_seeds(db, SpamKeywordRule)
            sync_mail_policy_file()
        except Exception:
            db.session.rollback()

    return app
