#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复 Maddy 数据库中 Sent 文件夹的 specialuse 字段
"""
import sqlite3
from pathlib import Path
import time

print("=" * 60)
print("修复 Maddy 数据库中 Sent 文件夹的 specialuse 字段")
print("=" * 60)

db_path = Path("maddy_data/mail.db")
if not db_path.exists():
    print(f"[ERROR] 数据库文件不存在: {db_path}")
    exit(1)

# 先停止 Maddy 容器以避免数据库锁定
print("\n停止 Maddy 容器以避免数据库锁定...")
import subprocess
stop_result = subprocess.run(["docker", "stop", "maddy"], capture_output=True, text=True)
if stop_result.returncode == 0:
    print("    [OK] Maddy 容器已停止")
else:
    print(f"    [WARNING] 停止容器失败: {stop_result.stderr}")

time.sleep(2)

# 修复数据库
print("\n修复数据库...")
conn = sqlite3.connect(str(db_path), timeout=30.0)
cursor = conn.cursor()

# 修复所有 Sent 文件夹的 specialuse 字段
cursor.execute("""
    SELECT m.id, m.uid, u.username, m.name, m.specialuse
    FROM mboxes m 
    JOIN users u ON m.uid = u.id 
    WHERE m.name = 'Sent'
""")
sent_mboxes = cursor.fetchall()

fixed_count = 0
for mbox_id, uid, username, name, specialuse in sent_mboxes:
    if specialuse != "\\Sent":
        print(f"    修复 {username}/Sent (ID: {mbox_id})...")
        try:
            cursor.execute("""
                UPDATE mboxes 
                SET specialuse = '\\Sent'
                WHERE id = ?
            """, (mbox_id,))
            fixed_count += 1
            print(f"        [OK] specialuse 已更新为 \\Sent")
        except Exception as e:
            print(f"        [ERROR] 更新失败: {e}")

if fixed_count > 0:
    conn.commit()
    print(f"\n[OK] 已修复 {fixed_count} 个 Sent 文件夹的 specialuse 字段")
else:
    print("\n[INFO] 所有 Sent 文件夹的 specialuse 字段已正确")

# 确保其他字段也正确
print("\n检查并修复其他字段...")
cursor.execute("""
    SELECT m.id, m.uid, u.username, m.name, m.uidvalidity, m.uidnext
    FROM mboxes m 
    JOIN users u ON m.uid = u.id 
    WHERE m.name = 'Sent'
""")
sent_mboxes = cursor.fetchall()

for mbox_id, uid, username, name, uidvalidity, uidnext in sent_mboxes:
    needs_update = False
    updates = []
    
    if not uidvalidity or uidvalidity == 0:
        uidvalidity = int(time.time())
        updates.append(f"uidvalidity = {uidvalidity}")
        needs_update = True
    
    if not uidnext or uidnext == 0:
        updates.append("uidnext = 1")
        needs_update = True
    
    if needs_update:
        print(f"    修复 {username}/Sent 的其他字段...")
        update_sql = f"UPDATE mboxes SET {', '.join(updates)} WHERE id = ?"
        try:
            cursor.execute(update_sql, (mbox_id,))
            print(f"        [OK] 字段已更新")
        except Exception as e:
            print(f"        [ERROR] 更新失败: {e}")

if needs_update:
    conn.commit()

conn.close()

# 重启 Maddy 容器
print("\n重启 Maddy 容器...")
start_result = subprocess.run(["docker", "start", "maddy"], capture_output=True, text=True)
if start_result.returncode == 0:
    print("    [OK] Maddy 容器已启动")
    print("    等待容器启动...")
    time.sleep(5)
else:
    print(f"    [ERROR] 启动容器失败: {start_result.stderr}")

print("\n" + "=" * 60)
print("修复完成！")
print("=" * 60)
print("\n建议：")
print("1. 在 Thunderbird 中重新同步所有账户")
print("2. 测试发送邮件，看看问题是否解决")
