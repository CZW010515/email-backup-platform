#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
快速修复 Sent 文件夹问题
用于解决"已发送邮件无法进入发件箱"的问题
"""
import sqlite3
import ssl
import imaplib
import time
from pathlib import Path

print("=" * 70)
print("快速修复 Sent 文件夹")
print("=" * 70)

db_path = Path("maddy_data/mail.db")
if not db_path.exists():
    print(f"[ERROR] 数据库文件不存在: {db_path}")
    print("        请先运行: python 启动Maddy.py")
    exit(1)

# 读取用户列表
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
                            users.append((username, "test123"))  # 默认密码
    except Exception as e:
        print(f"[WARNING] 读取 passwd 文件失败: {e}")
        users = [("test@localhost", "test123")]

print(f"\n找到 {len(users)} 个用户")

# 修复数据库中的 Sent 文件夹
print("\n修复数据库中的 Sent 文件夹...")
conn = sqlite3.connect(str(db_path), timeout=10.0)
cursor = conn.cursor()

# 获取所有用户
cursor.execute("SELECT id, username FROM users")
all_users = cursor.fetchall()

fixed_count = 0
for user_id, username in all_users:
    print(f"\n处理用户: {username} (ID: {user_id})")
    
    # 检查 Sent 文件夹
    cursor.execute("SELECT id, specialuse, uidvalidity FROM mboxes WHERE uid = ? AND name = 'Sent'", (user_id,))
    sent_mbox = cursor.fetchone()
    
    if not sent_mbox:
        # 创建 Sent 文件夹
        print(f"  创建 Sent 文件夹...")
        try:
            uidvalidity = int(time.time())
            cursor.execute("""
                INSERT INTO mboxes (uid, name, sub, mark, msgsizelimit, uidnext, uidvalidity, specialuse, msgsCount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (user_id, "Sent", 0, 0, 0, 1, uidvalidity, "\\Sent", 0))
            fixed_count += 1
            print(f"    [OK] Sent 文件夹创建成功")
        except Exception as e:
            print(f"    [ERROR] 创建失败: {e}")
    else:
        mbox_id, specialuse, uidvalidity = sent_mbox
        # 修复字段
        needs_update = False
        if specialuse != "\\Sent":
            cursor.execute("UPDATE mboxes SET specialuse = ? WHERE id = ?", ("\\Sent", mbox_id))
            needs_update = True
            print(f"    [OK] 修复 specialuse 字段")
        if not uidvalidity or uidvalidity == 0:
            uidvalidity = int(time.time())
            cursor.execute("UPDATE mboxes SET uidvalidity = ? WHERE id = ?", (uidvalidity, mbox_id))
            needs_update = True
            print(f"    [OK] 修复 uidvalidity 字段")
        if needs_update:
            fixed_count += 1
        else:
            print(f"    [OK] Sent 文件夹状态正常")

if fixed_count > 0:
    conn.commit()
    print(f"\n[OK] 已修复 {fixed_count} 个用户的 Sent 文件夹")
else:
    print("\n[OK] 所有 Sent 文件夹状态正常")

conn.close()

# 通过 IMAP 验证
print("\n通过 IMAP 验证 Sent 文件夹...")
context = ssl.create_default_context()
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE

for username, password in users:
    print(f"\n验证用户: {username}")
    try:
        with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context) as mail:
            mail.login(username, password)
            
            # 尝试选择 Sent 文件夹
            try:
                status, data = mail.select("Sent")
                if status == 'OK':
                    msg_count = data[0].decode() if data and data[0] else '0'
                    print(f"  [OK] Sent 文件夹可访问 (邮件数: {msg_count})")
                else:
                    print(f"  [WARNING] 选择 Sent 文件夹失败: {status}")
            except Exception as e:
                print(f"  [WARNING] 选择 Sent 文件夹时出错: {e}")
                # 尝试创建
                try:
                    result = mail.create("Sent")
                    if result[0] == 'OK':
                        print(f"  [OK] 通过 IMAP 创建 Sent 文件夹成功")
                except Exception as e2:
                    print(f"  [WARNING] IMAP 创建失败: {e2}")
    except Exception as e:
        print(f"  [WARNING] IMAP 操作失败: {e}")

print("\n" + "=" * 70)
print("修复完成！")
print("=" * 70)
print("\n建议:")
print("1. 重启 Maddy 容器: docker-compose restart maddy")
print("2. 在 Thunderbird 中重新同步文件夹")
print("3. 测试发送邮件，检查是否能保存到 Sent 文件夹")
print("=" * 70)
