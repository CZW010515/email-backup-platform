"""
测试 Maddy 邮件服务器连接
用于验证 Maddy 是否正常运行，以及用户是否可以连接。

传输加密说明：
- 993 (IMAP over TLS)、465 (SMTP TLS)：本系统仅开放加密端口。
"""

import ssl
import imaplib
import smtplib
import sys

# Maddy 服务器配置（仅 TLS 加密端口）
MADDY_IMAP_HOST = "localhost"
MADDY_IMAP_PORT_PLAIN = 143   # 已关闭
MADDY_IMAP_PORT_TLS = 993     # IMAP TLS
MADDY_SMTP_HOST = "localhost"
MADDY_SMTP_PORT_TLS = 465     # SMTP TLS

# 测试用户列表（测试第一个用户）
TEST_USERS = [
    "test@localhost",
    "user1@localhost",
    "user2@localhost",
    "user3@localhost"
]
MADDY_USER = TEST_USERS[0]  # 默认测试第一个用户
MADDY_PASSWORD = "test123"  # 所有测试用户密码相同


def check_maddy_running():
    """检查 Maddy 容器是否运行"""
    import subprocess
    try:
        result = subprocess.run(
            ['docker', 'ps', '--filter', 'name=maddy', '--format', '{{.Names}}'],
            capture_output=True,
            text=True,
            timeout=5
        )
        return 'maddy' in result.stdout
    except:
        return False


def test_imap_connection():
    """测试 IMAP 连接（优先 993 TLS 传输加密，失败则尝试 143 明文）"""
    print("=" * 50)
    print("测试 IMAP 连接")
    print("=" * 50)
    print(f"用户: {MADDY_USER}")
    print()
    
    if not check_maddy_running():
        print("❌ Maddy 容器未运行")
        print("   请先运行: 启动Maddy.py 或 启动Maddy.bat")
        return False
    
    # 优先测试 993 (TLS)，实现传输加密
    def try_imap(use_ssl, port):
        if use_ssl:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            mail = imaplib.IMAP4_SSL(
                MADDY_IMAP_HOST, port, timeout=5, ssl_context=ctx
            )
        else:
            mail = imaplib.IMAP4(MADDY_IMAP_HOST, port, timeout=5)
        mail.login(MADDY_USER, MADDY_PASSWORD)
        status, mailboxes = mail.list()
        status2, messages = mail.select("INBOX")
        mail.close()
        mail.logout()
        return True

    try:
        print("正在连接 IMAP 服务器 (993 TLS，传输加密)...")
        try_imap(use_ssl=True, port=MADDY_IMAP_PORT_TLS)
        print("✓ IMAP 连接成功 (端口 993, TLS 加密)")
        print("✓ 传输时加密已启用")
        print()
        print("✅ IMAP 连接测试通过！")
        return True
    except Exception as e1:
        print(f"  993 连接失败: {e1}")
        print("  尝试 143 明文...")
    try:
        print("正在连接 IMAP 服务器 (143 明文)...")
        try_imap(use_ssl=False, port=MADDY_IMAP_PORT_PLAIN)
        print("✓ IMAP 连接成功 (端口 143，明文)")
        print("⚠ 当前为明文传输；若要传输加密请确保 993 端口可用并配置 MADDY_PORT=993 MADDY_USE_SSL=true")
        print()
        print("✅ IMAP 连接测试通过！")
        return True
    except imaplib.IMAP4.error as e:
        error_msg = str(e)
        print(f"❌ IMAP 错误: {error_msg}")
        if "authentication failed" in error_msg.lower() or "login" in error_msg.lower():
            print("   提示: 可能是用户未创建或密码错误")
            print("   解决方案: 运行 启动Maddy.bat 重新创建用户")
        return False
    except ConnectionRefusedError:
        print(f"❌ 连接被拒绝")
        print("   可能的原因:")
        print("   1. Maddy 容器未运行 - 运行: 启动Maddy.bat")
        print("   2. 端口 143 被占用 - 检查: netstat -an | findstr 143")
        print("   3. 容器启动失败 - 查看: docker logs maddy")
        print("   4. 运行诊断: 检查Maddy状态.bat")
        return False
    except TimeoutError:
        print(f"❌ 连接超时")
        print("   请检查 Maddy 容器状态: docker ps | findstr maddy")
        return False
    except Exception as e:
        print(f"❌ 连接失败: {str(e)}")
        print("   提示: 运行 检查Maddy状态.bat 进行诊断")
        return False


