"""
测试Maddy连接
"""
import imaplib

print("测试连接到Maddy邮件服务器...")

try:
    # 连接IMAP服务器（非TLS端口）
    mail = imaplib.IMAP4('localhost', 143)
    print("✓ 连接成功！")
    
    # 尝试登录（如果已创建用户）
    # mail.login('test@localhost', 'password')
    # print("✓ 登录成功！")
    
    mail.logout()
    print("✓ 连接测试完成")
except Exception as e:
    print(f"✗ 连接失败: {e}")
    print("\n注意：如果提示'LOGIN failed'，需要先创建用户账户")


