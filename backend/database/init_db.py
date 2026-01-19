"""
数据库初始化脚本
"""

from app import create_app, db
from app.config import DevelopmentConfig
from app.models import BackupRecord, MailIndex, RestoreRecord
import getpass
import hashlib
import secrets


def init_database():
    """初始化数据库"""
    app = create_app(DevelopmentConfig)

    with app.app_context():
        print("正在创建数据库表...")
        db.create_all()
        print("数据库表创建完成！")

        # 创建默认管理员用户
        from app.models import User

        if not User.query.filter_by(username="admin").first():
            print("\n创建默认管理员用户...")
            password = (
                input("请输入管理员密码（默认: admin123）: ").strip() or "admin123"
            )

            # 简单的密码哈希（实际应该使用bcrypt）
            password_hash = hashlib.sha256(password.encode()).hexdigest()

            admin = User(username="admin", password_hash=password_hash, role="admin")
            db.session.add(admin)
            db.session.commit()
            print(f"管理员用户创建成功！用户名: admin, 密码: {password}")
        else:
            print("管理员用户已存在")


if __name__ == "__main__":
    init_database()

