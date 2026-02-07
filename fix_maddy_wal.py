#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复 Maddy 数据库 WAL 模式问题
"""
import sqlite3
from pathlib import Path
import subprocess
import time

print("=" * 60)
print("修复 Maddy 数据库 WAL 模式问题")
print("=" * 60)

db_path = Path("maddy_data/mail.db")
if not db_path.exists():
    print(f"[ERROR] 数据库文件不存在: {db_path}")
    exit(1)

# 停止 Maddy 容器
print("\n停止 Maddy 容器...")
stop_result = subprocess.run(["docker", "stop", "maddy"], capture_output=True, text=True)
if stop_result.returncode == 0:
    print("    [OK] Maddy 容器已停止")
else:
    print(f"    [WARNING] 停止容器失败: {stop_result.stderr}")

time.sleep(2)

# 检查并清理 WAL 文件
print("\n检查 WAL 文件...")
wal_path = db_path.with_suffix('.db-wal')
shm_path = db_path.with_suffix('.db-shm')

if wal_path.exists():
    print(f"    找到 WAL 文件: {wal_path}")
    # 合并 WAL 到主数据库
    print("    合并 WAL 到主数据库...")
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    cursor = conn.cursor()
    # 执行 CHECKPOINT 来合并 WAL
    cursor.execute("PRAGMA wal_checkpoint(FULL)")
    result = cursor.fetchone()
    print(f"        CHECKPOINT 结果: {result}")
    conn.close()
    
    if wal_path.exists():
        print(f"    [INFO] WAL 文件仍然存在，可能需要手动删除")
    else:
        print(f"    [OK] WAL 文件已合并")

if shm_path.exists():
    print(f"    找到 SHM 文件: {shm_path}")
    try:
        shm_path.unlink()
        print(f"    [OK] SHM 文件已删除")
    except Exception as e:
        print(f"    [WARNING] 删除 SHM 文件失败: {e}")

# 将数据库从 WAL 模式切换到 DELETE 模式（更稳定）
print("\n切换数据库模式...")
conn = sqlite3.connect(str(db_path), timeout=30.0)
cursor = conn.cursor()

# 检查当前模式
cursor.execute("PRAGMA journal_mode")
current_mode = cursor.fetchone()[0]
print(f"    当前模式: {current_mode}")

if current_mode == "wal":
    print("    切换到 DELETE 模式（更稳定，避免并发问题）...")
    cursor.execute("PRAGMA journal_mode=DELETE")
    new_mode = cursor.fetchone()[0]
    print(f"    新模式: {new_mode}")
    
    # 执行完整性检查
    cursor.execute("PRAGMA integrity_check")
    integrity = cursor.fetchone()[0]
    if integrity == "ok":
        print("    [OK] 数据库完整性检查通过")
    else:
        print(f"    [WARNING] 数据库完整性检查: {integrity}")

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
print("\n已执行的操作：")
print("1. 合并 WAL 文件到主数据库")
print("2. 删除 SHM 文件")
print("3. 将数据库模式从 WAL 切换到 DELETE（更稳定）")
print("\n建议：")
print("1. 在 Thunderbird 中重新同步所有账户")
print("2. 测试发送邮件，看看问题是否解决")
print("3. 如果问题仍然存在，可能需要检查 Maddy 的配置或升级 Maddy 版本")
