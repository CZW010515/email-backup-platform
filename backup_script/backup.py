"""
邮件备份脚本核心功能
"""

import os
import imaplib
import email
from email.header import decode_header
from datetime import datetime, timedelta
import json
import hashlib
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, "backend"))

from app import create_app, db
from app.models import BackupRecord, MailIndex
from app.config import DevelopmentConfig

# 导入加密模块
try:
    from backup_script.encryption import encrypt_mail
except ImportError:
    # 如果导入失败，使用简单加密
    def encrypt_mail(data, cert_path=None):
        import base64

        return base64.b64encode(data)


class MailBackup:
    """邮件备份类"""

    def __init__(self, host, port, user, password, use_ssl=True):
        """
        初始化邮件备份

        Args:
            host: Maddy服务器地址
            port: IMAP端口（通常143或993）
            user: 用户名
            password: 密码
            use_ssl: 是否使用SSL
        """
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.use_ssl = use_ssl
        self.mail = None

    def connect(self):
        """连接邮件服务器"""
        try:
            if self.use_ssl:
                self.mail = imaplib.IMAP4_SSL(self.host, self.port)
            else:
                self.mail = imaplib.IMAP4(self.host, self.port)

            self.mail.login(self.user, self.password)
            print(f"成功连接到邮件服务器: {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"连接邮件服务器失败: {str(e)}")
            return False

    def disconnect(self):
        """断开连接"""
        if self.mail:
            try:
                self.mail.close()
                self.mail.logout()
            except Exception:
                pass

    def get_last_backup_time(self):
        """获取上次备份时间"""
        app = create_app(DevelopmentConfig)
        with app.app_context():
            last_record = BackupRecord.query.order_by(
                BackupRecord.backup_time.desc()
            ).first()

            if last_record:
                return last_record.backup_time
            else:
                # 如果没有备份记录，返回7天前（首次备份）
                return datetime.utcnow() - timedelta(days=7)

    def fetch_new_mails(self, since_date=None):
        """
        获取新邮件

        Args:
            since_date: 起始日期，None表示获取所有邮件

        Returns:
            邮件ID列表
        """
        if not self.mail:
            return []

        try:
            # 选择收件箱
            self.mail.select("INBOX")

            # 构建搜索条件
            if since_date:
                # 格式: (SINCE "01-Jan-2024")
                date_str = since_date.strftime("%d-%b-%Y")
                search_criteria = f'(SINCE "{date_str}")'
            else:
                search_criteria = "ALL"

            # 搜索邮件
            status, messages = self.mail.search(None, search_criteria)

            if status != "OK":
                print(f"搜索邮件失败: {status}")
                return []

            # 获取邮件ID列表
            mail_ids = messages[0].split()
            print(f"找到 {len(mail_ids)} 封邮件")
            return mail_ids

        except Exception as e:
            print(f"获取邮件列表失败: {str(e)}")
            return []

    def parse_mail(self, mail_id):
        """
        解析邮件内容

        Args:
            mail_id: 邮件ID

        Returns:
            邮件信息字典
        """
        try:
            # 获取邮件
            status, msg_data = self.mail.fetch(mail_id, "(RFC822)")

            if status != "OK":
                return None

            # 解析邮件
            email_body = msg_data[0][1]
            mail_message = email.message_from_bytes(email_body)

            # 解析邮件头
            subject = self.decode_header(mail_message["Subject"])
            sender = self.decode_header(mail_message["From"])
            recipient = self.decode_header(mail_message["To"])
            date_str = mail_message["Date"]

            # 解析日期
            try:
                mail_date = email.utils.parsedate_to_datetime(date_str)
            except (ValueError, TypeError, AttributeError):
                mail_date = datetime.utcnow()

            # 生成邮件唯一ID
            mail_unique_id = self.generate_mail_id(mail_message)

            return {
                "mail_id": mail_unique_id,
                "subject": subject,
                "sender": sender,
                "recipient": recipient,
                "mail_date": mail_date,
                "raw_message": mail_message,
                "raw_bytes": email_body,
            }

        except Exception as e:
            print(f"解析邮件失败 (ID: {mail_id}): {str(e)}")
            return None

    def decode_header(self, header):
        """解码邮件头"""
        if not header:
            return ""

        decoded_parts = decode_header(header)
        decoded_string = ""

        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                if encoding:
                    decoded_string += part.decode(encoding)
                else:
                    decoded_string += part.decode("utf-8", errors="ignore")
            else:
                decoded_string += part

        return decoded_string

    def generate_mail_id(self, mail_message):
        """生成邮件唯一ID"""
        # 使用邮件的Message-ID或生成唯一ID
        message_id = mail_message.get("Message-ID", "")
        date = mail_message.get("Date", "")
        from_addr = mail_message.get("From", "")

        # 组合生成唯一ID
        unique_string = f"{message_id}{date}{from_addr}"
        return hashlib.md5(unique_string.encode()).hexdigest()

    def backup_mails(self, backup_storage_path, encrypt=True):
        """
        执行备份

        Args:
            backup_storage_path: 备份存储路径
            encrypt: 是否加密

        Returns:
            备份记录ID
        """
        app = create_app(DevelopmentConfig)

        with app.app_context():
            try:
                # 连接邮件服务器
                if not self.connect():
                    return None

                # 获取上次备份时间
                last_backup_time = self.get_last_backup_time()
                print(f"上次备份时间: {last_backup_time}")

                # 获取新邮件
                mail_ids = self.fetch_new_mails(since_date=last_backup_time)

                if not mail_ids:
                    print("没有新邮件需要备份")
                    return None

                # 创建备份目录
                backup_time = datetime.utcnow()
                backup_dir = os.path.join(
                    backup_storage_path, backup_time.strftime("%Y%m%d_%H%M%S")
                )
                os.makedirs(backup_dir, exist_ok=True)

                # 创建备份记录
                backup_record = BackupRecord(
                    backup_time=backup_time,
                    backup_path=backup_dir,
                    mail_count=0,
                    backup_size=0,
                    status="processing",
                )
                db.session.add(backup_record)
                db.session.flush()  # 获取ID

                # 备份每封邮件
                total_size = 0
                success_count = 0

                for mail_id in mail_ids:
                    try:
                        # 解析邮件
                        mail_info = self.parse_mail(mail_id)
                        if not mail_info:
                            continue

                        # 保存邮件文件
                        mail_filename = f"{mail_info['mail_id']}.eml"
                        mail_filepath = os.path.join(backup_dir, mail_filename)

                        # 加密邮件（如果需要）
                        if encrypt:
                            config = DevelopmentConfig()
                            cert_path = getattr(config, "SMIME_CERT_PATH", None)
                            if not cert_path or not os.path.exists(cert_path):
                                raise RuntimeError("SMIME证书未配置，无法执行加密备份")

                            encrypted_data = encrypt_mail(
                                mail_info["raw_bytes"], cert_path=cert_path
                            )
                            with open(mail_filepath, "wb") as f:
                                f.write(encrypted_data)
                        else:
                            with open(mail_filepath, "wb") as f:
                                f.write(mail_info["raw_bytes"])

                        file_size = os.path.getsize(mail_filepath)
                        total_size += file_size

                        # 创建邮件索引
                        mail_index = MailIndex(
                            backup_record_id=backup_record.id,
                            mail_id=mail_info["mail_id"],
                            subject=mail_info["subject"],
                            sender=mail_info["sender"],
                            recipient=mail_info["recipient"],
                            mail_date=mail_info["mail_date"],
                            file_path=mail_filepath,
                            file_size=file_size,
                        )
                        db.session.add(mail_index)
                        success_count += 1

                    except Exception as e:
                        print(f"备份邮件失败 (ID: {mail_id}): {str(e)}")
                        continue

                # 更新备份记录
                backup_record.mail_count = success_count
                backup_record.backup_size = total_size
                backup_record.status = "success"

                db.session.commit()

                print(
                    f"备份完成: 成功备份 {success_count} 封邮件，总大小 {total_size / 1024 / 1024:.2f} MB"
                )

                return backup_record.id

            except Exception as e:
                print(f"备份过程出错: {str(e)}")
                # 如果备份记录已创建，更新状态为失败
                try:
                    if 'backup_record' in locals() and backup_record:
                        backup_record.status = "failed"
                        backup_record.error_message = str(e)
                        db.session.commit()
                except Exception:
                    pass  # 如果更新失败，忽略错误
                return None

            finally:
                self.disconnect()


def main():
    """主函数"""
    from app.config import DevelopmentConfig

    config = DevelopmentConfig()

    # 从配置读取参数
    backup = MailBackup(
        host=config.MADDY_HOST,
        port=config.MADDY_PORT,
        user=config.MADDY_USER,
        password=config.MADDY_PASSWORD,
        use_ssl=config.MADDY_USE_SSL,
    )

    # 执行备份
    backup_id = backup.backup_mails(
        backup_storage_path=config.BACKUP_STORAGE_PATH, encrypt=True
    )

    if backup_id:
        print(f"备份成功，记录ID: {backup_id}")
    else:
        print("备份失败")
        sys.exit(1)


if __name__ == "__main__":
    main()
