#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
综合诊断和修复 Sent 文件夹问题
解决"已发送邮件无法进入发件箱"的问题
"""
import sqlite3
import ssl
import imaplib
import os
import sys
from pathlib import Path
import time
import subprocess

print("=" * 70)
print("诊断并修复 Sent 文件夹问题")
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
        print("    [WARNING] Maddy 容器可能未运行")
        print("    建议: 运行 'docker-compose up -d' 启动容器")
except Exception as e:
    print(f"    [WARNING] 无法检查容器状态: {e}")

# 检查数据库文件
db_path = Path("maddy_data/mail.db")
print(f"\n2. 检查数据库文件...")
if not db_path.exists():
    print(f"    [ERROR] 数据库文件不存在: {db_path}")
    print("    建议: 检查 Maddy 容器是否正常运行，数据库文件是否已创建")
    exit(1)
else:
    print(f"    [OK] 数据库文件存在: {db_path}")
    # 检查文件权限
    if os.access(db_path, os.R_OK | os.W_OK):
        print(f"    [OK] 数据库文件可读写")
    else:
        print(f"    [WARNING] 数据库文件权限可能有问题")

# 检查数据库完整性
print(f"\n3. 检查数据库完整性...")
try:
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    cursor = conn.cursor()
    
    # 完整性检查
    cursor.execute("PRAGMA integrity_check")
    integrity = cursor.fetchone()[0]
    if integrity == "ok":
        print("    [OK] 数据库完整性检查通过")
    else:
        print(f"    [ERROR] 数据库完整性检查失败: {integrity}")
        print("    建议: 运行 'python fix_maddy_db.py' 修复数据库")
    
    # 检查 journal 模式
    cursor.execute("PRAGMA journal_mode")
    journal_mode = cursor.fetchone()[0]
    print(f"    Journal 模式: {journal_mode}")
    if journal_mode.upper() != "WAL":
        print(f"    [INFO] 建议使用 WAL 模式以提高并发性能")
    
    conn.close()
except sqlite3.OperationalError as e:
    if "database is locked" in str(e).lower():
        print(f"    [ERROR] 数据库文件被锁定")
        print("    可能原因:")
        print("    1. Maddy 容器正在使用数据库")
        print("    2. 其他程序正在访问数据库")
        print("    建议: 停止 Maddy 容器后再运行此脚本")
        exit(1)
    else:
        print(f"    [ERROR] 数据库操作失败: {e}")
        exit(1)
except Exception as e:
    print(f"    [ERROR] 检查数据库时出错: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# 诊断所有用户的 Sent 文件夹
print(f"\n4. 诊断所有用户的 Sent 文件夹...")
conn = sqlite3.connect(str(db_path), timeout=10.0)
cursor = conn.cursor()

# 获取所有用户
cursor.execute("SELECT id, username FROM users")
all_users = cursor.fetchall()

if not all_users:
    print("    [WARNING] 数据库中没有用户")
    conn.close()
    exit(1)

print(f"    找到 {len(all_users)} 个用户")

issues_found = []

for user_id, username in all_users:
    print(f"\n    用户: {username} (ID: {user_id})")
    
    # 检查 Sent 文件夹
    cursor.execute("""
        SELECT id, name, specialuse, uidvalidity, uidnext, msgsCount,
               (SELECT COUNT(*) FROM msgs WHERE mboxId = mboxes.id) as actual_msg_count
        FROM mboxes 
        WHERE uid = ? AND name = 'Sent'
    """, (user_id,))
    sent_mbox = cursor.fetchone()
    
    if not sent_mbox:
        print(f"        [ERROR] Sent 文件夹不存在！")
        issues_found.append((username, "missing"))
    else:
        mbox_id, mbox_name, specialuse, uidvalidity, uidnext, msgsCount, actual_msg_count = sent_mbox
        print(f"        [OK] Sent 文件夹存在 (ID: {mbox_id})")
        
        # 检查各个字段
        issues = []
        
        if specialuse != "\\Sent":
            print(f"        [WARNING] specialuse 不正确: '{specialuse}' (应该是 '\\Sent')")
            issues.append("specialuse")
        
        if not uidvalidity or uidvalidity == 0:
            print(f"        [WARNING] uidvalidity 无效: {uidvalidity}")
            issues.append("uidvalidity")
        
        if not uidnext or uidnext == 0:
            print(f"        [WARNING] uidnext 无效: {uidnext}")
            issues.append("uidnext")
        
        if msgsCount != actual_msg_count:
            print(f"        [WARNING] 邮件计数不匹配: 记录={msgsCount}, 实际={actual_msg_count}")
            issues.append("count_mismatch")
        
        if issues:
            issues_found.append((username, issues))
        else:
            print(f"        [OK] Sent 文件夹状态正常")

conn.close()

# 修复问题
if issues_found:
    print(f"\n5. 修复发现的问题...")
    print(f"    发现 {len(issues_found)} 个用户需要修复")
    
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    cursor = conn.cursor()
    
    for username, issues in issues_found:
        print(f"\n    修复用户: {username}")
        
        # 获取用户ID
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        user_row = cursor.fetchone()
        if not user_row:
            print(f"        [ERROR] 找不到用户: {username}")
            continue
        
        user_id = user_row[0]
        
        # 检查 Sent 文件夹
        cursor.execute("SELECT id, specialuse, uidvalidity FROM mboxes WHERE uid = ? AND name = 'Sent'", (user_id,))
        sent_mbox = cursor.fetchone()
        
        if not sent_mbox or issues == "missing":
            # 创建 Sent 文件夹
            print(f"        创建 Sent 文件夹...")
            try:
                uidvalidity = int(time.time())
                cursor.execute("""
                    INSERT INTO mboxes (uid, name, sub, mark, msgsizelimit, uidnext, uidvalidity, specialuse, msgsCount)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (user_id, "Sent", 0, 0, 0, 1, uidvalidity, "\\Sent", 0))
                conn.commit()
                print(f"        [OK] Sent 文件夹创建成功")
            except sqlite3.IntegrityError:
                print(f"        [INFO] Sent 文件夹可能已存在")
                conn.rollback()
                # 重新获取
                cursor.execute("SELECT id, specialuse, uidvalidity FROM mboxes WHERE uid = ? AND name = 'Sent'", (user_id,))
                sent_mbox = cursor.fetchone()
            except Exception as e:
                print(f"        [ERROR] 创建失败: {e}")
                conn.rollback()
                continue
        
        if sent_mbox:
            mbox_id, specialuse, uidvalidity = sent_mbox
            
            # 修复字段
            updates = []
            params = []
            
            if isinstance(issues, list):
                if "specialuse" in issues or specialuse != "\\Sent":
                    updates.append("specialuse = ?")
                    params.append("\\Sent")
                
                if "uidvalidity" in issues or not uidvalidity or uidvalidity == 0:
                    new_uidvalidity = int(time.time())
                    updates.append("uidvalidity = ?")
                    params.append(new_uidvalidity)
                
                if "uidnext" in issues:
                    updates.append("uidnext = 1")
                
                if "count_mismatch" in issues:
                    # 重新计算邮件数量
                    cursor.execute("SELECT COUNT(*) FROM msgs WHERE mboxId = ?", (mbox_id,))
                    actual_count = cursor.fetchone()[0]
                    updates.append("msgsCount = ?")
                    params.append(actual_count)
            
            if updates:
                params.append(mbox_id)
                update_sql = f"UPDATE mboxes SET {', '.join(updates)} WHERE id = ?"
                try:
                    cursor.execute(update_sql, params)
                    conn.commit()
                    print(f"        [OK] Sent 文件夹已修复")
                except Exception as e:
                    print(f"        [ERROR] 修复失败: {e}")
                    conn.rollback()
            else:
                print(f"        [OK] Sent 文件夹无需修复")
    
    conn.close()
