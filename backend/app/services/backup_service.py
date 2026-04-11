"""
备份服务层
"""
import glob
import os
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from flask import current_app

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backup_script.backup import MailBackup


def _parse_until_iso(s):
    """解析 until 为 UTC naive datetime；失败返回 None。"""
    if not s or not isinstance(s, str):
        return None
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if t.tzinfo is not None:
            t = t.astimezone(timezone.utc).replace(tzinfo=None)
        return t
    except ValueError:
        return None


class BackupService:
    """备份服务"""

    @staticmethod
    def trigger_backup(options=None):
        """
        触发备份任务（同步执行，便于将结果返回前端展示）

        Args:
            options: 可选按需备份参数，例如 users、time_mode、days、until、content_mode、create_zip

        Returns:
            dict: {
                "ok": bool,           # 请求是否正常完成（含「没有新邮件」也算 ok）
                "status": str,        # "success" | "no_new_mails" | "failed"
                "message": str,       # 可展示给用户的提示
                "backup_id": int|None # 成功时有记录 ID
            }
        """
        options = options or {}
        try:
            cfg = current_app.config
            maddy_db_path = project_root / "maddy_data" / "mail.db"
            maddy_messages_dir = project_root / "maddy_data" / "messages"
            force_imap = bool(cfg.get("FORCE_IMAP_BACKUP", False))
            use_db_mode = (not force_imap) and maddy_db_path.exists() and maddy_messages_dir.exists()
            
            # 强制输出到控制台，确保能看到
            import sys
            print("=" * 60, file=sys.stderr)
            print("[BackupService] 开始执行备份任务", file=sys.stderr)
            print(f"[BackupService] project_root: {project_root}", file=sys.stderr)
            print(f"[BackupService] force_imap: {force_imap}, use_db_mode: {use_db_mode}", file=sys.stderr)

            try:
                current_app.logger.info(
                    f"[BackupService] force_imap={force_imap}, use_db_mode={use_db_mode}, maddy_db_exists={maddy_db_path.exists()}, messages_dir_exists={maddy_messages_dir.exists()}"
                )
            except Exception:
                pass

            # 获取备份用户列表（按需备份可覆盖）
            req_users = options.get("users")
            if isinstance(req_users, list) and len(req_users) > 0:
                backup_users = [u.strip() for u in req_users if isinstance(u, str) and u.strip()]
            else:
                backup_users = cfg.get("BACKUP_IMAP_USERS")

            # 兼容：如果被错误配置为字符串，尝试解析为逗号分隔列表
            if isinstance(backup_users, str):
                backup_users = [u.strip() for u in backup_users.split(",") if u.strip()]

            # 确保是列表且不为空
            if not backup_users or not isinstance(backup_users, list) or len(backup_users) == 0:
                # 如果配置中没有用户，回退到默认用户
                backup_users = [cfg.get("MADDY_USER") or "test@localhost"]
                try:
                    current_app.logger.warning(f"[BackupService] 未找到备份用户配置，使用默认用户: {backup_users}")
                except Exception:
                    pass
            else:
                # 过滤空字符串
                backup_users = [u for u in backup_users if u and isinstance(u, str) and u.strip()]

            time_mode = (options.get("time_mode") or "incremental").strip().lower()
            if time_mode not in ("incremental", "recent_days"):
                time_mode = "incremental"
            content_mode = (options.get("content_mode") or "full").strip().lower()
            if content_mode not in ("full", "plain_body"):
                content_mode = "full"
            create_zip = bool(options.get("create_zip", False))

            range_since = None
            range_until = None
            if time_mode == "recent_days":
                try:
                    days = int(options.get("days"))
                except (TypeError, ValueError):
                    days = 7
                if days < 1:
                    days = 1
                if days > 3650:
                    days = 3650
                range_until = _parse_until_iso(options.get("until")) or datetime.utcnow()
                range_since = range_until - timedelta(days=days)

            # 强制输出到控制台
            import sys
            print(f"[BackupService] 开始备份，用户列表: {backup_users} (共 {len(backup_users)} 个用户)", file=sys.stderr)
            print(f"[BackupService] 用户详情: {backup_users}", file=sys.stderr)
            try:
                current_app.logger.info(f"[BackupService] 开始备份，用户列表: {backup_users} (共 {len(backup_users)} 个用户)")
            except Exception:
                pass

            cert_path = cfg.get("SMIME_CERT_PATH")
            use_encrypt = bool(cert_path and os.path.exists(cert_path or ""))

            # 先获取一次"上次备份时间"，所有用户共享这个时间点
            from app import create_app
            from app.config import DevelopmentConfig
            from app.models import BackupRecord

            app = create_app(DevelopmentConfig)
            with app.app_context():
                last_record = BackupRecord.query.order_by(BackupRecord.backup_time.desc()).first()
                if last_record:
                    shared_last_backup_time = last_record.backup_time
                else:
                    shared_last_backup_time = datetime.utcnow() - timedelta(days=7)
            
            import sys
            print(f"[BackupService] 共享的上次备份时间: {shared_last_backup_time}", file=sys.stderr)

            # 先创建一个共享的备份记录，所有用户都使用这个记录
            backup_time = datetime.utcnow()
            backup_dir = os.path.join(
                cfg.get("BACKUP_STORAGE_PATH"), backup_time.strftime("%Y%m%d_%H%M%S")
            )
            os.makedirs(backup_dir, exist_ok=True)
            
            with app.app_context():
                shared_backup_record = BackupRecord(
                    backup_time=backup_time,
                    backup_path=backup_dir,
                    mail_count=0,
                    backup_size=0,
                    status="processing",
                    encryption_method="S/MIME" if use_encrypt else "none",
                )
                from app import db
                db.session.add(shared_backup_record)
                db.session.flush()
                shared_backup_record_id = shared_backup_record.id
                shared_backup_dir = backup_dir
                db.session.commit()
            
            print(f"[BackupService] 创建共享备份记录 ID: {shared_backup_record_id}, 目录: {shared_backup_dir}", file=sys.stderr)

            backup_ids = []
            any_success = False
            any_failed = False
            any_new_mails = False
            messages = []
            total_mail_count = 0
            total_backup_size = 0

            for idx, username in enumerate(backup_users, 1):
                # 强制输出到控制台
                import sys
                print(f"[BackupService] 正在备份用户 {idx}/{len(backup_users)}: {username}", file=sys.stderr)
                try:
                    current_app.logger.info(f"[BackupService] 正在备份用户 {idx}/{len(backup_users)}: {username}")
                except Exception:
                    pass
                
                backup = MailBackup(
                    host=cfg.get("MADDY_HOST"),
                    port=cfg.get("MADDY_PORT"),
                    user=username,
                    password=cfg.get("MADDY_PASSWORD"),
                    use_ssl=cfg.get("MADDY_USE_SSL", True),
                    maddy_db_path=str(maddy_db_path) if use_db_mode else None,
                    maddy_messages_dir=str(maddy_messages_dir) if use_db_mode else None,
                )
                
                # 如果已有共享的备份记录，使用它；否则创建新的
                backup_id, status, message = backup.backup_mails(
                    backup_storage_path=cfg.get("BACKUP_STORAGE_PATH"),
                    encrypt=use_encrypt,
                    existing_backup_record_id=shared_backup_record_id,
                    existing_backup_dir=shared_backup_dir,
                    last_backup_time_override=shared_last_backup_time,
                    time_mode=time_mode,
                    range_since=range_since,
                    range_until=range_until,
                    content_mode=content_mode,
                )
                
                # 所有用户都使用共享的备份记录
                if backup_id is not None:
                    backup_ids.append(backup_id)
                if status == "success":
                    any_success = True
                    any_new_mails = True
                    # 从消息中提取邮件数量（如果可能）
                    import re
                    match = re.search(r'成功备份 (\d+) 封邮件', message)
                    if match:
                        total_mail_count += int(match.group(1))
                elif status == "no_new_mails":
                    pass
                else:
                    any_failed = True
                messages.append(f"{username}: {message}")
            
            # 更新共享备份记录的最终状态
            with app.app_context():
                from app import db
                record = BackupRecord.query.get(shared_backup_record_id)
                if record:
                    if any_success:
                        record.status = "success"
                    elif any_failed:
                        record.status = "failed"
                    else:
                        record.status = "no_new_mails"
                    # 邮件数量和大小已经在各个用户的备份过程中累加更新了
                    db.session.commit()

            if any_failed and any_success:
                overall_status = "partial"
                ok = True
            elif any_success:
                overall_status = "success"
                ok = True
            elif any_new_mails is False and (not any_failed):
                overall_status = "no_new_mails"
                ok = True
            else:
                overall_status = "failed"
                ok = False

            if create_zip and shared_backup_dir and os.path.isdir(shared_backup_dir):
                try:
                    eml_paths = glob.glob(os.path.join(shared_backup_dir, "*.eml"))
                    if eml_paths:
                        zip_path = os.path.join(shared_backup_dir, "bundle.zip")
                        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                            for fp in eml_paths:
                                zf.write(fp, arcname=os.path.basename(fp))
                        try:
                            current_app.logger.info(
                                f"[BackupService] 已生成 bundle.zip，共 {len(eml_paths)} 个文件"
                            )
                        except Exception:
                            pass
                except Exception as zerr:
                    try:
                        current_app.logger.warning(f"[BackupService] 生成 bundle.zip 失败: {zerr}")
                    except Exception:
                        pass

            return {
                "ok": ok,
                "status": overall_status,
                "message": "\n".join(messages),
                "backup_id": shared_backup_record_id,  # 返回共享的备份记录ID
            }
        except Exception as e:
            return {
                "ok": False,
                "status": "failed",
                "message": str(e),
                "backup_id": None,
            }

