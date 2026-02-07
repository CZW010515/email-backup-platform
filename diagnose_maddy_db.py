#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
诊断 Maddy 数据库问题
"""
import sqlite3
from pathlib import Path

print("=" * 60)
print("诊断 Maddy 数据库问题")
print("=" * 60)

db_path = Path("maddy_data/mail.db")
if not db_path.exists():
    print(f"[ERROR] 数据库文件不存在: {db_path}")
    exit(1)

conn = sqlite3.connect(str(db_path), timeout=10.0)
cursor = conn.cursor()

print("\n1. 检查用户表...")
cursor.execute("SELECT id, username FROM users")
users = cursor.fetchall()
print(f"    找到 {len(users)} 个用户:")
for user_id, username in users:
    print(f"        - {username} (ID: {user_id})")

print("\n2. 检查邮箱文件夹表...")
cursor.execute("""
    SELECT m.id, m.uid, u.username, m.name, m.specialuse, m.uidvalidity, m.uidnext, m.msgsCount
    FROM mboxes m 
    JOIN users u ON m.uid = u.id 
    ORDER BY u.username, m.name
""")
mboxes = cursor.fetchall()
print(f"    找到 {len(mboxes)} 个邮箱文件夹:")
for mbox_id, uid, username, name, specialuse, uidvalidity, uidnext, msgsCount in mboxes:
    print(f"        - {username}/{name} (ID: {mbox_id}, specialuse: {specialuse}, uidvalidity: {uidvalidity}, msgs: {msgsCount})")

print("\n3. 检查邮件表...")
cursor.execute("SELECT COUNT(*) FROM msgs")
msg_count = cursor.fetchone()[0]
print(f"    总邮件数: {msg_count}")

print("\n4. 检查 Sent 文件夹状态...")
cursor.execute("""
    SELECT m.id, m.uid, u.username, m.name, m.specialuse, m.uidvalidity, m.uidnext, m.msgsCount,
           (SELECT COUNT(*) FROM msgs WHERE mboxId = m.id) as actual_msg_count
    FROM mboxes m 
    JOIN users u ON m.uid = u.id 
    WHERE m.name = 'Sent'
    ORDER BY u.username
""")
sent_mboxes = cursor.fetchall()
print(f"    找到 {len(sent_mboxes)} 个 Sent 文件夹:")
for row in sent_mboxes:
    mbox_id, uid, username, name, specialuse, uidvalidity, uidnext, msgsCount, actual_msg_count = row
    print(f"        - {username}/Sent:")
    print(f"            mboxId: {mbox_id}, uidvalidity: {uidvalidity}, uidnext: {uidnext}")
    print(f"            msgsCount (记录): {msgsCount}, actual_msg_count (实际): {actual_msg_count}")
    if msgsCount != actual_msg_count:
        print(f"            [WARNING] 邮件计数不匹配！")

print("\n5. 检查数据库完整性...")
cursor.execute("PRAGMA integrity_check")
integrity = cursor.fetchone()[0]
if integrity == "ok":
    print("    [OK] 数据库完整性检查通过")
else:
    print(f"    [ERROR] 数据库完整性检查失败: {integrity}")

print("\n6. 检查数据库锁状态...")
cursor.execute("PRAGMA journal_mode")
journal_mode = cursor.fetchone()[0]
print(f"    Journal mode: {journal_mode}")

conn.close()

print("\n" + "=" * 60)
print("诊断完成")
print("=" * 60)