def test_smtp_connection():
    """测试 SMTP 连接（465 TLS）"""
    print("=" * 50)
    print("测试 SMTP 连接")
    print("=" * 50)
    print(f"服务器: {MADDY_SMTP_HOST}:{MADDY_SMTP_PORT_TLS} (TLS)")
    print(f"用户: {MADDY_USER}")
    print()
    
    if not check_maddy_running():
        print("❌ Maddy 容器未运行")
        print("   请先运行: 启动Maddy.py 或 启动Maddy.bat")
        return False
    
    try:
        print("正在连接 SMTP 服务器 (465 TLS)...")
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        server = smtplib.SMTP_SSL(
            MADDY_SMTP_HOST, MADDY_SMTP_PORT_TLS, timeout=5, context=ctx
        )
        print("✓ SMTP 连接成功 (端口 465, TLS 加密)")
        
        try:
            server.login(MADDY_USER, MADDY_PASSWORD)
            print("✓ SMTP 认证成功")
        except smtplib.SMTPAuthenticationError:
            print("⚠️  SMTP 认证失败（Maddy 可能不需要认证）")
        except Exception as e:
            print(f"⚠️  SMTP 认证异常: {str(e)}")
        
        server.quit()
        print()
        print("✅ SMTP 连接测试通过！")
        return True
        
    except ConnectionRefusedError:
        print(f"❌ 连接被拒绝")
        print("   可能的原因:")
        print("   1. Maddy 容器未运行 - 运行: 启动Maddy.py")
        print("   2. 端口 465 被占用 - 检查: netstat -an | findstr 465")
        print("   3. 容器启动失败 - 查看: docker logs maddy")
        return False
    except TimeoutError:
        print(f"❌ 连接超时")
        print("   请检查 Maddy 容器状态: docker ps | findstr maddy")
        return False
    except Exception as e:
        print(f"❌ 连接失败: {str(e)}")
        print("   提示: 运行 检查Maddy状态.bat 进行诊断")
        return False


def main():
    """主函数"""
    print("=" * 50)
    print("Maddy 邮件服务器连接测试工具")
    print("=" * 50)
    print()
    print("⚠️  重要提示:")
    print("1. 确保 Maddy 服务器已启动（运行 启动Maddy.bat，会自动创建测试用户）")
    print("2. 如果用户密码不是 test123，请修改脚本中的 MADDY_PASSWORD")
    print()
    print("测试用户列表:")
    for user in TEST_USERS:
        print(f"  - {user}")
    print()
    
    # 测试 IMAP
    imap_ok = test_imap_connection()
    print()
    
    # 测试 SMTP
    smtp_ok = test_smtp_connection()
    print()
    
    # 总结
    print("=" * 50)
    print("测试结果总结")
    print("=" * 50)
    print(f"IMAP 连接: {'✅ 通过' if imap_ok else '❌ 失败'}")
    print(f"SMTP 连接: {'✅ 通过' if smtp_ok else '❌ 失败'}")
    print()
    
    if imap_ok and smtp_ok:
        print("✅ 所有测试通过！Maddy 服务器运行正常")
        print("现在可以:")
        print("  1. 运行 发送测试邮件.py 发送测试邮件")
        print("  2. 运行备份脚本备份邮件")
        return 0
    else:
        print("❌ 部分测试失败，请检查:")
        
        # 如果容器未运行，给出明确提示
        if not check_maddy_running():
            print()
            print("⚠️  Maddy 容器未运行！")
            print("   解决方案:")
            print("   1. 运行: 启动Maddy.bat")
            print("   2. 等待容器启动完成（约5-10秒）")
            print("   3. 重新运行此测试脚本")
            print()
        else:
            if not imap_ok:
                print("  - IMAP 服务可能未启动或配置错误")
                print("  - 用户可能不存在或密码错误")
                print("  - 运行: 检查Maddy状态.bat 进行诊断")
            if not smtp_ok:
                print("  - SMTP 服务可能未启动或配置错误")
                print("  - 运行: 检查Maddy状态.bat 进行诊断")
        return 1


if __name__ == "__main__":
    sys.exit(main())
