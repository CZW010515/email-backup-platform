#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
自动初始化 Sent 文件夹
在 Maddy 容器启动后自动为所有用户创建 Sent 文件夹
可以集成到启动脚本或作为健康检查使用
"""
import sqlite3
import ssl
import imaplib
import time
import sys
from pathlib import Path

def wait_for_maddy(max_retries=30, delay=2):
    """等待 Maddy 容器完全启动"""
    print("等待 Maddy 容器启动...")
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    
    for i in range(max_retries):
        try:
            with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context, timeout=5) as mail:
                # 尝试连接，不需要登录
                pass
            print(f"    [OK] Maddy 已启动 (尝试 {i+1}/{max_retries})")
            return True
        except Exception:
            if i < max_retries - 1:
                time.sleep(delay)
            else:
                print(f"    [WARNING] Maddy 可能未完全启动，继续尝试...")
    return False

def get_all_users_from_db(db_path):
    """从数据库获取所有用户"""
    try:
        conn = sqlite3.connect(str(db_path), timeout=10.0)
        cursor = conn.cursor()
        cursor.execute("SELECT id, username FROM users")
        users = cursor.fetchall()
        conn.close()
        return users
    except Exception as e:
        print(f"    [ERROR] 读取数据库失败: {e}")
        return []

def get_all_users_from_passwd(passwd_file):
    """从 passwd 文件获取所有用户"""
    users = []
    if passwd_file.exists():
        try:
            with open(passwd_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        parts = line.split(":", 1)
                        if parts:
                            username = parts[0].strip()
                            if username:
                                users.append((username, "test123"))  # 默认密码，实际使用时应该从环境变量或配置文件读取
        except Exception as e:
            print(f"    [WARNING] 读取 passwd 文件失败: {e}")
    return users

def ensure_sent_folder_in_db(db_path, user_id, username):
    """确保数据库中存在 Sent 文件夹记录"""
    try:
        conn = sqlite3.connect(str(db_path), timeout=10.0)
        cursor = conn.cursor()
        
        # 检查 Sent 文件夹是否存在
        cursor.execute("SELECT id FROM mboxes WHERE uid = ? AND name = 'Sent'", (user_id,))
        if cursor.fetchone():
            conn.close()
            return True
        
        # 创建 Sent 文件夹
        uidvalidity = int(time.time())
        cursor.execute("""
            INSERT INTO mboxes (uid, name, sub, mark, msgsizelimit, uidnext, uidvalidity, specialuse, msgsCount)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, "Sent", 0, 0, 0, 1, uidvalidity, "\\Sent", 0))
        
        conn.commit()
        conn.close()
        print(f"        [OK] 在数据库中创建 Sent 文件夹: {username}")
        return True
    except sqlite3.IntegrityError:
        # 文件夹可能已存在（并发创建）
        return True
    except Exception as e:
        print(f"        [ERROR] 数据库操作失败: {e}")
        return False

def ensure_sent_folder_via_imap(username, password):
    """通过 IMAP 确保 Sent 文件夹存在"""
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    
    try:
        with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context, timeout=10) as mail:
            mail.login(username, password)
            
            # 尝试选择 Sent 文件夹
            try:
                status, _ = mail.select("Sent")
                if status == 'OK':
                    return True
            except:
                pass
            
            # 如果选择失败，尝试创建
            try:
                result = mail.create("Sent")
                if result[0] == 'OK':
                    print(f"        [OK] 通过 IMAP 创建 Sent 文件夹: {username}")
                    return True
            except Exception as e:
                err_str = str(e).lower()
                if "already exists" in err_str or "exists" in err_str:
                    return True
                else:
                    print(f"        [WARNING] IMAP 创建失败: {e}")
            
            return False
    except Exception as e:
        print(f"        [WARNING] IMAP 操作失败: {e}")
        return False

def main():
    """主函数：自动初始化所有用户的 Sent 文件夹"""
    print("=" * 70)
    print("自动初始化 Sent 文件夹")
    print("=" * 70)
    
    # 等待 Maddy 启动
    if not wait_for_maddy():
        print("[WARNING] Maddy 可能未完全启动，但继续尝试...")
    
    # 获取数据库路径
    db_path = Path("maddy_data/mail.db")
    passwd_file = Path("maddy_data/passwd")
    
    if not db_path.exists():
        print(f"[ERROR] 数据库文件不存在: {db_path}")
        print("        请确保 Maddy 容器已启动并初始化")
        sys.exit(1)
    
    # 从数据库获取所有用户
    print("\n1. 从数据库获取用户列表...")
    users_from_db = get_all_users_from_db(db_path)
    
    if not users_from_db:
        print("    [WARNING] 数据库中没有用户")
        print("            如果这是首次启动，这是正常的")
        sys.exit(0)
    
    print(f"    找到 {len(users_from_db)} 个用户")
    
    # 从 passwd 文件获取密码（简化版，实际应该从环境变量或配置读取）
    print("\n2. 从 passwd 文件获取用户密码...")
    users_with_password = get_all_users_from_passwd(passwd_file)
    password_map = {username: password for username, password in users_with_password}
    
    # 为每个用户确保 Sent 文件夹存在
    print("\n3. 为所有用户确保 Sent 文件夹存在...")
    success_count = 0
    fail_count = 0
    
    for user_id, username in users_from_db:
        print(f"\n    处理用户: {username} (ID: {user_id})")
        
        # 方法1: 在数据库中创建
        db_ok = ensure_sent_folder_in_db(db_path, user_id, username)
        
        # 方法2: 通过 IMAP 创建（如果数据库方法失败或需要验证）
        password = password_map.get(username, "test123")  # 默认密码
        imap_ok = ensure_sent_folder_via_imap(username, password)
        
        if db_ok or imap_ok:
            success_count += 1
        else:
            fail_count += 1
            print(f"        [WARNING] 无法确保 Sent 文件夹存在")
    
    print("\n" + "=" * 70)
    print(f"初始化完成: 成功 {success_count} 个，失败 {fail_count} 个")
    print("=" * 70)
    
    if fail_count > 0:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()
