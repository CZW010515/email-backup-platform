"""
简单的用户修复脚本（不依赖Flask应用）
"""

import pymysql
import hashlib

# 数据库配置（从config.py中获取）
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '20010515wei',
    'database': 'mail_backup',
    'charset': 'utf8mb4'
}

def fix_user():
    """修复或创建管理员用户"""
    try:
        # 连接数据库
        connection = pymysql.connect(**DB_CONFIG)
        
        try:
            with connection.cursor() as cursor:
                # 删除旧的admin用户
                cursor.execute("DELETE FROM users WHERE username = 'admin'")
                print("已删除旧用户（如果存在）")
                
                # 计算密码哈希
                password = "admin123"
                password_hash = hashlib.sha256(password.encode()).hexdigest()
                
                # 插入新用户
                sql = """
                INSERT INTO users (username, password_hash, role, created_at, updated_at)
                VALUES (%s, %s, %s, NOW(), NOW())
                """
                cursor.execute(sql, ('admin', password_hash, 'admin'))
                
                # 提交事务
                connection.commit()
                
                print("\n" + "=" * 50)
                print("✓ 用户创建成功！")
                print("=" * 50)
                print(f"用户名: admin")
                print(f"密码: admin123")
                print(f"角色: admin")
                print("\n现在可以使用 admin / admin123 登录了！")
                print("=" * 50)
                
                # 验证用户
                cursor.execute("SELECT id, username, role FROM users WHERE username = 'admin'")
                result = cursor.fetchone()
                if result:
                    print(f"\n验证: 用户ID={result[0]}, 用户名={result[1]}, 角色={result[2]}")
                    
        finally:
            connection.close()
            
    except Exception as e:
        print(f"错误: {e}")
        print("\n如果连接失败，请检查:")
        print("1. MySQL服务是否运行")
        print("2. 数据库配置是否正确（在脚本中修改DB_CONFIG）")
        print("3. 数据库mail_backup是否存在")

if __name__ == "__main__":
    fix_user()

