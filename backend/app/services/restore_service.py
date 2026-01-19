"""
恢复服务层
"""
import os
from app import db
from app.models import BackupRecord, MailIndex, RestoreRecord
from backup_script.encryption import decrypt_mail
from app.config import DevelopmentConfig
import imaplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


class RestoreService:
    """恢复服务"""
    
    def __init__(self, host, port, user, password, use_ssl=True):
        """
        初始化恢复服务
        
        Args:
            host: Maddy服务器地址
            port: IMAP端口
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
            except:
                pass
    
    def restore_mails(self, backup_record_id, mail_index_ids, restore_user='admin'):
        """
        恢复邮件到Maddy服务器
        
        Args:
            backup_record_id: 备份记录ID
            mail_index_ids: 邮件索引ID列表
            restore_user: 执行恢复的用户
            
        Returns:
            (success_count, failed_count, error_message)
        """
        from app import create_app
        from app.config import DevelopmentConfig
        
        app = create_app(DevelopmentConfig)
        
        with app.app_context():
            try:
                # 验证备份记录存在
                backup_record = BackupRecord.query.get(backup_record_id)
                if not backup_record:
                    return 0, 0, "备份记录不存在"
                
                # 获取要恢复的邮件
                mails = MailIndex.query.filter(
                    MailIndex.backup_record_id == backup_record_id,
                    MailIndex.id.in_(mail_index_ids)
                ).all()
                
                if not mails:
                    return 0, 0, "没有找到要恢复的邮件"
                
                # 连接Maddy服务器
                config = DevelopmentConfig()
                if not self.connect():
                    return 0, len(mails), "连接邮件服务器失败"
                
                # 选择收件箱
                self.mail.select('INBOX')
                
                success_count = 0
                failed_count = 0
                error_messages = []
                
                # 恢复每封邮件
                for mail_index in mails:
                    try:
                        # 读取备份文件
                        if not os.path.exists(mail_index.file_path):
                            failed_count += 1
                            error_messages.append(f"备份文件不存在: {mail_index.file_path}")
                            continue
                        
                        # 读取加密的邮件数据
                        with open(mail_index.file_path, 'rb') as f:
                            encrypted_data = f.read()
                        
                        # 解密邮件
                        config = DevelopmentConfig()
                        key_path = config.SMIME_KEY_PATH if hasattr(config, 'SMIME_KEY_PATH') else None
                        decrypted_data = decrypt_mail(encrypted_data, key_path=key_path)
                        
                        # 解析邮件
                        mail_message = email.message_from_bytes(decrypted_data)
                        
                        # 转换为字符串格式
                        mail_string = mail_message.as_string()
                        
                        # 恢复到Maddy服务器
                        # 使用APPEND命令将邮件添加到收件箱
                        self.mail.append('INBOX', None, None, mail_string.encode('utf-8'))
                        
                        success_count += 1
                        
                    except Exception as e:
                        failed_count += 1
                        error_msg = f"恢复邮件失败 (ID: {mail_index.id}): {str(e)}"
                        error_messages.append(error_msg)
                        print(error_msg)
                        continue
                
                # 创建恢复记录
                import json
                restore_record = RestoreRecord(
                    backup_record_id=backup_record_id,
                    mail_ids=json.dumps(mail_index_ids),
                    restore_user=restore_user,
                    status='success' if failed_count == 0 else 'partial',
                    error_message='\n'.join(error_messages) if error_messages else None
                )
                db.session.add(restore_record)
                db.session.commit()
                
                return success_count, failed_count, None
                
            except Exception as e:
                error_msg = f"恢复过程出错: {str(e)}"
                print(error_msg)
                
                # 创建失败的恢复记录
                import json
                restore_record = RestoreRecord(
                    backup_record_id=backup_record_id,
                    mail_ids=json.dumps(mail_index_ids),
                    restore_user=restore_user,
                    status='failed',
                    error_message=error_msg
                )
                db.session.add(restore_record)
                db.session.commit()
                
                return 0, len(mail_index_ids), error_msg
                
            finally:
                self.disconnect()

