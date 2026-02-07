#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试发送邮件并保存到 Sent 文件夹
"""
import smtplib
import ssl
import imaplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

print("=" * 60)
print("测试发送邮件并保存到 Sent 文件夹")
print("=" * 60)

# 配置
smtp_host = "localhost"
smtp_port = 465
imap_host = "localhost"
imap_port = 993
username = "test@localhost"
password = "test123"

# 创建 SSL 上下文
context = ssl.create_default_context()
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE

# 1. 发送邮件
print(f"\n1. 发送邮件...")
try:
    msg = MIMEMultipart()
    msg['From'] = username
    msg['To'] = "user1@localhost"
    msg['Subject'] = f"测试 Sent 保存 - {time.strftime('%Y%m%d %H:%M:%S')}"
    body = "这是一封测试邮件，用于检查 Sent 文件夹是否正常工作。"
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    with smtplib.SMTP_SSL(smtp_host, smtp_port, context=context) as server:
        server.login(username, password)
        server.send_message(msg)
    print("   [OK] 邮件发送成功")
except Exception as e:
    print(f"   [ERROR] 邮件发送失败: {e}")
    exit(1)

# 等待服务器处理
print("\n2. 等待服务器处理...")
time.sleep(3)

# 2. 检查 Sent 文件夹
print("\n3. 检查 Sent 文件夹...")
try:
    with imaplib.IMAP4_SSL(imap_host, imap_port, ssl_context=context) as mail:
        mail.login(username, password)
        
        # 选择 Sent 文件夹
        try:
            status, messages = mail.select("Sent")
            if status == 'OK':
                msg_count = int(messages[0].decode())
                print(f"   [OK] Sent 文件夹可访问，邮件数量: {msg_count}")
                
                if msg_count > 0:
                    # 获取最新的邮件
                    status, msg_ids = mail.search(None, 'ALL')
                    if status == 'OK':
                        msg_id_list = msg_ids[0].split()
                        if msg_id_list:
                            latest_id = msg_id_list[-1]
                            status, msg_data = mail.fetch(latest_id, '(RFC822.HEADER)')
                            if status == 'OK':
                                print(f"   [OK] 成功获取最新邮件 (ID: {latest_id.decode()})")
                            else:
                                print(f"   [WARNING] 无法获取邮件内容")
                else:
                    print(f"   [WARNING] Sent 文件夹为空，邮件可能未保存")
            else:
                print(f"   [ERROR] Sent 文件夹选择失败: {status}")
        except Exception as e:
            print(f"   [ERROR] 无法访问 Sent 文件夹: {e}")
            import traceback
            traceback.print_exc()
            
except Exception as e:
    print(f"   [ERROR] IMAP 连接失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
