"""
发送测试邮件到本地 Maddy 服务器
用于演示邮件备份系统功能
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import sys

# Maddy 服务器配置
MADDY_SMTP_HOST = "localhost"
MADDY_SMTP_PORT = 25
MADDY_PASSWORD = "test123"  # 所有测试用户密码

# 测试用户列表
TEST_USERS = [
    "test@localhost",
    "user1@localhost",
    "user2@localhost",
    "user3@localhost"
]


def send_test_email(from_address, to_address, subject, body):
    """
    发送测试邮件到 Maddy 服务器

    Args:
        from_address: 发件人地址
        to_address: 收件人地址
        subject: 邮件主题
        body: 邮件正文
    """
    try:
        # 创建邮件消息
        msg = MIMEMultipart()
        msg["From"] = from_address
        msg["To"] = to_address
        msg["Subject"] = subject

        # 添加邮件正文
        msg.attach(MIMEText(body, "plain", "utf-8"))

        # 连接 SMTP 服务器（Maddy 本地服务器，无SSL）
        server = smtplib.SMTP(MADDY_SMTP_HOST, MADDY_SMTP_PORT)

        # 如果需要认证（Maddy 可能需要）
        try:
            server.login(from_address, MADDY_PASSWORD)
        except smtplib.SMTPAuthenticationError:
            print("警告: SMTP 认证失败，尝试直接发送（Maddy可能不需要认证）...")
        except Exception as e:
            print(f"警告: SMTP 认证异常: {e}，尝试直接发送...")

        # 发送邮件
        text = msg.as_string()
        server.sendmail(from_address, [to_address], text)
        server.quit()

        print(f"✅ 邮件发送成功！")
        print(f"   发件人: {from_address}")
        print(f"   收件人: {to_address}")
        print(f"   主题: {subject}")
        return True

    except Exception as e:
        print(f"❌ 邮件发送失败: {str(e)}")
        return False


def send_multiple_test_emails(count=5, mode="interactive"):
    """
    发送多封测试邮件（支持用户间互发）

    Args:
        count: 发送邮件数量
        mode: 发送模式
            - "interactive": 用户间互发（推荐）
            - "self": 自己给自己发
    """
    import random
    
    print(f"\n准备发送 {count} 封测试邮件到 Maddy 服务器...")
    print(f"SMTP 服务器: {MADDY_SMTP_HOST}:{MADDY_SMTP_PORT}")
    if mode == "interactive":
        print(f"模式: 用户间互发（模拟真实邮件场景）")
    else:
        print(f"模式: 自己给自己发")
    print()

    success_count = 0
    
    for i in range(1, count + 1):
        if mode == "interactive":
            # 随机选择发件人和收件人（确保不是同一个人）
            from_user = random.choice(TEST_USERS)
            to_user = random.choice([u for u in TEST_USERS if u != from_user])
        else:
            # 自己给自己发
            from_user = TEST_USERS[0]
            to_user = from_user
        
        subject = f"测试邮件 #{i} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        body = f"""
这是一封测试邮件 #{i}

发送时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
邮件编号: {i}
发件人: {from_user}
收件人: {to_user}

此邮件用于测试邮件备份系统功能。
邮件内容包含中文，用于测试编码处理。

测试内容：
- 邮件主题: {subject}
- 邮件正文: 这是一条测试邮件内容
- 发送时间: {datetime.now().isoformat()}

---
邮件备份系统测试
        """

        print(f"[{i}/{count}] {from_user} → {to_user}: {subject}")
        if send_test_email(from_user, to_user, subject, body):
            success_count += 1
        print()

    print("=" * 50)
    print(f"发送完成！成功: {success_count}/{count}")
    print("=" * 50)

    if success_count == count:
        print("\n✅ 所有测试邮件已发送到 Maddy 服务器")
        print("现在可以运行备份脚本备份这些邮件:")
        print("   python backup_script/backup.py")
    else:
        print(f"\n⚠️  部分邮件发送失败，请检查 Maddy 服务器状态")


def main():
    """主函数"""
    print("=" * 50)
    print("Maddy 邮件服务器测试邮件发送工具")
    print("=" * 50)
    print()
    print("⚠️  重要提示:")
    print("1. 确保 Maddy 服务器已启动（运行 启动Maddy.bat，会自动创建测试用户）")
    print("2. 如果密码不是 test123，请修改脚本中的 MADDY_PASSWORD")
    print()
    print("测试用户列表:")
    for user in TEST_USERS:
        print(f"  - {user}")
    print()

    if len(sys.argv) > 1:
        try:
            count = int(sys.argv[1])
            mode = sys.argv[2] if len(sys.argv) > 2 else "interactive"
            send_multiple_test_emails(count, mode)
        except ValueError:
            print("错误: 参数必须是数字")
            sys.exit(1)
    else:
        print("请选择操作:")
        print("1. 发送 5 封测试邮件（用户间互发，推荐）")
        print("2. 发送 10 封测试邮件（用户间互发）")
        print("3. 发送 20 封测试邮件（用户间互发）")
        print("4. 自定义数量和模式")
        print()

        choice = input("请输入选项 (1-4): ").strip()

        if choice == "1":
            send_multiple_test_emails(5, "interactive")
        elif choice == "2":
            send_multiple_test_emails(10, "interactive")
        elif choice == "3":
            send_multiple_test_emails(20, "interactive")
        elif choice == "4":
            try:
                count = int(input("请输入要发送的邮件数量: "))
                print("\n选择发送模式:")
                print("1. 用户间互发（推荐，模拟真实场景）")
                print("2. 自己给自己发")
                mode_choice = input("请选择 (1-2): ").strip()
                mode = "interactive" if mode_choice == "1" else "self"
                send_multiple_test_emails(count, mode)
            except ValueError:
                print("错误: 请输入有效的数字")
                sys.exit(1)
        else:
            print("无效的选项")
            sys.exit(1)


if __name__ == "__main__":
    main()