else:
    print(f"\n5. 修复问题...")
    print(f"    [OK] 未发现需要修复的问题")

# 通过 IMAP 验证
print(f"\n6. 通过 IMAP 验证 Sent 文件夹...")
context = ssl.create_default_context()
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE

# 从 passwd 文件读取用户
passwd_file = Path("maddy_data/passwd")
users_to_test = []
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
                            users_to_test.append((username, "test123"))  # 默认密码
    except Exception as e:
        print(f"    [WARNING] 读取 passwd 文件失败: {e}")
        users_to_test = [("test@localhost", "test123"), ("user1@localhost", "test123")]

if not users_to_test:
    print("    [WARNING] 无法获取用户列表，跳过 IMAP 验证")
else:
    for username, password in users_to_test:
        print(f"\n    验证用户: {username}")
        try:
            with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context) as mail:
                mail.login(username, password)
                
                # 列出文件夹
                status, folders = mail.list()
                if status != 'OK':
                    print(f"        [ERROR] 无法列出文件夹: {status}")
                    continue
                
                # 检查 Sent 文件夹
                sent_found = False
                for folder in folders:
                    folder_str = folder.decode() if isinstance(folder, bytes) else str(folder)
                    if '\\Sent' in folder_str and 'Sent' in folder_str:
                        sent_found = True
                        print(f"        [OK] 找到 Sent 文件夹 (带 special-use 标记)")
                        break
                
                if not sent_found:
                    # 检查是否有 Sent 文件夹（可能没有 special-use 标记）
                    for folder in folders:
                        folder_str = folder.decode() if isinstance(folder, bytes) else str(folder)
                        if '"Sent"' in folder_str or "'Sent'" in folder_str:
                            sent_found = True
                            print(f"        [WARNING] 找到 Sent 文件夹但缺少 special-use 标记")
                            break
                
                if not sent_found:
                    print("        [WARNING] IMAP 中未找到 Sent 文件夹")
                    # 尝试创建
                    try:
                        result = mail.create("Sent")
                        if result[0] == 'OK':
                            print("        [OK] Sent 文件夹创建成功")
                            sent_found = True
                        else:
                            print(f"        [WARNING] 创建结果: {result}")
                    except Exception as e:
                        print(f"        [WARNING] 创建失败: {e}")
                
                # 尝试选择 Sent 文件夹
                if sent_found:
                    try:
                        status, data = mail.select("Sent")
                        if status == 'OK':
                            msg_count = data[0].decode() if data and data[0] else '0'
                            print(f"        [OK] 成功选择 Sent 文件夹 (邮件数: {msg_count})")
                        else:
                            print(f"        [ERROR] 选择 Sent 文件夹失败: {status}")
                    except Exception as e:
                        print(f"        [ERROR] 选择 Sent 文件夹时出错: {e}")
                        
        except Exception as e:
            print(f"        [ERROR] IMAP 操作失败: {e}")

