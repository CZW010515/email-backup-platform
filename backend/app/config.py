"""
应用配置文件
"""

import os
from datetime import timedelta

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """基础配置"""

    # 应用密钥
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-secret-key-change-in-production"

    # 数据库配置
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get("DATABASE_URL")
        or "mysql+pymysql://root:20010515wei@localhost:3306/mail_backup?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False  # 是否打印SQL语句

    # JWT配置
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY") or "jwt-secret-key"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)

    # Maddy邮件服务器配置
    MADDY_HOST = os.environ.get("MADDY_HOST") or "localhost"
    MADDY_PORT = int(os.environ.get("MADDY_PORT") or 143)
    # 默认使用启动脚本创建的测试账户，便于本地演示备份/恢复
    MADDY_USER = os.environ.get("MADDY_USER") or "test@localhost"
    MADDY_PASSWORD = os.environ.get("MADDY_PASSWORD") or "test123"
    MADDY_USE_SSL = os.environ.get("MADDY_USE_SSL", "False").lower() == "true"

    # 备份配置
    BACKUP_STORAGE_PATH = os.environ.get("BACKUP_STORAGE_PATH") or os.path.join(
        basedir, "../../backup_storage"
    )
    BACKUP_SCHEDULE = os.environ.get("BACKUP_SCHEDULE") or "0 2 * * *"  # 每天凌晨2点

    # S/MIME加密配置
    SMIME_CERT_PATH = os.environ.get("SMIME_CERT_PATH") or ""
    SMIME_KEY_PATH = os.environ.get("SMIME_KEY_PATH") or ""

    # 分页配置
    RECORDS_PER_PAGE = 20


class DevelopmentConfig(Config):
    """开发环境配置"""

    DEBUG = True
    SQLALCHEMY_ECHO = True


class ProductionConfig(Config):
    """生产环境配置"""

    DEBUG = False
    SQLALCHEMY_ECHO = False


# 配置字典
config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
