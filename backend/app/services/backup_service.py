"""
备份服务层
"""
import os
import sys
from pathlib import Path
from flask import current_app

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backup_script.backup import MailBackup


class BackupService:
    """备份服务"""

    @staticmethod
    def trigger_backup():
        """
        触发备份任务（同步执行，便于将结果返回前端展示）

        Returns:
            dict: {
                "ok": bool,           # 请求是否正常完成（含「没有新邮件」也算 ok）
                "status": str,        # "success" | "no_new_mails" | "failed"
                "message": str,       # 可展示给用户的提示
                "backup_id": int|None # 成功时有记录 ID
            }
        """
        try:
            cfg = current_app.config
            maddy_db_path = project_root / "maddy_data" / "mail.db"
            maddy_messages_dir = project_root / "maddy_data" / "messages"
            force_imap = bool(cfg.get("FORCE_IMAP_BACKUP", False))
            use_db_mode = (not force_imap) and maddy_db_path.exists() and maddy_messages_dir.exists()

            try:
                current_app.logger.info(
                    f"[BackupService] force_imap={force_imap}, use_db_mode={use_db_mode}, maddy_db_exists={maddy_db_path.exists()}, messages_dir_exists={maddy_messages_dir.exists()}"
                )
            except Exception:
                pass

            backup_users = cfg.get("BACKUP_IMAP_USERS") or [cfg.get("MADDY_USER")]
            # 兼容：如果被错误配置为字符串，尝试解析为逗号分隔列表
            if isinstance(backup_users, str):
                backup_users = [u.strip() for u in backup_users.split(",") if u.strip()]
            backup_users = [u for u in (backup_users or []) if u]
            if not backup_users:
                backup_users = [cfg.get("MADDY_USER")]

            try:
                current_app.logger.info(f"[BackupService] BACKUP_IMAP_USERS={backup_users}")
            except Exception:
                pass

            cert_path = cfg.get("SMIME_CERT_PATH")
            use_encrypt = bool(cert_path and os.path.exists(cert_path or ""))

            backup_ids = []
            any_success = False
            any_failed = False
            any_new_mails = False
            messages = []

            for username in backup_users:
                backup = MailBackup(
                    host=cfg.get("MADDY_HOST"),
                    port=cfg.get("MADDY_PORT"),
                    user=username,
                    password=cfg.get("MADDY_PASSWORD"),
                    use_ssl=cfg.get("MADDY_USE_SSL", True),
                    maddy_db_path=str(maddy_db_path) if use_db_mode else None,
                    maddy_messages_dir=str(maddy_messages_dir) if use_db_mode else None,
                )
                backup_id, status, message = backup.backup_mails(
                    backup_storage_path=cfg.get("BACKUP_STORAGE_PATH"),
                    encrypt=use_encrypt,
                )
                if backup_id is not None:
                    backup_ids.append(backup_id)
                if status == "success":
                    any_success = True
                    any_new_mails = True
                elif status == "no_new_mails":
                    pass
                else:
                    any_failed = True
                messages.append(f"{username}: {message}")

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

            return {
                "ok": ok,
                "status": overall_status,
                "message": "\n".join(messages),
                "backup_id": backup_ids[-1] if backup_ids else None,
            }
        except Exception as e:
            return {
                "ok": False,
                "status": "failed",
                "message": str(e),
                "backup_id": None,
            }

