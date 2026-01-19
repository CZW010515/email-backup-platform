"""
修复用户账户脚本
用于创建或重置管理员账户
"""

from app import create_app, db
from app.models import User
from app.config import DevelopmentConfig
import hashlib

app = create_app(DevelopmentConfig)


def fix_user():
    """修复或创建管理员用户"""
    with app.app_context():
        print("=" * 50)
        print("修复用户账户")
        print("=" * 50)
        
        # 查找现有的admin用户
        admin = User.query.filter_by(username="admin").first()
        
        if admin:
            print(f"发现现有用户: {admin.username}")
            print(f"当前密码哈希: {admin.password_hash[:20]}...")
            
            # 删除旧用户，重新创建
            db.session.delete(admin)
            db.session.commit()
            print("已删除旧用户，准备创建新用户...")
        
        # 创建新用户
        print("\n创建管理员用户...")
        password = "admin123"
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        admin = User(
            username="admin",
            password_hash=password_hash,
            role="admin"
        )
        
        db.session.add(admin)
        db.session.commit()
        
        print("\n" + "=" * 50)
        print("✓ 用户创建成功！")
        print("=" * 50)
        print(f"用户名: admin")
        print(f"密码: admin123")
        print(f"角色: admin")
        print(f"密码哈希: {password_hash[:30]}...")
        print("\n现在可以使用 admin / admin123 登录了！")
        print("=" * 50)


if __name__ == "__main__":
    fix_user()