print("\n" + "=" * 70)
print("诊断和修复完成！")
print("=" * 70)

# 检查是否有 IMAP special-use 标记问题
imap_issues = False
if users_to_test:
    for username, password in users_to_test:
    try:
        with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context) as mail:
            mail.login(username, password)
            status, folders = mail.list()
            if status == 'OK':
                for folder in folders:
                    folder_str = folder.decode() if isinstance(folder, bytes) else str(folder)
                    if 'Sent' in folder_str and '\\Sent' not in folder_str:
                        imap_issues = True
                        break
    except:
        pass

if imap_issues:
    print("\n[注意] 检测到部分用户的 Sent 文件夹在 IMAP 层面缺少 special-use 标记")
    print("       虽然数据库配置正确，但 Maddy 可能需要重启才能识别")
    print("\n建议的后续步骤:")
    print("1. 重启 Maddy 容器以确保更改生效:")
    print("   docker-compose restart maddy")
    print("\n2. 等待 5-10 秒后运行验证脚本:")
    print("   python 验证Sent文件夹修复.py")
    print("\n3. 在 Thunderbird 中:")
    print("   - 右键点击账户 -> 同步 -> 同步所有文件夹")
    print("   - 或者删除并重新添加账户")
else:
    print("\n建议的后续步骤:")
    print("1. 在 Thunderbird 中:")
    print("   - 右键点击账户 -> 同步 -> 同步所有文件夹")
    print("   - 或者删除并重新添加账户")
    print("\n2. 测试发送邮件，检查是否能成功保存到 Sent 文件夹")
    print("\n3. 如果问题仍然存在:")
    print("   - 运行验证脚本: python 验证Sent文件夹修复.py")
    print("   - 检查 Maddy 容器日志: docker logs maddy")
    print("   - 运行数据库诊断: python diagnose_maddy_db.py")
print("=" * 70)
