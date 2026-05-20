"""
应用配置文件
"""

import os
from datetime import timedelta

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """基础配置"""

    # 应用密钥（生产环境务必通过环境变量设置）
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-secret-key-change-in-production"

    # 数据库配置（优先 DATABASE_URL，或 DB_* 分项；勿在仓库写真实密码）
    _db_user = os.environ.get("DB_USER", "root")
    _db_password = os.environ.get("DB_PASSWORD", "")
    _db_host = os.environ.get("DB_HOST", "127.0.0.1")
    _db_port = os.environ.get("DB_PORT", "3306")
    _db_name = os.environ.get("DB_NAME", "mail_backup")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or (
        f"mysql+pymysql://{_db_user}:{_db_password}@{_db_host}:{_db_port}/{_db_name}?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False  # 是否打印SQL语句

    # JWT配置
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY") or SECRET_KEY
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)

    # Maddy邮件服务器配置（传输加密：默认 993 + TLS）
    MADDY_HOST = os.environ.get("MADDY_HOST") or "localhost"
    MADDY_PORT = int(os.environ.get("MADDY_PORT") or 993)  # 993=IMAP over TLS，143=明文
    MADDY_USER = os.environ.get("MADDY_USER") or "test@localhost"
    MADDY_PASSWORD = os.environ.get("MADDY_PASSWORD") or "test123"
    # 默认 True：与 993 配合实现传输时加密；用 143 时请设为 false
    MADDY_USE_SSL = os.environ.get("MADDY_USE_SSL", "true").lower() == "true"

    # 备份配置
    BACKUP_STORAGE_PATH = os.environ.get("BACKUP_STORAGE_PATH") or os.path.join(
        basedir, "../../backup_storage"
    )
    BACKUP_SCHEDULE = os.environ.get("BACKUP_SCHEDULE") or "0 2 * * *"  # 每天凌晨2点

    # 备份模式控制：当本地存在 maddy_data(mail.db/messages) 时，默认会走“数据库模式”。
    # 数据库模式目前无法区分邮箱文件夹（Sent/INBOX），会把 folder 统一标记为 INBOX。
    # 若需要正确备份/恢复已发送，请强制走 IMAP 模式。
    FORCE_IMAP_BACKUP = os.environ.get("FORCE_IMAP_BACKUP", "true").lower() == "true"

    # 多账号 IMAP 备份：用逗号分隔，例如: test@localhost,user1@localhost
    # 如果环境变量未设置，自动从 maddy_data/passwd 文件读取所有用户
    _backup_users_raw = os.environ.get("BACKUP_IMAP_USERS", "").strip()
    if _backup_users_raw:
        # 从环境变量读取
        BACKUP_IMAP_USERS = [
            u.strip() for u in _backup_users_raw.split(",") if u.strip()
        ]
    else:
        # 尝试从 passwd 文件自动发现所有用户
        _passwd_path = os.path.abspath(
            os.path.join(basedir, "..", "..", "maddy_data", "passwd")
        )
        _users_from_passwd = []
        if os.path.exists(_passwd_path):
            try:
                with open(_passwd_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            # passwd 格式: username:bcrypt:hash
                            parts = line.split(":", 1)
                            if parts:
                                username = parts[0].strip()
                                if username:
                                    _users_from_passwd.append(username)
            except Exception as e:
                # 调试：输出错误信息
                import sys

                print(f"[Config] 读取 passwd 文件失败: {e}", file=sys.stderr)

        if _users_from_passwd:
            BACKUP_IMAP_USERS = _users_from_passwd
            # 调试：输出加载的用户列表
            import sys

            print(
                f"[Config] 从 passwd 文件加载了 {len(_users_from_passwd)} 个用户: {_users_from_passwd}",
                file=sys.stderr,
            )
        else:
            # 最后回退到默认用户
            BACKUP_IMAP_USERS = [os.environ.get("MADDY_USER") or "test@localhost"]
            import sys

            print(f"[Config] 使用默认用户: {BACKUP_IMAP_USERS}", file=sys.stderr)

    # S/MIME 加密配置（第二套证书：用于邮件内容加密，放在项目根目录 certs/）
    _certs_dir = os.path.abspath(os.path.join(basedir, "..", "..", "certs"))
    SMIME_CERT_PATH = os.environ.get("SMIME_CERT_PATH") or os.path.join(
        _certs_dir, "cert.pem"
    )
    SMIME_KEY_PATH = os.environ.get("SMIME_KEY_PATH") or os.path.join(
        _certs_dir, "key.pem"
    )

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
