#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试发送邮件并检查 Sent 文件夹
"""
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import imaplib
import time

print("=" * 60)
print("测试邮件发送和 Sent 文件夹")
print("=" * 60)

# 配置
smtp_host = "localhost"
smtp_port = 465
imap_host = "localhost"
imap_port = 993
username = "user1@localhost"
password = "test123"

# 1. 发送邮件
print("\n1. 发送测试邮件...")
try:
    msg = MIMEMultipart()
    msg['From'] = username
    msg['To'] = "test@localhost"
    msg['Subject'] = f"测试邮件 - {time.strftime('%Y%m%d %H:%M:%S')}"
    body = "这是一封测试邮件，用于检查 Sent 文件夹是否正常工作。"
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    # 创建 SSL 上下文，跳过证书验证（仅用于测试环境）
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    with smtplib.SMTP_SSL(smtp_host, smtp_port, context=context) as server:
        server.login(username, password)
        server.send_message(msg)
    print("   [OK] 邮件发送成功")
except Exception as e:
    print(f"   [ERROR] 邮件发送失败: {e}")
    exit(1)

# 等待一下让服务器处理
time.sleep(2)

# 2. 检查 Sent 文件夹
print("\n2. 检查 Sent 文件夹...")
try:
    # 创建 SSL 上下文，跳过证书验证（仅用于测试环境）
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    with imaplib.IMAP4_SSL(imap_host, imap_port, ssl_context=context) as mail:
        mail.login(username, password)
        
        # 列出所有文件夹
        print("   列出所有可用文件夹...")
        try:
            status, folders = mail.list()
            if status == 'OK':
                print(f"   找到 {len(folders)} 个文件夹:")
                for folder in folders:
                    folder_str = folder.decode() if isinstance(folder, bytes) else str(folder)
                    print(f"     - {folder_str}")
            else:
                print(f"   [WARNING] 无法列出文件夹: {status}")
        except Exception as e:
            print(f"   [ERROR] 列出文件夹失败: {e}")
        
        # 检查 INBOX
        print("\n   检查 INBOX...")
        try:
            status, messages = mail.select("INBOX")
            if status == 'OK':
                print(f"   [OK] INBOX 可访问，邮件数量: {messages[0].decode()}")
            else:
                print(f"   [WARNING] INBOX 选择失败: {status}")
        except Exception as e:
            print(f"   [ERROR] 无法访问 INBOX: {e}")
        
        # 尝试选择 Sent 文件夹（尝试不同的名称）
        print("\n   检查 Sent 文件夹...")
        sent_names = ["Sent", "SENT", "\\Sent", "\\SENT"]
        sent_found = False
        for sent_name in sent_names:
            try:
                status, messages = mail.select(sent_name)
                if status == 'OK':
                    print(f"   [OK] {sent_name} 文件夹可访问，邮件数量: {messages[0].decode()}")
                    sent_found = True
                    break
                else:
                    print(f"   [INFO] {sent_name} 选择失败: {status}")
            except Exception as e:
                print(f"   [INFO] {sent_name} 访问失败: {e}")
        
        if not sent_found:
            print("   [WARNING] 未找到可用的 Sent 文件夹")
            print("   这可能是数据库文件访问问题，或者 Sent 文件夹尚未创建")
            
except Exception as e:
    print(f"   [ERROR] IMAP 连接失败: {e}")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
