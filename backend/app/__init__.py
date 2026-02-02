"""
Flask应用初始化
"""

from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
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

    return app
