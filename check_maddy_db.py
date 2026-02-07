#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
检查并修复 Maddy 数据库文件
"""
import sqlite3
import os
from pathlib import Path

db_path = Path("maddy_data/mail.db")

if not db_path.exists():
    print(f"错误: 数据库文件不存在: {db_path}")
    exit(1)

print(f"检查数据库文件: {db_path}")
print(f"文件大小: {db_path.stat().st_size} 字节")

try:
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    cursor = conn.cursor()
    
    # 检查表是否存在
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"\n数据库表: {', '.join(tables) if tables else '(无表)'}")
    
    # 检查用户
    if 'users' in tables:
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        print(f"用户数量: {user_count}")
        
        cursor.execute("SELECT username FROM users")
        users = [row[0] for row in cursor.fetchall()]
        print(f"用户列表: {', '.join(users) if users else '(无用户)'}")
    
    # 检查邮箱
    if 'mboxes' in tables:
        cursor.execute("SELECT COUNT(*) FROM mboxes")
        mbox_count = cursor.fetchone()[0]
        print(f"邮箱数量: {mbox_count}")
        
        cursor.execute("SELECT name, uid FROM mboxes")
        mboxes = cursor.fetchall()
        for name, uid in mboxes:
            print(f"  - {name} (uid: {uid})")
    
    # 检查邮件
    if 'msgs' in tables:
        cursor.execute("SELECT COUNT(*) FROM msgs")
        msg_count = cursor.fetchone()[0]
        print(f"邮件数量: {msg_count}")
    
    # 执行完整性检查
    print("\n执行完整性检查...")
    cursor.execute("PRAGMA integrity_check")
    result = cursor.fetchone()
    if result[0] == 'ok':
        print("[OK] 数据库完整性检查通过")
    else:
        print(f"[ERROR] 数据库完整性检查失败: {result[0]}")
    
    conn.close()
    print("\n数据库文件可以正常访问")
    
except sqlite3.OperationalError as e:
    if "database is locked" in str(e).lower():
        print(f"\n[ERROR] 数据库文件被锁定")
        print("  可能的原因:")
        print("  1. Maddy 容器正在使用数据库")
        print("  2. 其他程序正在访问数据库")
        print("  3. Windows 文件系统锁定问题")
        print("\n建议:")
        print("  1. 停止 Maddy 容器: docker stop maddy")
        print("  2. 等待几秒钟后重试")
        print("  3. 如果问题持续，可能需要重启 Docker Desktop")
    else:
        print(f"\n[ERROR] {e}")
    exit(1)
except Exception as e:
    print(f"\n✗ 错误: {e}")
    import traceback
    traceback.print_exc()
    exit(1)
