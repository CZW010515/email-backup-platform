#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
为所有用户创建 Sent 文件夹
"""
import sqlite3
import ssl
import imaplib
from pathlib import Path

print("=" * 60)
print("为所有用户创建 Sent 文件夹")
print("=" * 60)

# 方法1: 通过 IMAP 创建（推荐，因为 Maddy 会自动同步到数据库）
print("\n方法1: 通过 IMAP 创建 Sent 文件夹...")
users = ["test@localhost", "user1@localhost"]
password = "test123"
imap_host = "localhost"
imap_port = 993

context = ssl.create_default_context()
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE

for username in users:
    try:
        print(f"\n  处理用户: {username}")
        with imaplib.IMAP4_SSL(imap_host, imap_port, ssl_context=context) as mail:
            mail.login(username, password)
            
            # 尝试创建 Sent 文件夹
            try:
                result = mail.create("Sent")
                if result[0] == 'OK':
                    print(f"    [OK] Sent 文件夹创建成功")
                else:
                    print(f"    [INFO] Sent 文件夹可能已存在: {result[1][0].decode() if result[1] else 'Unknown'}")
            except Exception as e:
                err_str = str(e)
                if "already exists" in err_str.lower() or "exists" in err_str.lower():
                    print(f"    [INFO] Sent 文件夹已存在")
                else:
                    print(f"    [WARNING] 创建 Sent 文件夹失败: {e}")
                    
    except Exception as e:
        print(f"    [ERROR] 处理用户 {username} 失败: {e}")

# 方法2: 直接在数据库中创建（如果 IMAP 方法失败）
print("\n方法2: 直接在数据库中创建 Sent 文件夹...")
db_path = Path("maddy_data/mail.db")
if db_path.exists():
    try:
        conn = sqlite3.connect(str(db_path), timeout=10.0)
        cursor = conn.cursor()
        
        # 获取所有用户
        cursor.execute("SELECT id, username FROM users")
        users_db = cursor.fetchall()
        
        for user_id, username in users_db:
            # 检查是否已有 Sent 文件夹
            cursor.execute("SELECT id FROM mboxes WHERE uid = ? AND name = 'Sent'", (user_id,))
            if cursor.fetchone():
                print(f"    [INFO] {username} 的 Sent 文件夹已存在")
                continue
            
            # 创建 Sent 文件夹
            try:
                import time
                uidvalidity = int(time.time())
                cursor.execute("""
                    INSERT INTO mboxes (uid, name, sub, mark, msgsizelimit, uidnext, uidvalidity, specialuse, msgsCount)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (user_id, "Sent", 0, 0, 0, 1, uidvalidity, "\\Sent", 0))
                
                # 如果用户没有 inboxId，设置它
                cursor.execute("SELECT inboxId FROM users WHERE id = ?", (user_id,))
                inbox_id = cursor.fetchone()[0]
                if not inbox_id:
                    cursor.execute("SELECT id FROM mboxes WHERE uid = ? AND name = 'INBOX'", (user_id,))
                    inbox_row = cursor.fetchone()
                    if inbox_row:
                        cursor.execute("UPDATE users SET inboxId = ? WHERE id = ?", (inbox_row[0], user_id))
                
                conn.commit()
                print(f"    [OK] {username} 的 Sent 文件夹创建成功")
            except sqlite3.IntegrityError as e:
                print(f"    [INFO] {username} 的 Sent 文件夹可能已存在: {e}")
                conn.rollback()
            except Exception as e:
                print(f"    [ERROR] 为 {username} 创建 Sent 文件夹失败: {e}")
                conn.rollback()
        
        conn.close()
        print("\n[OK] 数据库操作完成")
        
    except Exception as e:
        print(f"\n[ERROR] 数据库操作失败: {e}")
        import traceback
        traceback.print_exc()
else:
    print(f"\n[ERROR] 数据库文件不存在: {db_path}")

print("\n" + "=" * 60)
print("完成！请重新测试发送邮件")
print("=" * 60)
