#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
向 Maddy 发送几封测试邮件，便于在前端「手动触发备份」时有邮件可备份。

使用前请确保：
  1. Maddy 已启动（如运行过 启动Maddy.py 且 Docker 中 maddy 在跑）
  2. 本机可访问 localhost:465（SMTP TLS）

用法：
  python send_test_emails.py           # 发 5 封测试邮件到 test@localhost
  python send_test_emails.py -n 3     # 只发 3 封
"""
import os
import sys
import ssl
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import argparse

# 默认与 backend/config 一致
SMTP_HOST = os.environ.get("MADDY_HOST", "localhost")
SMTP_PORT = int(os.environ.get("MADDY_SMTP_PORT", "465"))
SMTP_USER = os.environ.get("MADDY_USER", "test@localhost")
SMTP_PASSWORD = os.environ.get("MADDY_PASSWORD", "test123")


def send_test_emails(count=5):
    """发送 count 封测试邮件到 SMTP_USER 的收件箱"""
    subjects = [
        "【测试备份】邮件备份系统 - 测试邮件 1",
        "【测试备份】项目进度汇报 - 测试邮件 2",
        "【测试备份】会议纪要 - 测试邮件 3",
        "【测试备份】周报 - 测试邮件 4",
        "【测试备份】待办事项 - 测试邮件 5",
    ]
    bodies = [
        "这是一封用于测试邮件备份的邮件。\n\n发送时间：{}\n\n您可以在前端点击「立即备份」后，在备份记录中看到本邮件。",
        "第二封测试邮件，用于验证增量备份能正确拉取多封邮件。\n\n发送时间：{}",
        "第三封测试邮件。\n\n发送时间：{}\n\n请确认备份与恢复功能正常。",
        "第四封测试邮件。\n\n发送时间：{}",
        "第五封测试邮件。\n\n发送时间：{}\n\n测试完成后可删除这些邮件或忽略。",
    ]
    # 循环使用
    while len(subjects) < count:
        subjects.append(f"【测试备份】额外测试邮件 {len(subjects)+1}")
        bodies.append(f"测试邮件正文。发送时间：{{}}")
    subjects = subjects[:count]
    bodies = bodies[:count]

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # 自签名证书

    print(f"连接 SMTP {SMTP_HOST}:{SMTP_PORT} (TLS)...")
    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx) as server:
            server.login(SMTP_USER, SMTP_PASSWORD)
            print(f"登录成功，用户: {SMTP_USER}")
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            for i in range(count):
                msg = MIMEMultipart()
                msg["From"] = SMTP_USER
                msg["To"] = SMTP_USER
                msg["Subject"] = subjects[i]
                body = bodies[i].format(now)
                msg.attach(MIMEText(body, "plain", "utf-8"))
                server.sendmail(SMTP_USER, [SMTP_USER], msg.as_string())
                print(f"  已发送 [{i+1}/{count}] {subjects[i][:40]}...")
            print(f"\n共发送 {count} 封测试邮件到 {SMTP_USER}。")
            print("请到前端「备份记录」页点击「立即备份」，即可备份这些邮件。")
    except smtplib.SMTPAuthenticationError as e:
        print(f"SMTP 登录失败: {e}")
        print("请确认 MADDY_USER / MADDY_PASSWORD 与 maddy_data/passwd 中一致（默认 test@localhost / test123）。")
        sys.exit(1)
    except OSError as e:
        print(f"连接失败: {e}")
        print("请确认 Maddy 已启动且监听 465 端口（如运行 启动Maddy.py）。")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="向 Maddy 发送测试邮件，便于前端触发备份")
    parser.add_argument("-n", "--count", type=int, default=5, help="发送邮件数量，默认 5")
    args = parser.parse_args()
    count = max(1, min(args.count, 20))
    send_test_emails(count)


if __name__ == "__main__":
    main()
