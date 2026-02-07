#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复 Maddy 数据库访问问题
解决 "unable to open database file" 错误
"""
import subprocess
import time
from pathlib import Path

print("=" * 70)
print("修复 Maddy 数据库访问问题")
print("=" * 70)

# 检查数据库文件
db_path = Path("maddy_data/mail.db")
print(f"\n1. 检查数据库文件...")
if db_path.exists():
    print(f"    [OK] 数据库文件存在: {db_path}")
    print(f"    文件大小: {db_path.stat().st_size} 字节")
else:
    print(f"    [ERROR] 数据库文件不存在")
    exit(1)

# 停止容器
print(f"\n2. 停止 Maddy 容器...")
result = subprocess.run(["docker", "stop", "maddy"], capture_output=True, text=True)
if result.returncode == 0:
    print("    [OK] 容器已停止")
else:
    print(f"    [WARNING] 停止容器失败: {result.stderr}")
time.sleep(2)

# 检查并修复数据库权限
print(f"\n3. 检查数据库文件权限...")
try:
    # 确保文件可读写
    import os
    if os.access(db_path, os.R_OK | os.W_OK):
        print("    [OK] 数据库文件可读写")
    else:
        print("    [WARNING] 数据库文件权限可能有问题")
except Exception as e:
    print(f"    [WARNING] 权限检查失败: {e}")

# 检查 WAL 文件
print(f"\n4. 检查 WAL 文件...")
wal_path = db_path.with_suffix('.db-wal')
shm_path = db_path.with_suffix('.db-shm')

if wal_path.exists():
    print(f"    [INFO] 找到 WAL 文件: {wal_path}")
    try:
        import sqlite3
        conn = sqlite3.connect(str(db_path), timeout=30.0)
        cursor = conn.cursor()
        # 执行 CHECKPOINT 合并 WAL
        cursor.execute("PRAGMA wal_checkpoint(FULL)")
        result = cursor.fetchone()
        print(f"    [OK] WAL checkpoint 完成: {result}")
        conn.close()
    except Exception as e:
        print(f"    [WARNING] WAL checkpoint 失败: {e}")

if shm_path.exists():
    print(f"    [INFO] 找到 SHM 文件: {shm_path}")
    try:
        shm_path.unlink()
        print(f"    [OK] SHM 文件已删除")
    except Exception as e:
        print(f"    [WARNING] 删除 SHM 文件失败: {e}")

# 重启容器
print(f"\n5. 重启 Maddy 容器...")
result = subprocess.run(["docker", "start", "maddy"], capture_output=True, text=True)
if result.returncode == 0:
    print("    [OK] 容器已启动")
    print("    等待容器完全启动...")
    time.sleep(5)
else:
    print(f"    [ERROR] 启动容器失败: {result.stderr}")
    exit(1)

# 验证容器内的数据库访问
print(f"\n6. 验证容器内的数据库访问...")
result = subprocess.run(
    ["docker", "exec", "maddy", "ls", "-la", "/data/mail.db"],
    capture_output=True,
    text=True
)
if result.returncode == 0:
    print("    [OK] 容器内可以访问数据库文件")
    print(f"    输出: {result.stdout.strip()}")
else:
    print(f"    [WARNING] 容器内访问数据库文件失败: {result.stderr}")

# 通过 IMAP 验证 Sent 文件夹
print(f"\n7. 通过 IMAP 验证 Sent 文件夹...")
try:
    import ssl
    import imaplib
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    
    users = [("user1@localhost", "test123")]
    for username, password in users:
        try:
            with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context, timeout=10) as mail:
                mail.login(username, password)
                status, data = mail.select("Sent")
                if status == 'OK':
                    print(f"    [OK] {username} - Sent 文件夹可访问")
                else:
                    print(f"    [WARNING] {username} - Sent 文件夹选择失败: {status}")
        except Exception as e:
            print(f"    [WARNING] {username} - IMAP 操作失败: {e}")
except Exception as e:
    print(f"    [WARNING] IMAP 验证失败: {e}")

print("\n" + "=" * 70)
print("修复完成！")
print("=" * 70)
print("\n建议:")
print("1. 在 Thunderbird 中重新同步文件夹")
print("2. 如果问题仍然存在，可能需要:")
print("   - 检查 Docker 卷挂载是否正确")
print("   - 考虑使用 Docker 命名卷而不是绑定挂载（Windows 环境）")
print("   - 查看 Maddy 日志: docker logs maddy")
print("=" * 70)
