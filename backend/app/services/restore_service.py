"""
恢复服务层
"""
import os
import sys
import sqlite3
import shutil
import hashlib
from pathlib import Path
from datetime import datetime
from flask import current_app
from app import db
from app.models import BackupRecord, MailIndex, RestoreRecord
import ssl
import imaplib
import email
from email.utils import getaddresses
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from backup_script.encryption import decrypt_mail
except ImportError:
    # 如果导入失败，使用简单解密
    def decrypt_mail(data, key_path=None):
        import base64
        try:
            return base64.b64decode(data)
        except:
            return data  # 如果没有加密，直接返回


class RestoreService:
    """恢复服务"""
    
    def __init__(self, host, port, user, password, use_ssl=True, maddy_db_path=None, maddy_messages_dir=None):
        """
        初始化恢复服务
        
        Args:
            host: Maddy服务器地址
            port: IMAP端口
            user: 用户名
            password: 密码
            use_ssl: 是否使用SSL
            maddy_db_path: Maddy数据库路径（如果使用数据库模式）
            maddy_messages_dir: Maddy消息目录路径（如果使用数据库模式）
        """
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.use_ssl = use_ssl
        self.mail = None
        self.maddy_db_path = maddy_db_path or (project_root / "maddy_data" / "mail.db")
        self.maddy_messages_dir = maddy_messages_dir or (project_root / "maddy_data" / "messages")
        self.use_database_mode = Path(self.maddy_db_path).exists() and Path(self.maddy_messages_dir).exists()
    
    def _ssl_context(self):
        """用于 TLS 传输加密；自签名证书时跳过验证以便本地可用"""
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx

    def _decode_list_lines(self, data):
        """将 IMAP LIST 返回结果规范化为字符串列表"""
        if not data:
            return []
        lines = []
        for item in data:
            if not item:
                continue
            if isinstance(item, bytes):
                try:
                    lines.append(item.decode("utf-8", errors="ignore"))
                except Exception:
                    lines.append(str(item))
            else:
                lines.append(str(item))
        return lines

    def _extract_mailbox_from_list_line(self, line: str):
        """从 LIST 行中解析 mailbox 名称"""
        if not line:
            return None
        try:
            parts = line.split(' ')
            if not parts:
                return None
            mailbox = parts[-1].strip()
            if mailbox.startswith('"') and mailbox.endswith('"') and len(mailbox) >= 2:
                mailbox = mailbox[1:-1]
            return mailbox.strip() or None
        except Exception:
            return None

    def _is_sent_folder_name(self, folder_name: str):
        """判断给定 folder 名称是否属于 Sent（尽量覆盖层级命名 / 本地化）"""
        if not folder_name:
            return False
        s = folder_name.strip()
        u = s.upper()
        if u in ("SENT", "SENT MESSAGES", "SENTMESSAGES", "SENT-MESSAGES"):
            return True
        if "\\SENT" in u:
            return True
        # 支持层级命名，例如 INBOX.Sent / [Gmail]/Sent Mail 等
        if "SENT" in u and (u.endswith("SENT") or "SENT" in u):
            return True
        if "已发送" in s or "发件箱" in s:
            return True
        return False

    def _discover_sent_mailbox_for_client(self, client):
        """在指定 IMAP client 上发现真实的 Sent mailbox 名称，找不到返回 None"""
        try:
            status, data = client.list()
            if status != "OK":
                return None
            for line in self._decode_list_lines(data):
                upper = line.upper()
                # 优先 special-use: \Sent
                if "\\SENT" in upper:
                    return self._extract_mailbox_from_list_line(line)
            # 再退化到名称匹配
            for line in self._decode_list_lines(data):
                name = self._extract_mailbox_from_list_line(line)
                if self._is_sent_folder_name(name or ""):
                    return name
        except Exception:
            return None
        return None

    def connect(self):
        """连接邮件服务器"""
        try:
            if self.use_ssl:
                self.mail = imaplib.IMAP4_SSL(
                    self.host, self.port, ssl_context=self._ssl_context()
                )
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
            
            success_count = 0
            failed_count = 0
            error_messages = []
            
            cfg = current_app.config
            key_path = cfg.get("SMIME_KEY_PATH")
            
            # 选择恢复方式
            if self.use_database_mode:
                # 数据库模式：直接写入到 Maddy 数据库和 messages 目录
                success_count, failed_count, error_messages_list = self._restore_to_database(mails, key_path)
                # 将错误消息列表转换为字符串
                error_messages = error_messages_list if error_messages_list else []
            else:
                # IMAP模式：通过 IMAP APPEND 恢复，并尽量按原收件人恢复到对应账号的 INBOX
                # 约定：所有本地账户使用同一恢复密码（MADDY_PASSWORD），见 Config.MADDY_PASSWORD。
                imap_clients = {}
                sent_mailboxes = {}

                def get_or_create_client(username: str, force_reconnect: bool = False):
                    """
                    为指定用户获取/创建 IMAP 连接。
                    Maddy 默认允许不同账号使用同一密码（开发环境下），这里统一用 self.password 登录。
                    """
                    if (not force_reconnect) and username in imap_clients:
                        return imap_clients[username]
                    try:
                        # 关闭旧连接（如果需要重连）
                        if force_reconnect and username in imap_clients:
                            try:
                                old = imap_clients.pop(username)
                                old.close()
                                old.logout()
                            except Exception:
                                pass

                        if self.use_ssl:
                            client = imaplib.IMAP4_SSL(
                                self.host, self.port, timeout=10,
                                ssl_context=self._ssl_context()
                            )
                        else:
                            client = imaplib.IMAP4(self.host, self.port, timeout=10)
                        client.login(username, self.password)
                        client.select("INBOX")
                        imap_clients[username] = client
                        return client
                    except Exception as e:
                        msg = f"连接 IMAP 用户 {username} 失败: {e}"
                        print(msg)
                        error_messages.append(msg)
                        return None

                def append_with_retry(username: str, mailbox: str, mail_bytes: bytes, allow_fallback=True):
                    """
                    对 APPEND 做一次自动重试，处理偶发的 EOF（unexpected response: b''）。
                    
                    Args:
                        username: 用户名
                        mailbox: 目标邮箱文件夹
                        mail_bytes: 邮件数据
                        allow_fallback: 如果选择文件夹失败，是否允许回退到 INBOX（默认 True）
                                        对于 Sent 等特殊文件夹，应设置为 False 以避免错误恢复
                    """
                    client = get_or_create_client(username)
                    if not client:
                        return False, f"无法连接 IMAP 用户: {username}"
                    
                    def try_select_and_append(client_obj, target_mailbox):
                        """尝试选择文件夹并追加邮件，返回实际使用的邮箱名称"""
                        actual_mailbox = target_mailbox
                        try:
                            client_obj.select(actual_mailbox)
                        except Exception as select_err:
                            # 如果文件夹不存在，尝试创建它（仅对 Sent 等特殊文件夹）
                            if self._is_sent_folder_name(actual_mailbox) or actual_mailbox.upper() in ("SENT", "\\SENT"):
                                # 检查是否是文件夹不存在的错误
                                err_str = str(select_err).lower()
                                if "does not exist" in err_str or "no such" in err_str or "not found" in err_str:
                                    try:
                                        # 尝试创建 Sent 文件夹
                                        client_obj.create(actual_mailbox)
                                        client_obj.select(actual_mailbox)
                                    except Exception as create_err:
                                        if allow_fallback:
                                            # 允许回退时，尝试使用 INBOX
                                            try:
                                                client_obj.select("INBOX")
                                                actual_mailbox = "INBOX"
                                            except Exception:
                                                raise select_err  # 如果回退也失败，抛出原始错误
                                        else:
                                            # 不允许回退，直接报错
                                            raise Exception(f"无法选择或创建文件夹 {target_mailbox}: {select_err}, 创建尝试: {create_err}")
                                elif not allow_fallback:
                                    # 不允许回退，直接报错
                                    raise select_err
                                else:
                                    # 允许回退，尝试使用 INBOX
                                    try:
                                        client_obj.select("INBOX")
                                        actual_mailbox = "INBOX"
                                    except Exception:
                                        raise select_err
                            elif allow_fallback:
                                # 对于其他文件夹，如果允许回退，尝试使用 INBOX
                                try:
                                    client_obj.select("INBOX")
                                    actual_mailbox = "INBOX"
                                except Exception:
                                    raise select_err
                            else:
                                # 不允许回退，直接报错
                                raise select_err
                        
                        # 追加邮件
                        client_obj.append(actual_mailbox, None, None, mail_bytes)
                        return True, None
                    
                    try:
                        return try_select_and_append(client, mailbox)
                    except (imaplib.IMAP4.abort, imaplib.IMAP4.error, OSError, EOFError) as e:
                        # 典型：unexpected response: b''（服务器断开）
                        client2 = get_or_create_client(username, force_reconnect=True)
                        if not client2:
                            return False, f"IMAP 重连失败: {username}, 原因: {e}"
                        try:
                            return try_select_and_append(client2, mailbox)
                        except Exception as e2:
                            return False, f"IMAP APPEND 失败: {username}, 原因: {e2}"

                # 恢复每封邮件
                for mail_index in mails:
                    try:
                        # 读取备份文件
                        if not os.path.exists(mail_index.file_path):
                            failed_count += 1
                            error_messages.append(f"备份文件不存在: {mail_index.file_path}")
                            continue

                        # 读取邮件数据（可能已加密）
                        with open(mail_index.file_path, "rb") as f:
                            mail_data = f.read()

                        # 尝试解密（如果加密了）
                        try:
                            decrypted_data = decrypt_mail(mail_data, key_path=key_path)
                        except Exception:
                            decrypted_data = mail_data

                        # 解析邮件头，确定收件人 / 发件人
                        mail_message = email.message_from_bytes(decrypted_data)
                        delivered_to = mail_message.get("Delivered-To", "") or ""
                        to_header = mail_message.get("To", "") or ""
                        from_header = mail_message.get("From", "") or ""
                        fallback_recipient = (mail_index.recipient or "")
                        fallback_sender = (mail_index.sender or "")

                        # 根据邮件来源/去向和原始文件夹决定"要恢复到哪个账号"
                        # - 普通邮件（INBOX）：按收件人（Delivered-To / To / 备份时记录的 recipient）恢复
                        # - 发件箱邮件（Sent）：按发件人（From / 备份时记录的 sender）恢复到对应账号的 Sent
                        folder = (getattr(mail_index, "folder", None) or "INBOX").strip()
                        folder_upper = folder.upper()
                        
                        # 调试信息：打印原始文件夹信息
                        print(f"[恢复] 邮件 ID: {mail_index.id}, 原始文件夹: '{folder}' (upper: '{folder_upper}'), From: {from_header}, To: {to_header}, Sender: {fallback_sender}, Recipient: {fallback_recipient}")

                        # 检查是否是 Sent 邮件（支持多种可能的 Sent 文件夹名称）
                        is_sent_mail = self._is_sent_folder_name(folder) or ("\\SENT" in folder_upper)
                        
                        if is_sent_mail:
                            # Sent 邮件：必须恢复到发送者的 Sent 文件夹
                            # 优先使用邮件头中的 From，然后是备份时记录的 sender
                            sender_email = ""
                            if from_header.strip():
                                parsed = getaddresses([from_header])
                                if parsed and parsed[0][1]:
                                    sender_email = parsed[0][1].strip()
                            if (not sender_email) and fallback_sender.strip():
                                parsed = getaddresses([fallback_sender])
                                if parsed and parsed[0][1]:
                                    sender_email = parsed[0][1].strip()
                            
                            if not sender_email:
                                # 如果无法确定发件人，跳过这封邮件并记录错误
                                failed_count += 1
                                error_messages.append(f"恢复 Sent 邮件失败 (ID: {mail_index.id}): 无法确定发件人")
                                print(f"[恢复] 错误: Sent 邮件无法确定发件人，跳过")
                                continue
                            
                            target_user = sender_email
                            if target_user not in sent_mailboxes:
                                client_for_user = get_or_create_client(target_user)
                                sent_mailboxes[target_user] = self._discover_sent_mailbox_for_client(client_for_user) if client_for_user else None
                            discovered = (sent_mailboxes.get(target_user) or "").strip()
                            if not discovered:
                                failed_count += 1
                                error_messages.append(
                                    f"恢复 Sent 邮件失败 (ID: {mail_index.id}): 无法发现目标账号 {target_user} 的 Sent 文件夹"
                                )
                                print(f"[恢复] 错误: 无法发现 {target_user} 的 Sent 文件夹，跳过")
                                continue
                            target_mailbox = discovered
                            allow_fallback = False
                            print(f"[恢复] Sent 邮件: 恢复到 {target_user} 的 {target_mailbox} 文件夹")
                        else:
                            # INBOX 等其他文件夹：按收件人恢复到 INBOX
                            # 重要：INBOX 邮件必须恢复到收件人，不能恢复到发件人
                            user_email = ""
                            if delivered_to.strip():
                                parsed = getaddresses([delivered_to])
                                if parsed and parsed[0][1]:
                                    user_email = parsed[0][1].strip()
                            if (not user_email) and to_header.strip():
                                parsed = getaddresses([to_header])
                                emails = [addr.strip() for _, addr in parsed if addr and addr.strip()]
                                if emails:
                                    user_email = emails[0]
                            if (not user_email) and fallback_recipient.strip():
                                parsed = getaddresses([fallback_recipient])
                                if parsed and parsed[0][1]:
                                    user_email = parsed[0][1].strip()
                            
                            if not user_email:
                                # 如果无法确定收件人，跳过这封邮件并记录错误
                                failed_count += 1
                                error_messages.append(f"恢复 INBOX 邮件失败 (ID: {mail_index.id}): 无法确定收件人")
                                print(f"[恢复] 错误: INBOX 邮件无法确定收件人，跳过")
                                continue
                            
                            target_user = user_email
                            target_mailbox = "INBOX"
                            allow_fallback = True
                            print(f"[恢复] INBOX 邮件: 恢复到 {target_user} 的 {target_mailbox} 文件夹")

                        ok, err = append_with_retry(target_user, target_mailbox, decrypted_data, allow_fallback=allow_fallback)
                        if not ok:
                            failed_count += 1
                            error_messages.append(f"恢复邮件失败 (ID: {mail_index.id}): {err}")
                            continue

                        success_count += 1

                    except Exception as e:
                        failed_count += 1
                        error_msg = f"恢复邮件失败 (ID: {mail_index.id}): {str(e)}"
                        error_messages.append(error_msg)
                        print(error_msg)
                        continue
            
            # 创建恢复记录
            import json
            error_message_str = '\n'.join(error_messages) if error_messages else None
            restore_record = RestoreRecord(
                backup_record_id=backup_record_id,
                mail_ids=json.dumps(mail_index_ids),
                restore_user=restore_user,
                status='success' if failed_count == 0 else ('partial' if success_count > 0 else 'failed'),
                error_message=error_message_str
            )
            db.session.add(restore_record)
            db.session.commit()
            
            return success_count, failed_count, error_message_str
            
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
            # 关闭所有 IMAP 连接
            try:
                # 兼容旧逻辑：如果使用了 self.mail，则关闭
                if not self.use_database_mode and getattr(self, "mail", None):
                    try:
                        self.mail.close()
                        self.mail.logout()
                    except Exception:
                        pass
                # 同时关闭在 IMAP 模式下动态创建的连接
                if "imap_clients" in locals():
                    for c in imap_clients.values():
                        try:
                            c.close()
                            c.logout()
                        except Exception:
                            pass
            finally:
                self.mail = None
    
    def _restore_to_database(self, mails, key_path=None):
        """
        恢复邮件到 Maddy 数据库（数据库模式）
        
        Args:
            mails: 邮件索引列表
            key_path: 解密密钥路径
            
        Returns:
            (success_count, failed_count, error_messages)
        """
        success_count = 0
        failed_count = 0
        error_messages = []
        
        try:
            conn = sqlite3.connect(str(self.maddy_db_path))
            cursor = conn.cursor()
            messages_dir = Path(self.maddy_messages_dir)
            messages_dir.mkdir(parents=True, exist_ok=True)
            
            for mail_index in mails:
                try:
                    # 读取备份文件
                    if not os.path.exists(mail_index.file_path):
                        failed_count += 1
                        error_messages.append(f"备份文件不存在: {mail_index.file_path}")
                        continue
                    
                    # 读取邮件数据
                    with open(mail_index.file_path, 'rb') as f:
                        mail_data = f.read()
                    
                    # 尝试解密（如果加密了）
                    try:
                        decrypted_data = decrypt_mail(mail_data, key_path=key_path)
                    except:
                        decrypted_data = mail_data  # 如果没有加密，直接使用
                    
                    # 生成文件哈希作为文件名
                    file_hash = hashlib.md5(decrypted_data).hexdigest()
                    target_file = messages_dir / file_hash
                    
                    # 复制邮件文件到 messages 目录
                    with open(target_file, 'wb') as f:
                        f.write(decrypted_data)
                    
                    # 解析邮件获取收件人
                    mail_message = email.message_from_bytes(decrypted_data)
                    recipient = mail_message.get("To", "") or mail_message.get("Delivered-To", "")
                    if not recipient:
                        # 使用备份记录中的收件人
                        recipient = mail_index.recipient
                    
                    if not recipient:
                        failed_count += 1
                        error_messages.append(f"无法确定收件人 (ID: {mail_index.id})")
                        continue
                    
                    # 提取用户名（从邮箱地址）
                    if '<' in recipient:
                        user_email = recipient.split('<')[-1].split('>')[0].strip()
                    else:
                        user_email = recipient.strip()
                    
                    if not user_email:
                        failed_count += 1
                        error_messages.append(f"无法解析收件人邮箱 (ID: {mail_index.id}, Recipient: {recipient})")
                        continue
                    
                    # 查找或创建用户
                    cursor.execute("SELECT id FROM users WHERE username = ?", (user_email,))
                    user_row = cursor.fetchone()
                    if user_row:
                        user_id = user_row[0]
                    else:
                        # 创建新用户
                        cursor.execute("INSERT INTO users (username, msgsizelimit, inboxId) VALUES (?, ?, ?)", 
                                     (user_email, None, 0))
                        user_id = cursor.lastrowid
                    
                    # 查找或创建 INBOX
                    cursor.execute("SELECT id FROM mboxes WHERE uid = ? AND name = 'INBOX'", (user_id,))
                    mbox_row = cursor.fetchone()
                    if mbox_row:
                        mbox_id = mbox_row[0]
                    else:
                        # 创建 INBOX
                        uidvalidity = int(datetime.now().timestamp())
                        cursor.execute("""
                            INSERT INTO mboxes (uid, name, sub, mark, msgsizelimit, uidnext, uidvalidity, specialuse, msgsCount)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (user_id, "INBOX", 0, 0, 0, 1, uidvalidity, "\\Inbox", 0))
                        mbox_id = cursor.lastrowid
                        cursor.execute("UPDATE users SET inboxId = ? WHERE id = ?", (mbox_id, user_id))
                    
                    # 解析邮件日期
                    date_str = mail_message.get("Date", "")
                    try:
                        mail_date = email.utils.parsedate_to_datetime(date_str)
                        date_timestamp = int(mail_date.timestamp())
                    except:
                        date_timestamp = int(datetime.now().timestamp())
                    
                    # 生成 bodyStructure（Maddy 需要的格式）
                    # 解析邮件的 Content-Type
                    import json
                    content_type = mail_message.get("Content-Type", "text/plain")
                    if "multipart" in content_type.lower():
                        # 多部分邮件
                        boundary = ""
                        if "boundary=" in content_type:
                            boundary = content_type.split("boundary=")[1].strip().strip('"')
                        body_structure = json.dumps({
                            "MIMEType": "multipart",
                            "MIMESubType": "mixed" if "mixed" in content_type else "alternative",
                            "Params": {"boundary": boundary} if boundary else {}
                        })
                    else:
                        # 单部分邮件
                        parts = content_type.split("/")
                        mime_type = parts[0] if len(parts) > 0 else "text"
                        mime_subtype = parts[1] if len(parts) > 1 else "plain"
                        body_structure = json.dumps({
                            "MIMEType": mime_type,
                            "MIMESubType": mime_subtype,
                            "Params": {}
                        })
                    
                    # 生成 cachedHeader（提取关键邮件头）
                    cached_header_dict = {}
                    for header_name in ["Content-Type", "To", "From", "Subject", "Date", "Message-ID"]:
                        header_value = mail_message.get(header_name, "")
                        if header_value:
                            cached_header_dict[header_name] = [header_value]
                    
                    cached_header = json.dumps(cached_header_dict)
                    
                    # 获取该 mbox 中最大的 msgId，然后递增（确保唯一性）
                    cursor.execute("SELECT MAX(msgId) FROM msgs WHERE mboxId = ?", (mbox_id,))
                    max_msg_id_row = cursor.fetchone()
                    next_msg_id = (max_msg_id_row[0] + 1) if max_msg_id_row[0] is not None else 1
                    
                    # 创建邮件记录
                    cursor.execute("""
                        INSERT INTO msgs (mboxId, msgId, date, bodyLen, mark, bodyStructure, cachedHeader, extBodyKey, seen, compressAlgo, recent)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        mbox_id,
                        next_msg_id,  # msgId (递增，确保唯一)
                        date_timestamp,
                        len(decrypted_data),
                        0,  # mark
                        body_structure,  # bodyStructure (不能为 NULL)
                        cached_header,  # cachedHeader
                        file_hash,  # extBodyKey (使用文件哈希)
                        0,  # seen
                        '',  # compressAlgo（Maddy 要求 string，不能为 NULL）
                        1  # recent
                    ))
                    
                    # 更新 mbox 的邮件计数
                    cursor.execute("UPDATE mboxes SET msgsCount = msgsCount + 1 WHERE id = ?", (mbox_id,))
                    
                    success_count += 1
                    
                except Exception as e:
                    failed_count += 1
                    error_msg = f"恢复邮件失败 (ID: {mail_index.id}): {str(e)}"
                    error_messages.append(error_msg)
                    print(error_msg)
                    import traceback
                    traceback.print_exc()
                    continue
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            error_msg = f"数据库恢复过程出错: {str(e)}"
            print(error_msg)
            import traceback
            traceback.print_exc()
            error_messages.append(error_msg)
        
        return success_count, failed_count, error_messages

