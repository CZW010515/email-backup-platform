#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复所有用户的 Sent 文件夹问题
"""
import sqlite3
import ssl
import imaplib
from pathlib import Path
import time

print("=" * 60)
print("修复所有用户的 Sent 文件夹")
print("=" * 60)

# 从 passwd 文件读取所有用户
print("\n读取用户列表...")
passwd_file = Path("maddy_data/passwd")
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
                            users.append(username)
    except Exception as e:
        print(f"    [WARNING] 读取 passwd 文件失败: {e}")
        users = ["test@localhost", "user1@localhost"]

print(f"    找到 {len(users)} 个用户: {users}")

db_path = Path("maddy_data/mail.db")
if not db_path.exists():
    print(f"\n[ERROR] 数据库文件不存在: {db_path}")
    exit(1)

# 修复数据库中的 Sent 文件夹
print("\n修复数据库中的 Sent 文件夹...")
conn = sqlite3.connect(str(db_path), timeout=10.0)
cursor = conn.cursor()

# 获取所有用户
cursor.execute("SELECT id, username FROM users")
all_users = cursor.fetchall()

for user_id, username in all_users:
    print(f"\n处理用户: {username} (ID: {user_id})")
    
    # 检查 Sent 文件夹
    cursor.execute("SELECT id, name, specialuse, uidvalidity FROM mboxes WHERE uid = ? AND name = 'Sent'", (user_id,))
    sent_mbox = cursor.fetchone()
    
    if sent_mbox:
        mbox_id, mbox_name, specialuse, uidvalidity = sent_mbox
        print(f"    [INFO] Sent 文件夹已存在 (ID: {mbox_id})")
        
        # 检查并修复字段
        needs_update = False
        updates = []
        
        if specialuse != "\\Sent":
            updates.append("specialuse = '\\Sent'")
            needs_update = True
        
        if not uidvalidity or uidvalidity == 0:
            uidvalidity = int(time.time())
            updates.append(f"uidvalidity = {uidvalidity}")
            needs_update = True
        
        # 确保其他字段正确
        cursor.execute("SELECT sub, mark, msgsizelimit, uidnext, msgsCount FROM mboxes WHERE id = ?", (mbox_id,))
        sub, mark, msgsizelimit, uidnext, msgsCount = cursor.fetchone()
        
        if sub is None or mark is None or msgsizelimit is None or uidnext is None or msgsCount is None:
            updates.append("sub = 0, mark = 0, msgsizelimit = 0, uidnext = 1, msgsCount = 0")
            needs_update = True
        
        if needs_update:
            update_sql = f"UPDATE mboxes SET {', '.join(updates)} WHERE id = ?"
            try:
                cursor.execute(update_sql, (mbox_id,))
                conn.commit()
                print(f"    [OK] Sent 文件夹已修复")
            except Exception as e:
                print(f"    [ERROR] 修复失败: {e}")
                conn.rollback()
        else:
            print(f"    [OK] Sent 文件夹状态正常")
    else:
        print("    [INFO] Sent 文件夹不存在，创建它...")
        try:
            uidvalidity = int(time.time())
            cursor.execute("""
                INSERT INTO mboxes (uid, name, sub, mark, msgsizelimit, uidnext, uidvalidity, specialuse, msgsCount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (user_id, "Sent", 0, 0, 0, 1, uidvalidity, "\\Sent", 0))
            conn.commit()
            print(f"    [OK] Sent 文件夹创建成功")
        except Exception as e:
            print(f"    [ERROR] 创建失败: {e}")
            conn.rollback()

conn.close()

# 通过 IMAP 验证所有用户的 Sent 文件夹
print("\n" + "=" * 60)
print("通过 IMAP 验证所有用户的 Sent 文件夹...")
print("=" * 60)

context = ssl.create_default_context()
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE
password = "test123"

for username in users:
    print(f"\n验证用户: {username}")
    try:
        with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context) as mail:
            mail.login(username, password)
            
            # 列出文件夹
            status, folders = mail.list()
            if status != 'OK':
                print(f"    [ERROR] 无法列出文件夹: {status}")
                continue
            
            # 检查 Sent 文件夹
            sent_found = False
            for folder in folders:
                folder_str = folder.decode() if isinstance(folder, bytes) else str(folder)
                if 'Sent' in folder_str and '\\Sent' in folder_str:
                    sent_found = True
                    print(f"    [OK] 找到 Sent 文件夹")
                    break
            
            if not sent_found:
                # 检查是否有 Sent 文件夹（可能没有 special-use 标记）
                for folder in folders:
                    folder_str = folder.decode() if isinstance(folder, bytes) else str(folder)
                    if '"Sent"' in folder_str or "'Sent'" in folder_str:
                        sent_found = True
                        print(f"    [WARNING] 找到 Sent 文件夹但缺少 special-use 标记")
                        break
            
            if not sent_found:
                print("    [WARNING] IMAP 中未找到 Sent 文件夹，尝试创建...")
                try:
                    result = mail.create("Sent")
                    if result[0] == 'OK':
                        print("        [OK] Sent 文件夹创建成功")
                        # 尝试设置 special-use
                        try:
                            mail.setacl("Sent", "\\Sent")
                        except:
                            pass  # 忽略 ACL 设置错误
                    else:
                        print(f"        [WARNING] 创建结果: {result}")
                except Exception as e:
                    print(f"        [WARNING] 创建失败: {e}")
            
            # 尝试选择 Sent 文件夹
            try:
                status, data = mail.select("Sent")
                if status == 'OK':
                    msg_count = data[0].decode() if data and data[0] else '0'
                    print(f"    [OK] 成功选择 Sent 文件夹 (邮件数: {msg_count})")
                else:
                    print(f"    [ERROR] 选择 Sent 文件夹失败: {status}")
                    # 尝试重新创建
                    try:
                        result = mail.create("Sent")
                        if result[0] == 'OK':
                            print("        [OK] 重新创建 Sent 文件夹成功")
                            status, data = mail.select("Sent")
                            if status == 'OK':
                                print("        [OK] 现在可以成功选择 Sent 文件夹")
                    except Exception as e2:
                        print(f"        [ERROR] 重新创建失败: {e2}")
            except Exception as e:
                print(f"    [ERROR] 选择 Sent 文件夹时出错: {e}")
                import traceback
                traceback.print_exc()
                
    except Exception as e:
        print(f"    [ERROR] IMAP 操作失败: {e}")
        import traceback
        traceback.print_exc()

print("\n" + "=" * 60)
print("修复完成！")
print("=" * 60)
print("\n建议：")
print("1. 重启 Maddy 容器以确保更改生效")
print("2. 在 Thunderbird 中重新同步所有账户")
print("3. 如果问题仍然存在，尝试在 Thunderbird 中删除并重新添加账户")
