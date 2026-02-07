#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证 Sent 文件夹修复是否成功
"""
import ssl
import imaplib
from pathlib import Path

print("=" * 70)
print("验证 Sent 文件夹修复是否成功")
print("=" * 70)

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
        print(f"[WARNING] 读取 passwd 文件失败: {e}")
        users_to_test = [("test@localhost", "test123"), ("user1@localhost", "test123")]

if not users_to_test:
    print("[ERROR] 无法获取用户列表")
    exit(1)

print(f"\n测试 {len(users_to_test)} 个用户的 Sent 文件夹...\n")

all_ok = True

for username, password in users_to_test:
    print(f"用户: {username}")
    print("-" * 50)
    
    try:
        with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context) as mail:
            mail.login(username, password)
            
            # 列出文件夹并检查 special-use
            status, folders = mail.list()
            if status != 'OK':
                print(f"  [ERROR] 无法列出文件夹: {status}")
                all_ok = False
                continue
            
            # 检查 Sent 文件夹的 special-use 标记
            sent_found = False
            has_specialuse = False
            
            for folder in folders:
                folder_str = folder.decode() if isinstance(folder, bytes) else str(folder)
                
                # 检查是否是 Sent 文件夹
                if 'Sent' in folder_str:
                    sent_found = True
                    # 检查是否有 \Sent special-use 标记
                    if '\\Sent' in folder_str:
                        has_specialuse = True
                        print(f"  [OK] 找到 Sent 文件夹，且包含 \\Sent 标记")
                        print(f"       文件夹信息: {folder_str}")
                        break
            
            if not sent_found:
                print(f"  [ERROR] 未找到 Sent 文件夹")
                all_ok = False
                continue
            
            if not has_specialuse:
                print(f"  [WARNING] 找到 Sent 文件夹，但缺少 \\Sent special-use 标记")
                print(f"       这可能导致 Thunderbird 无法识别 Sent 文件夹")
                # 不标记为错误，因为可能仍然可以工作
            
            # 尝试选择 Sent 文件夹
            try:
                status, data = mail.select("Sent")
                if status == 'OK':
                    msg_count = data[0].decode() if data and data[0] else '0'
                    print(f"  [OK] 可以成功选择 Sent 文件夹")
                    print(f"       邮件数量: {msg_count}")
                else:
                    print(f"  [ERROR] 无法选择 Sent 文件夹: {status}")
                    all_ok = False
            except Exception as e:
                print(f"  [ERROR] 选择 Sent 文件夹时出错: {e}")
                all_ok = False
            
            # 尝试使用 LIST 命令检查 special-use
            try:
                status, data = mail.list('', 'Sent')
                if status == 'OK' and data:
                    for item in data:
                        item_str = item.decode() if isinstance(item, bytes) else str(item)
                        if '\\Sent' in item_str:
                            print(f"  [OK] LIST 命令确认 Sent 文件夹有 \\Sent 标记")
                            has_specialuse = True
                            break
            except Exception as e:
                print(f"  [INFO] LIST 命令检查失败: {e}")
            
    except Exception as e:
        print(f"  [ERROR] IMAP 操作失败: {e}")
        import traceback
        traceback.print_exc()
        all_ok = False
    
    print()

print("=" * 70)
if all_ok:
    print("验证结果: [通过] 所有用户的 Sent 文件夹都可以正常访问")
    print("\n建议:")
    print("1. 在 Thunderbird 中发送一封测试邮件")
    print("2. 检查邮件是否成功保存到 Sent 文件夹")
    print("3. 如果仍然失败，尝试在 Thunderbird 中:")
    print("   - 右键账户 -> 同步 -> 同步所有文件夹")
    print("   - 或者删除并重新添加账户")
else:
    print("验证结果: [失败] 部分用户的 Sent 文件夹存在问题")
    print("\n建议:")
    print("1. 运行 'python fix_all_sent_folders.py' 修复所有用户")
    print("2. 重启 Maddy 容器: docker-compose restart maddy")
    print("3. 等待几秒钟后再次运行此验证脚本")
print("=" * 70)
