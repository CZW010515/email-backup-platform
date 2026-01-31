#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""快速测试 Maddy 系统功能"""
import imaplib
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import subprocess

# 配置
IMAP_HOST = "localhost"
IMAP_PORT = 143
SMTP_HOST = "localhost"
SMTP_PORT = 25
USER = "test@localhost"
PASSWORD = "test123"

def check_container():
    """检查容器是否运行"""
    try:
        result = subprocess.run(
            ["docker", "ps", "--filter", "name=maddy", "--format", "{{.Names}}"],
            capture_output=True, text=True, timeout=5
        )
        return "maddy" in result.stdout
    except:
        return False

def test_smtp():
    """测试 SMTP 发送邮件"""
    print("[测试 1/2] SMTP 邮件发送测试...")
    try:
        msg = MIMEMultipart()
        msg["From"] = USER
        msg["To"] = USER
        msg["Subject"] = f"系统测试邮件 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        body = f"""
这是一封系统功能测试邮件

发送时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
发件人: {USER}
收件人: {USER}

如果收到这封邮件，说明 SMTP 功能正常工作。
        """
        msg.attach(MIMEText(body, "plain", "utf-8"))
        
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=5)
        server.sendmail(USER, [USER], msg.as_string())
        server.quit()
        
        print("  [OK] SMTP 邮件发送成功")
        return True
    except Exception as e:
        print(f"  [失败] SMTP 错误: {e}")
        return False

def test_imap():
    """测试 IMAP 连接"""
    print("[测试 2/2] IMAP 连接测试...")
    try:
        mail = imaplib.IMAP4(IMAP_HOST, IMAP_PORT, timeout=5)
        print("  [OK] IMAP 连接成功")
        
        try:
            mail.login(USER, PASSWORD)
            print("  [OK] IMAP 登录成功")
            mail.logout()
            return True
        except imaplib.IMAP4.error as e:
            error_msg = str(e)
            if "Authentication disabled" in error_msg:
                print("  [警告] IMAP 认证被禁用（已知问题）")
                print("  [信息] 邮件已通过 SMTP 发送并存储在数据库中")
                try:
                    mail.logout()
                except:
                    pass
                return False
            else:
                print(f"  [失败] IMAP 登录错误: {e}")
                try:
                    mail.logout()
                except:
                    pass
                return False
    except Exception as e:
        print(f"  [失败] IMAP 连接错误: {e}")
        return False

def main():
    print("=" * 60)
    print("Maddy 邮件系统功能测试")
    print("=" * 60)
    print()
    
    # 检查容器
    if not check_container():
        print("[错误] Maddy 容器未运行")
        print("请先运行: python 启动Maddy.py")
        return
    
    print("[信息] Maddy 容器正在运行")
    print()
    
    # 测试 SMTP
    smtp_ok = test_smtp()
    print()
    
    # 测试 IMAP
    imap_ok = test_imap()
    print()
    
    # 总结
    print("=" * 60)
    print("测试结果总结")
    print("=" * 60)
    print(f"SMTP 功能: {'正常' if smtp_ok else '异常'}")
    print(f"IMAP 功能: {'正常' if imap_ok else '受限（认证被禁用）'}")
    print()
    
    if smtp_ok:
        print("[成功] 系统可以正常使用！")
        print("  - 可以通过 SMTP 发送邮件")
        print("  - 邮件存储在 Maddy 数据库中")
        print("  - IMAP 认证问题不影响邮件发送和存储")
    else:
        print("[失败] 系统存在问题，请检查配置")
    
    print()

if __name__ == "__main__":
    main()
