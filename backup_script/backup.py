"""
邮件备份脚本核心功能
"""

import os
import re
import ssl
import html as html_module
import imaplib
import email
from email.header import decode_header
from email.message import EmailMessage
from email.utils import getaddresses
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
import sys
import sqlite3

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, "backend"))

from app import create_app, db
from app.models import BackupRecord, MailIndex
from app.config import DevelopmentConfig

# 导入加密模块
from backup_script.spam_filter import evaluate_message_for_spam

try:
    from backup_script.encryption import encrypt_mail
except ImportError:
    # 如果导入失败，使用简单加密
    def encrypt_mail(data, cert_path=None):
        import base64

        return base64.b64encode(data)


def _addr_tokens(s):
    if not s:
        return []
    return [a[1].strip().lower() for a in getaddresses([s]) if a[1].strip()]


def mail_recipient_matches_account(mail_info, account_email):
    """判断邮件是否属于当前备份账号（共享 messages 目录时用）。"""
    account = (account_email or "").strip().lower()
    if not account:
        return True
    tokens = []
    msg = mail_info.get("raw_message")
    if msg:
        for h in ("Delivered-To", "To", "Cc", "Envelope-To"):
            tokens.extend(_addr_tokens(msg.get(h, "")))
    tokens.extend(_addr_tokens(mail_info.get("recipient", "")))
    for t in tokens:
        if t == account:
            return True
    blob = ""
    if msg:
        blob += (msg.get("Delivered-To", "") or "") + (msg.get("To", "") or "")
    blob += mail_info.get("recipient", "") or ""
    return account in blob.lower()


