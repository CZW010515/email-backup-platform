#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复 test@localhost 的 Sent 文件夹问题
"""
import sqlite3
import ssl
import imaplib
from pathlib import Path
import time

print("=" * 60)
print("修复 test@localhost 的 Sent 文件夹")
print("=" * 60)

db_path = Path("maddy_data/mail.db")
if not db_path.exists():
    print(f"[ERROR] 数据库文件不存在: {db_path}")
    exit(1)

# 检查并修复数据库中的 Sent 文件夹
print("\n检查数据库中的 Sent 文件夹状态...")
conn = sqlite3.connect(str(db_path), timeout=10.0)
cursor = conn.cursor()

# 获取 test@localhost 的用户ID
cursor.execute("SELECT id, username FROM users WHERE username = 'test@localhost'")
user_row = cursor.fetchone()
if not user_row:
    print("[ERROR] 找不到 test@localhost 用户")
    conn.close()
    exit(1)

user_id, username = user_row
print(f"    找到用户: {username} (ID: {user_id})")

# 检查 Sent 文件夹
cursor.execute("SELECT id, name, specialuse FROM mboxes WHERE uid = ? AND name = 'Sent'", (user_id,))
sent_mbox = cursor.fetchone()

if sent_mbox:
    mbox_id, mbox_name, specialuse = sent_mbox
    print(f"    [INFO] Sent 文件夹已存在 (ID: {mbox_id}, specialuse: {specialuse})")
    
    # 检查是否有问题，尝试修复
    print("    尝试修复 Sent 文件夹...")
    try:
        # 确保 specialuse 正确设置
        if specialuse != "\\Sent":
            cursor.execute("UPDATE mboxes SET specialuse = ? WHERE id = ?", ("\\Sent", mbox_id))
            print(f"        [OK] 更新 specialuse 为 \\Sent")
        
        # 确保其他字段正确
        cursor.execute("""
            UPDATE mboxes 
            SET sub = 0, mark = 0, msgsizelimit = 0, uidnext = 1, msgsCount = 0
            WHERE id = ?
        """, (mbox_id,))
        
        # 如果 uidvalidity 为 0 或 NULL，设置一个有效值
        cursor.execute("SELECT uidvalidity FROM mboxes WHERE id = ?", (mbox_id,))
        uidvalidity = cursor.fetchone()[0]
        if not uidvalidity:
            uidvalidity = int(time.time())
            cursor.execute("UPDATE mboxes SET uidvalidity = ? WHERE id = ?", (uidvalidity, mbox_id))
            print(f"        [OK] 设置 uidvalidity = {uidvalidity}")
        
        conn.commit()
        print(f"    [OK] Sent 文件夹已修复")
    except Exception as e:
        print(f"    [ERROR] 修复失败: {e}")
        conn.rollback()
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

# 通过 IMAP 验证和修复
print("\n通过 IMAP 验证 Sent 文件夹...")
try:
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    
    with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context) as mail:
        mail.login("test@localhost", "test123")
        
        # 尝试列出文件夹
        status, folders = mail.list()
        if status == 'OK':
            print("    [OK] 成功连接到 IMAP 服务器")
            sent_found = False
            for folder in folders:
                folder_str = folder.decode() if isinstance(folder, bytes) else str(folder)
                if 'Sent' in folder_str:
                    sent_found = True
                    print(f"        [OK] 找到 Sent 文件夹: {folder_str}")
                    break
            
            if not sent_found:
                print("    [WARNING] IMAP 中未找到 Sent 文件夹，尝试创建...")
                try:
                    result = mail.create("Sent")
                    if result[0] == 'OK':
                        print("        [OK] Sent 文件夹创建成功")
                    else:
                        print(f"        [WARNING] 创建结果: {result}")
                except Exception as e:
                    print(f"        [WARNING] 创建失败: {e}")
            
            # 尝试选择 Sent 文件夹
            try:
                status, data = mail.select("Sent")
                if status == 'OK':
                    print("    [OK] 成功选择 Sent 文件夹")
                    print(f"        邮件数量: {data[0].decode() if data else 'Unknown'}")
                else:
                    print(f"    [WARNING] 选择 Sent 文件夹失败: {status}")
            except Exception as e:
                print(f"    [ERROR] 选择 Sent 文件夹时出错: {e}")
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
        else:
            print(f"    [ERROR] 无法列出文件夹: {status}")
            
except Exception as e:
    print(f"    [ERROR] IMAP 操作失败: {e}")
    import traceback
    traceback.print_exc()

conn.close()

print("\n" + "=" * 60)
print("修复完成！请重新测试发送邮件")
print("=" * 60)
