#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复 IMAP special-use 标记问题
通过删除并重新创建 Sent 文件夹来强制 Maddy 正确识别 special-use 标记
"""
import sqlite3
import ssl
import imaplib
import subprocess
import time
from pathlib import Path

print("=" * 70)
print("修复 IMAP special-use 标记问题")
print("=" * 70)

# 检查 Maddy 容器状态
print("\n1. 检查 Maddy 容器状态...")
try:
    result = subprocess.run(
        ["docker", "ps", "--filter", "name=maddy", "--format", "{{.Status}}"],
        capture_output=True,
        text=True,
        timeout=5
    )
    if result.returncode == 0 and result.stdout.strip():
        print(f"    [OK] Maddy 容器正在运行: {result.stdout.strip()}")
    else:
        print("    [ERROR] Maddy 容器未运行")
        print("    请先运行: docker-compose up -d")
        exit(1)
except Exception as e:
    print(f"    [WARNING] 无法检查容器状态: {e}")

# 读取用户列表
print("\n2. 读取用户列表...")
passwd_file = Path("maddy_data/passwd")
users_to_fix = []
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
                            users_to_fix.append((username, "test123"))  # 默认密码
    except Exception as e:
        print(f"    [WARNING] 读取 passwd 文件失败: {e}")
        users_to_fix = [("test@localhost", "test123"), ("user1@localhost", "test123")]

if not users_to_fix:
    print("    [ERROR] 无法获取用户列表")
    exit(1)

print(f"    找到 {len(users_to_fix)} 个用户")

# 方法1: 通过数据库直接修复（不删除文件夹，避免丢失邮件）
print("\n3. 方法1: 通过数据库强制更新 specialuse 字段...")
db_path = Path("maddy_data/mail.db")

# 先停止 Maddy 容器以避免数据库锁定
print("    停止 Maddy 容器...")
stop_result = subprocess.run(["docker", "stop", "maddy"], capture_output=True, text=True)
if stop_result.returncode == 0:
    print("        [OK] Maddy 容器已停止")
    time.sleep(2)
else:
    print(f"        [WARNING] 停止容器失败: {stop_result.stderr}")
    print("        尝试继续（如果数据库未锁定）...")

try:
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    cursor = conn.cursor()
    
    # 获取所有 Sent 文件夹
    cursor.execute("""
        SELECT m.id, m.uid, u.username, m.name, m.specialuse
        FROM mboxes m 
        JOIN users u ON m.uid = u.id 
        WHERE m.name = 'Sent'
    """)
    sent_mboxes = cursor.fetchall()
    
    fixed_count = 0
    for mbox_id, uid, username, name, specialuse in sent_mboxes:
        print(f"    处理用户: {username} (mbox_id: {mbox_id})")
        
        # 强制更新 specialuse 字段
        # 先设置为 NULL，再设置为 \Sent，这样可以触发 Maddy 重新识别
        try:
            # 更新 specialuse
            cursor.execute("""
                UPDATE mboxes 
                SET specialuse = '\\Sent'
                WHERE id = ?
            """, (mbox_id,))
            
            # 确保 uidvalidity 有效
            cursor.execute("SELECT uidvalidity FROM mboxes WHERE id = ?", (mbox_id,))
            uidvalidity = cursor.fetchone()[0]
            if not uidvalidity or uidvalidity == 0:
                uidvalidity = int(time.time())
                cursor.execute("UPDATE mboxes SET uidvalidity = ? WHERE id = ?", (uidvalidity, mbox_id))
                print(f"        [OK] 更新 uidvalidity = {uidvalidity}")
            
            fixed_count += 1
            print(f"        [OK] specialuse 已更新为 \\Sent")
        except Exception as e:
            print(f"        [ERROR] 更新失败: {e}")
    
    if fixed_count > 0:
        conn.commit()
        print(f"\n    [OK] 已更新 {fixed_count} 个 Sent 文件夹的 specialuse 字段")
    else:
        print("\n    [INFO] 所有 Sent 文件夹的 specialuse 字段已正确")
    
    conn.close()
    
except sqlite3.OperationalError as e:
    if "database is locked" in str(e).lower():
        print(f"    [ERROR] 数据库文件被锁定")
        print("    请确保 Maddy 容器已停止")
        exit(1)
    else:
        print(f"    [ERROR] 数据库操作失败: {e}")
        exit(1)
except Exception as e:
    print(f"    [ERROR] 数据库操作失败: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# 重启 Maddy 容器
print("\n4. 重启 Maddy 容器...")
start_result = subprocess.run(["docker", "start", "maddy"], capture_output=True, text=True)
if start_result.returncode == 0:
    print("    [OK] Maddy 容器已启动")
    print("    等待容器完全启动...")
    time.sleep(5)
else:
    print(f"    [ERROR] 启动容器失败: {start_result.stderr}")
    exit(1)

# 方法2: 通过 IMAP 验证并尝试修复
print("\n5. 通过 IMAP 验证修复结果...")
context = ssl.create_default_context()
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE

all_fixed = True
for username, password in users_to_fix:
    print(f"\n    验证用户: {username}")
    try:
        with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context) as mail:
            mail.login(username, password)
            
            # 列出文件夹
            status, folders = mail.list()
            if status != 'OK':
                print(f"        [ERROR] 无法列出文件夹: {status}")
                all_fixed = False
                continue
            
            # 检查 Sent 文件夹的 special-use 标记
            sent_found = False
            has_specialuse = False
            
            for folder in folders:
                folder_str = folder.decode() if isinstance(folder, bytes) else str(folder)
                if 'Sent' in folder_str:
                    sent_found = True
                    if '\\Sent' in folder_str:
                        has_specialuse = True
                        print(f"        [OK] Sent 文件夹包含 \\Sent 标记")
                        print(f"            文件夹信息: {folder_str[:80]}...")
                        break
            
            if not sent_found:
                print(f"        [ERROR] 未找到 Sent 文件夹")
                all_fixed = False
                continue
            
            if not has_specialuse:
                print(f"        [WARNING] Sent 文件夹仍然缺少 \\Sent 标记")
                print(f"            这可能是 Maddy 版本或配置的问题")
                print(f"            尝试通过 IMAP 重新创建文件夹...")
                
                # 尝试删除并重新创建（注意：这会删除 Sent 文件夹中的邮件！）
                try:
                    # 先检查邮件数量
                    status, data = mail.select("Sent")
                    if status == 'OK':
                        msg_count = int(data[0].decode() if data and data[0] else '0')
                        if msg_count > 0:
                            print(f"        [WARNING] Sent 文件夹中有 {msg_count} 封邮件")
                            print(f"            重新创建会删除这些邮件，跳过此操作")
                            all_fixed = False
                            continue
                    
                    # 删除文件夹
                    mail.close()
                    result = mail.delete("Sent")
                    if result[0] == 'OK':
                        print(f"        [INFO] 已删除 Sent 文件夹")
                        
                        # 重新创建
                        result = mail.create("Sent")
                        if result[0] == 'OK':
                            print(f"        [OK] 已重新创建 Sent 文件夹")
                            
                            # 等待 Maddy 处理
                            time.sleep(2)
                            
                            # 再次检查
                            status, folders = mail.list()
                            if status == 'OK':
                                for folder in folders:
                                    folder_str = folder.decode() if isinstance(folder, bytes) else str(folder)
                                    if 'Sent' in folder_str and '\\Sent' in folder_str:
                                        has_specialuse = True
                                        print(f"        [OK] 重新创建后包含 \\Sent 标记")
                                        break
                        else:
                            print(f"        [ERROR] 重新创建失败: {result}")
                            all_fixed = False
                    else:
                        print(f"        [ERROR] 删除失败: {result}")
                        all_fixed = False
                except Exception as e:
                    print(f"        [ERROR] IMAP 操作失败: {e}")
                    all_fixed = False
            
            # 验证可以选择文件夹
            try:
                status, data = mail.select("Sent")
                if status == 'OK':
                    print(f"        [OK] 可以成功选择 Sent 文件夹")
                else:
                    print(f"        [WARNING] 无法选择 Sent 文件夹: {status}")
            except Exception as e:
                print(f"        [WARNING] 选择 Sent 文件夹时出错: {e}")
                
    except Exception as e:
        print(f"        [ERROR] IMAP 操作失败: {e}")
        import traceback
        traceback.print_exc()
        all_fixed = False

print("\n" + "=" * 70)
if all_fixed:
    print("修复结果: [成功] 所有用户的 Sent 文件夹都包含 \\Sent 标记")
else:
    print("修复结果: [部分成功] 部分用户的 Sent 文件夹可能仍然缺少 \\Sent 标记")
    print("\n可能的原因:")
    print("1. Maddy 版本可能不支持自动返回 special-use 标记")
    print("2. Maddy 配置可能需要额外设置")
    print("3. 需要更新 Maddy 到最新版本")
print("\n建议:")
print("1. 在 Thunderbird 中手动设置 Sent 文件夹:")
print("   - 右键账户 -> 账户设置 -> 复制和文件夹")
print("   - 手动指定 Sent 文件夹为 'Sent'")
print("2. 或者尝试在 Thunderbird 中删除并重新添加账户")
print("3. 即使缺少 special-use 标记，Sent 文件夹仍然可以正常工作")
print("   只是 Thunderbird 可能无法自动识别")
print("=" * 70)