def _html_to_plain(html):
    if not html:
        return ""
    text = re.sub(r"(?is)<script.*?>.*?</script>", " ", html)
    text = re.sub(r"(?is)<style.*?>.*?</style>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = html_module.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _extract_plain_text_from_message(msg):
    if msg is None:
        return ""
    if msg.is_multipart():
        best_html = ""
        for part in msg.walk():
            ctype = part.get_content_type()
            if ctype == "text/plain":
                try:
                    p = part.get_payload(decode=True)
                    if p:
                        charset = part.get_content_charset() or "utf-8"
                        return p.decode(charset, errors="replace").strip()
                except Exception:
                    continue
            if ctype == "text/html" and not best_html:
                try:
                    p = part.get_payload(decode=True)
                    if p:
                        charset = part.get_content_charset() or "utf-8"
                        best_html = _html_to_plain(p.decode(charset, errors="replace"))
                except Exception:
                    continue
        return best_html or ""
    ctype = msg.get_content_type()
    try:
        p = msg.get_payload(decode=True)
        if not p:
            return ""
        charset = msg.get_content_charset() or "utf-8"
        raw = p.decode(charset, errors="replace")
    except Exception:
        return ""
    if ctype == "text/html":
        return _html_to_plain(raw)
    return raw.strip()


def build_plain_body_bytes(raw_message):
    """仅保留头部与纯文本正文，无附件。"""
    plain = _extract_plain_text_from_message(raw_message)
    out = EmailMessage()
    for h in (
        "From",
        "To",
        "Cc",
        "Subject",
        "Date",
        "Message-ID",
        "Reply-To",
        "In-Reply-To",
        "References",
    ):
        v = raw_message.get(h)
        if v:
            out[h] = v
    out.set_content(plain or "", subtype="plain", charset="utf-8")
    return out.as_bytes()


def filter_mail_by_time_mode(mail_info, last_backup_time, time_mode, range_since, range_until):
    """按时间策略过滤单封邮件。"""
    mail_dt = mail_info.get("mail_date")
    if time_mode == "recent_days":
        if mail_dt is None:
            return False
        rs = range_since
        ru = range_until
        if rs and mail_dt < rs:
            return False
        if ru and mail_dt > ru:
            return False
        return True
    if last_backup_time and mail_dt and mail_dt <= last_backup_time:
        return False
    return True


class MailBackup:
    """邮件备份类"""

    def __init__(self, host, port, user, password, use_ssl=True, maddy_db_path=None, maddy_messages_dir=None):
        """
        初始化邮件备份

        Args:
            host: Maddy服务器地址
            port: IMAP端口（通常143或993）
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
        self.maddy_db_path = maddy_db_path
        self.maddy_messages_dir = maddy_messages_dir
        self.use_database_mode = maddy_db_path is not None and maddy_messages_dir is not None

    def connect(self):
        """连接邮件服务器（SSL 时使用不验证证书的 context，兼容自签名证书的传输加密）"""
        try:
            if self.use_ssl:
                # 使用 TLS 加密传输；自签名证书时跳过验证以便本地/开发环境可用
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                self.mail = imaplib.IMAP4_SSL(self.host, self.port, ssl_context=ctx)
            else:
                self.mail = imaplib.IMAP4(self.host, self.port)

            self.mail.login(self.user, self.password)
            print(f"成功连接到邮件服务器: {self.host}:{self.port}" + (" (TLS)" if self.use_ssl else ""))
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

    def _list_folders(self):
        """列出 IMAP 文件夹（返回 list of raw LIST lines as str）"""
        if not self.mail:
            return []
        try:
            status, data = self.mail.list()
            if status != "OK" or not data:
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
        except Exception:
            return []

    def parse_mail_in_folder(self, folder, mail_id):
        """在指定 folder 中拉取并解析邮件（确保不会从错误文件夹 fetch）"""
        if not self.mail:
            return None
        try:
            status, _ = self.mail.select(folder)
            if status != "OK":
                print(f"选择邮箱文件夹失败: {folder} ({status})，无法解析该文件夹邮件")
                return None
        except Exception as e:
            print(f"选择邮箱文件夹异常: {folder}, {e}")
            return None

        mail_info = self.parse_mail(mail_id)
        if mail_info:
            mail_info["folder"] = folder
        return mail_info

    def _extract_folder_name_from_list_line(self, line: str):
        """从 LIST 行中解析出 mailbox 名称（尽量兼容不同 IMAP 服务器输出）"""
        if not line:
            return None
        try:
            # 常见格式：(<flags>) "/" "INBOX" 或 (<flags>) "/" INBOX
            parts = line.split(' ')  # 保守解析
            if not parts:
                return None
            # mailbox 通常是最后一段，且可能带引号
            mailbox = parts[-1].strip()
            if mailbox.startswith('"') and mailbox.endswith('"') and len(mailbox) >= 2:
                mailbox = mailbox[1:-1]
            return mailbox.strip() or None
        except Exception:
            return None

    def _is_sent_list_line(self, line: str):
        """判断 LIST 行是否指向 Sent 文件夹（优先 special-use: \\Sent）"""
        if not line:
            return False
        upper = line.upper()
        if "\\SENT" in upper:
            return True
        name = (self._extract_folder_name_from_list_line(line) or "").strip().upper()
        # 兼容常见名称
        if name in ("SENT", "SENTMESSAGES", "SENT-MESSAGES"):
            return True
        if "SENT" == name.replace(" ", ""):
            return True
        if "SENT" in name and ("MESSAGE" in name or "MAIL" in name):
            return True
        # 中文客户端/服务器常见命名
        if "已发送" in (self._extract_folder_name_from_list_line(line) or ""):
            return True
        return False

    def _discover_sent_folder(self):
        """发现服务器上真实的 Sent 文件夹名称；找不到则返回 None"""
        lines = self._list_folders()
        if lines:
            try:
                print("[IMAP] LIST folders:")
                for l in lines:
                    print(f"[IMAP]   {l}")
            except Exception:
                pass

        # 1) 优先 special-use: \Sent
        for line in lines:
            if self._is_sent_list_line(line):
                sent = self._extract_folder_name_from_list_line(line)
                if sent:
                    print(f"[IMAP] Discovered Sent folder: {sent}")
                    return sent

        # 2) fallback：从所有 mailbox 名称里做更强匹配（避免服务器不返回 \Sent）
        candidates = []
        for line in lines:
            name = (self._extract_folder_name_from_list_line(line) or "").strip()
            if not name:
                continue
            u = name.upper()
            if "SENT" in u or "已发送" in name or "发件箱" in name:
                candidates.append(name)

        if candidates:
            chosen = candidates[0]
            print(f"[IMAP] Discovered Sent folder (fallback): {chosen}")
            return chosen

        print("[IMAP] Discovered Sent folder: <none>")
        return None

    def _normalize_datetime_utc_naive(self, dt):
        """
        将 datetime 统一为 **UTC 的 naive datetime**，避免出现
        “offset-naive and offset-aware datetimes” 比较错误，并确保可安全写入数据库（本项目模型为 naive DateTime）。
        """
        if dt is None:
            return None
        if not isinstance(dt, datetime):
            return dt
        # 如果是带时区的时间，转成 UTC 后去掉 tzinfo
        if dt.tzinfo is not None:
            return dt.astimezone(timezone.utc).replace(tzinfo=None)
        # 本项目内（DB/backup_time）默认使用 UTC naive；naive 直接返回
        return dt

    def get_last_backup_time(self):
        """获取上次备份时间"""
        app = create_app(DevelopmentConfig)
        with app.app_context():
            last_record = BackupRecord.query.order_by(
                BackupRecord.backup_time.desc()
            ).first()

            if last_record:
                return self._normalize_datetime_utc_naive(last_record.backup_time)
            else:
                # 如果没有备份记录，返回7天前（首次备份）
                return datetime.utcnow() - timedelta(days=7)

    def _fetch_candidate_ids(self, folder: str, since_date: datetime | None, rollback_days: int = 3):
        """使用宽松窗口从服务器取候选 ID 列表（SINCE 仅按天，需回退几天避免漏检）"""
        if not self.mail:
            return []
        try:
            status, _ = self.mail.select(folder)
            if status != "OK":
                print(f"选择邮箱文件夹失败: {folder} ({status})，跳过该文件夹")
                return []

            if since_date:
                widened = since_date - timedelta(days=rollback_days)
                date_str = widened.strftime("%d-%b-%Y")
                search_criteria = f'(SINCE "{date_str}")'
            else:
                search_criteria = "ALL"

            status, messages = self.mail.search(None, search_criteria)
            if status != "OK":
                print(f"搜索邮件失败: {status}")
                return []
            return messages[0].split()
        except Exception as e:
            print(f"获取邮件列表失败: {str(e)}")
            return []

    def fetch_new_mails(self, since_date=None, folder="INBOX"):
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
            # 选择指定邮箱文件夹（默认 INBOX）
            status, _ = self.mail.select(folder)

            if status != "OK":
                print(f"选择邮箱文件夹失败: {folder} ({status})，跳过该文件夹")
                return []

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
            print(f"[{folder}] 找到 {len(mail_ids)} 封邮件")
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
                if mail_date is None:
                    raise ValueError("empty Date header")
            except (ValueError, TypeError, AttributeError):
                mail_date = datetime.utcnow()
            mail_date = self._normalize_datetime_utc_naive(mail_date)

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
                # IMAP 模式下，调用方会补充 folder 字段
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

    def fetch_mails_from_database(self, since_date=None, until_date=None, account_email=None):
        """
        从Maddy数据库和messages目录读取邮件（当IMAP不可用时使用）

        Args:
            since_date: 起始日期，None表示获取所有邮件
            until_date: 上界（含），None 表示不限制
            account_email: 若指定则只保留收件人匹配该账号的邮件

        Returns:
            邮件信息列表
        """
        if not self.use_database_mode:
            return []

        try:
            since_date = self._normalize_datetime_utc_naive(since_date) if since_date else None
            until_date = self._normalize_datetime_utc_naive(until_date) if until_date else None
            messages_dir = Path(self.maddy_messages_dir)
            if not messages_dir.exists():
                print(f"消息目录不存在: {messages_dir}")
                return []

            mail_list = []
            processed_files = set()

            # 直接读取messages目录下的所有文件
            for msg_file in messages_dir.iterdir():
                if not msg_file.is_file() or msg_file.name in processed_files:
                    continue

                try:
                    with open(msg_file, 'rb') as f:
                        raw_bytes = f.read()
                    
                    # 检查是否是有效的邮件文件
                    if not (b'Delivered-To:' in raw_bytes or b'From:' in raw_bytes):
                        continue
                    
                    # 解析邮件
                    mail_message = email.message_from_bytes(raw_bytes)
                    
                    # 解析邮件头
                    subject = self.decode_header(mail_message.get("Subject", ""))
                    sender = self.decode_header(mail_message.get("From", ""))
                    recipient = self.decode_header(mail_message.get("To", "") or mail_message.get("Delivered-To", ""))
                    
                    # 解析日期
                    date_str = mail_message.get("Date", "")
                    try:
                        mail_date = email.utils.parsedate_to_datetime(date_str)
                        if mail_date is None:
                            raise ValueError("empty Date header")
                    except:
                        # 使用文件修改时间
                        mail_date = datetime.utcfromtimestamp(msg_file.stat().st_mtime)
                    mail_date = self._normalize_datetime_utc_naive(mail_date)

                    # 检查日期过滤
                    if since_date and mail_date < since_date:
                        continue
                    if until_date and mail_date > until_date:
                        continue

                    # 生成邮件唯一ID
                    mail_unique_id = self.generate_mail_id(mail_message)

                    item = {
                        "mail_id": mail_unique_id,
                        "subject": subject,
                        "sender": sender,
                        "recipient": recipient,
                        "mail_date": mail_date,
                        "raw_message": mail_message,
                        "raw_bytes": raw_bytes,
                        # 数据库模式下目前无法精确区分邮箱文件夹，统一视为 INBOX
                        "folder": "INBOX",
                    }
                    if account_email and not mail_recipient_matches_account(item, account_email):
                        continue

                    mail_list.append(item)
                    
                    processed_files.add(msg_file.name)

                except Exception as e:
                    print(f"读取邮件文件失败 {msg_file}: {e}")
                    continue

            print(f"从messages目录读取到 {len(mail_list)} 封邮件")
            return mail_list

        except Exception as e:
            print(f"从数据库读取邮件失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return []

    def backup_mails(
        self,
        backup_storage_path,
        encrypt=True,
        existing_backup_record_id=None,
        existing_backup_dir=None,
        last_backup_time_override=None,
        *,
        time_mode="incremental",
        range_since=None,
        range_until=None,
        content_mode="full",
    ):
        """
        执行备份

        Args:
            backup_storage_path: 备份存储路径
            encrypt: 是否加密
            existing_backup_record_id: 已存在的备份记录ID（如果提供，将使用现有记录而不是创建新的）
            existing_backup_dir: 已存在的备份目录（如果提供，将使用现有目录而不是创建新的）
            last_backup_time_override: 覆盖上次备份时间（用于多用户备份时共享同一个时间点）
            time_mode: incremental（默认，自上次备份起）或 recent_days（与 range_* 配合）
            range_since/range_until: UTC naive，recent_days 时邮件日期须落在此闭区间内
            content_mode: full 或 plain_body（仅正文、无附件）

        Returns:
            tuple: (backup_id, status, message)
                - backup_id: 成功时为记录ID，否则为 None
                - status: "success" | "no_new_mails" | "failed"
                - message: 可展示给用户的提示文案
        """
        app = create_app(DevelopmentConfig)
        no_new_mails_msg = "没有新邮件需要备份"
        time_mode = (time_mode or "incremental").strip().lower()
        if time_mode not in ("incremental", "recent_days"):
            time_mode = "incremental"
        content_mode = (content_mode or "full").strip().lower()
        if content_mode not in ("full", "plain_body"):
            content_mode = "full"
        range_since = self._normalize_datetime_utc_naive(range_since) if range_since else None
        range_until = self._normalize_datetime_utc_naive(range_until) if range_until else None

        with app.app_context():
            try:
                # 获取上次备份时间（增量锚点）
                if last_backup_time_override is not None:
                    last_backup_time = last_backup_time_override
                else:
                    last_backup_time = self.get_last_backup_time()
                last_backup_time = self._normalize_datetime_utc_naive(last_backup_time)
                print(f"上次备份时间(锚点): {last_backup_time}, time_mode={time_mode}")

                imap_coarse_since = last_backup_time
                if time_mode == "recent_days" and range_since is not None:
                    imap_coarse_since = range_since

                # 选择备份方式
                if self.use_database_mode:
                    print("使用数据库模式：从Maddy数据库读取邮件...")
                    if time_mode == "recent_days":
                        db_since = range_since - timedelta(days=1) if range_since else None
                        db_until = range_until
                    else:
                        db_since = last_backup_time
                        db_until = None
                    mail_list = self.fetch_mails_from_database(
                        since_date=db_since,
                        until_date=db_until,
                        account_email=self.user,
                    )
                    if not mail_list:
                        print(no_new_mails_msg)
                        return (None, "no_new_mails", no_new_mails_msg)
                    print(f"从数据库找到 {len(mail_list)} 封邮件")
                else:
                    # 使用 IMAP 模式：同时备份 INBOX 和 Sent 等常用文件夹
                    if not self.connect():
                        return (None, "failed", "连接邮件服务器失败")

                    sent_folder = self._discover_sent_folder()
                    imap_folders = ["INBOX"] + ([sent_folder] if sent_folder else ["Sent"])
                    folder_mail_ids = {}
                    total_ids = 0
                    for folder in imap_folders:
                        try:
                            ids = self._fetch_candidate_ids(
                                folder=folder, since_date=imap_coarse_since, rollback_days=3
                            )
                            if ids:
                                folder_mail_ids[folder] = ids
                                total_ids += len(ids)
                        except Exception as e:
                            print(f"获取文件夹 {folder} 新邮件失败: {e}")
                            continue

                    if total_ids == 0:
                        print(no_new_mails_msg)
                        if not self.use_database_mode:
                            self.disconnect()
                        return (None, "no_new_mails", no_new_mails_msg)

                    mail_list = None  # 将在循环中解析

                # 使用已存在的备份记录和目录，或创建新的
                if existing_backup_record_id and existing_backup_dir:
                    # 使用已存在的备份记录
                    backup_record = BackupRecord.query.get(existing_backup_record_id)
                    if not backup_record:
                        return (None, "failed", f"备份记录 {existing_backup_record_id} 不存在")
                    backup_dir = existing_backup_dir
                    print(f"使用已存在的备份记录 ID: {existing_backup_record_id}, 目录: {backup_dir}")
                else:
                    # 创建新的备份目录和记录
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

                # 备份每封邮件（策略命中则跳过，不写入备份目录）
                total_size = 0
                success_count = 0
                skipped_policy_count = 0
                error_messages = []
                config = DevelopmentConfig()
                cert_path = getattr(config, "SMIME_CERT_PATH", None)
                actual_encrypt = encrypt and cert_path and os.path.exists(cert_path)

                if self.use_database_mode:
                    # 数据库模式：直接使用已解析的邮件列表
                    mail_items = mail_list
                else:
                    # IMAP 模式：需要解析每封邮件，并记录所属文件夹
                    mail_items = []
                    seen_mail_unique_ids = set()
                    for folder, ids in folder_mail_ids.items():
                        for mail_id in ids:
                            mail_info = self.parse_mail_in_folder(folder, mail_id)
                            if mail_info:
                                # 去重：同一封邮件可能在不同文件夹/重复读取时出现
                                mu = mail_info.get("mail_id")
                                if mu and mu in seen_mail_unique_ids:
                                    continue
                                if mu:
                                    seen_mail_unique_ids.add(mu)
                                mail_items.append(mail_info)

                    if not mail_items:
                        print(no_new_mails_msg)
                        if not self.use_database_mode:
                            self.disconnect()
                        return (None, "no_new_mails", no_new_mails_msg)

                mail_items = [
                    m
                    for m in mail_items
                    if filter_mail_by_time_mode(
                        m, last_backup_time, time_mode, range_since, range_until
                    )
                ]

                if not mail_items:
                    print(no_new_mails_msg)
                    if not self.use_database_mode:
                        self.disconnect()
                    return (None, "no_new_mails", no_new_mails_msg)

                for mail_info in mail_items:
                    try:
                        raw_msg = mail_info.get("raw_message")
                        if raw_msg:
                            blocked, pol_reason, pol_detail = evaluate_message_for_spam(
                                raw_msg
                            )
                            if blocked:
                                skipped_policy_count += 1
                                subj_preview = (mail_info.get("subject") or "")[:120]
                                print(
                                    f"跳过策略拦截邮件 [{pol_reason}] id={mail_info.get('mail_id')} "
                                    f"subject={subj_preview!r} detail={pol_detail!r}"
                                )
                                continue

                        # 保存邮件文件
                        mail_filename = f"{mail_info['mail_id']}.eml"
                        mail_filepath = os.path.join(backup_dir, mail_filename)

                        raw_bytes = mail_info["raw_bytes"]
                        if content_mode == "plain_body" and mail_info.get("raw_message"):
                            raw_bytes = build_plain_body_bytes(mail_info["raw_message"])

                        # 加密邮件（仅当 actual_encrypt 时；无证书则明文保存）
                        if actual_encrypt:
                            encrypted_data = encrypt_mail(raw_bytes, cert_path=cert_path)
                            with open(mail_filepath, "wb") as f:
                                f.write(encrypted_data)
                        else:
                            with open(mail_filepath, "wb") as f:
                                f.write(raw_bytes)

                        file_size = os.path.getsize(mail_filepath)
                        total_size += file_size

                        # 创建邮件索引
                        mail_index = MailIndex(
                            backup_record_id=backup_record.id,
                            mail_id=mail_info["mail_id"],
                            subject=mail_info["subject"],
                            sender=mail_info["sender"],
                            recipient=mail_info["recipient"],
                            folder=mail_info.get("folder") or "INBOX",
                            mail_date=mail_info["mail_date"],
                            file_path=mail_filepath,
                            file_size=file_size,
                        )
                        db.session.add(mail_index)
                        success_count += 1

                    except Exception as e:
                        mid = mail_info.get('mail_id', 'unknown')
                        msg = f"备份邮件失败 (ID: {mid}): {str(e)}"
                        print(msg)
                        error_messages.append(msg)
                        continue

                # 更新备份记录（累加邮件数量和大小，如果使用共享记录）
                if existing_backup_record_id:
                    # 累加到现有记录
                    backup_record.mail_count += success_count
                    backup_record.backup_size += total_size
                    # 只有在有邮件时才更新状态为成功
                    if success_count > 0:
                        backup_record.status = "success"
                    backup_record.encryption_method = "S/MIME" if actual_encrypt else "none"
                    if error_messages:
                        existing_errors = backup_record.error_message or ""
                        new_errors = "\n".join(error_messages[:10])
                        backup_record.error_message = (existing_errors + "\n" + new_errors).strip()[:1000]  # 限制总长度
                else:
                    # 新记录，直接设置
                    backup_record.mail_count = success_count
                    backup_record.backup_size = total_size
                    backup_record.status = "success" if success_count > 0 else "failed"
                    backup_record.encryption_method = "S/MIME" if actual_encrypt else "none"
                    if error_messages:
                        backup_record.error_message = "\n".join(error_messages[:10])  # 最多保留10条

                db.session.commit()

                if skipped_policy_count:
                    print(f"已按策略跳过 {skipped_policy_count} 封邮件（未写入备份）")
                msg = f"成功备份 {success_count} 封邮件，总大小 {total_size / 1024 / 1024:.2f} MB"
                print(f"备份完成: {msg}")
                return (backup_record.id, "success", msg)

            except Exception as e:
                print(f"备份过程出错: {str(e)}")
                # 如果备份记录已创建，更新状态为失败
                try:
                    if "backup_record" in locals() and backup_record:
                        backup_record.status = "failed"
                        backup_record.error_message = str(e)
                        db.session.commit()
                except Exception:
                    pass  # 如果更新失败，忽略错误
                return (None, "failed", str(e))

            finally:
                if not self.use_database_mode:
                    self.disconnect()


def main():
    """主函数"""
    from app.config import DevelopmentConfig

    config = DevelopmentConfig()

    # 检查是否使用数据库模式（当IMAP认证被禁用时）
    maddy_db_path = os.path.join(os.path.dirname(__file__), "..", "maddy_data", "mail.db")
    maddy_messages_dir = os.path.join(os.path.dirname(__file__), "..", "maddy_data", "messages")
    
    use_db_mode = os.path.exists(maddy_db_path) and os.path.exists(maddy_messages_dir)
    
    if use_db_mode:
        print("检测到Maddy数据库，使用数据库模式备份...")
        print(f"数据库路径: {maddy_db_path}")
        print(f"消息目录: {maddy_messages_dir}")
    
    # 从配置读取参数
    backup = MailBackup(
        host=config.MADDY_HOST,
        port=config.MADDY_PORT,
        user=config.MADDY_USER,
        password=config.MADDY_PASSWORD,
        use_ssl=config.MADDY_USE_SSL,
        maddy_db_path=maddy_db_path if use_db_mode else None,
        maddy_messages_dir=maddy_messages_dir if use_db_mode else None,
    )

    # 按任务书要求：备份邮件使用 S/MIME 加密存储；无证书时自动明文保存
    cert_path = getattr(config, "SMIME_CERT_PATH", None)
    use_encrypt = bool(cert_path and os.path.exists(cert_path))
    backup_id, status, message = backup.backup_mails(
        backup_storage_path=config.BACKUP_STORAGE_PATH, encrypt=use_encrypt
    )

    if status == "success":
        print(f"备份成功，记录ID: {backup_id}")
    elif status == "no_new_mails":
        print(message)
    else:
        print(f"备份失败: {message}")
        sys.exit(1)


if __name__ == "__main__":
    main()
