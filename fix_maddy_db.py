#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复 Maddy 数据库文件锁定问题
"""
import sqlite3
import os
import shutil
from pathlib import Path
from datetime import datetime

db_path = Path("maddy_data/mail.db")
backup_path = Path("maddy_data/mail.db.backup")

print("=" * 60)
print("修复 Maddy 数据库文件")
print("=" * 60)

if not db_path.exists():
    print(f"错误: 数据库文件不存在: {db_path}")
    exit(1)

# 备份数据库
print(f"\n1. 备份数据库文件...")
if backup_path.exists():
    backup_path.unlink()
shutil.copy2(db_path, backup_path)
print(f"   已备份到: {backup_path}")

# 尝试修复数据库
print(f"\n2. 检查并修复数据库...")
try:
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    cursor = conn.cursor()
    
    # 执行完整性检查
    cursor.execute("PRAGMA integrity_check")
    result = cursor.fetchone()
    if result[0] != 'ok':
        print(f"   警告: 数据库完整性检查失败: {result[0]}")
    else:
        print(f"   [OK] 数据库完整性检查通过")
    
    # 尝试优化数据库（VACUUM）
    print(f"\n3. 优化数据库...")
    try:
        conn.execute("VACUUM")
        print(f"   [OK] 数据库优化完成")
    except Exception as e:
        print(f"   警告: 数据库优化失败: {e}")
    
    # 设置 WAL 模式（可能有助于解决锁定问题）
    print(f"\n4. 设置数据库模式...")
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
        mode = cursor.fetchone()[0]
        print(f"   [OK] 日志模式设置为: {mode}")
    except Exception as e:
        print(f"   警告: 设置日志模式失败: {e}")
    
    conn.close()
    print(f"\n[OK] 数据库修复完成")
    
except sqlite3.OperationalError as e:
    if "database is locked" in str(e).lower():
        print(f"\n[ERROR] 数据库文件被锁定")
        print("   请确保:")
        print("   1. Maddy 容器已停止")
        print("   2. 没有其他程序正在使用数据库文件")
        print("   3. 如果问题持续，可能需要重启 Docker Desktop")
        exit(1)
    else:
        print(f"\n[ERROR] 数据库操作失败: {e}")
        exit(1)
except Exception as e:
    print(f"\n[ERROR] 未知错误: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

print("\n" + "=" * 60)
print("修复完成！现在可以重新启动 Maddy 容器")
print("=" * 60)
