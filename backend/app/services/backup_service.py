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
            use_db_mode = maddy_db_path.exists() and maddy_messages_dir.exists()

            backup = MailBackup(
                host=cfg.get("MADDY_HOST"),
                port=cfg.get("MADDY_PORT"),
                user=cfg.get("MADDY_USER"),
                password=cfg.get("MADDY_PASSWORD"),
                use_ssl=cfg.get("MADDY_USE_SSL", True),
                maddy_db_path=str(maddy_db_path) if use_db_mode else None,
                maddy_messages_dir=str(maddy_messages_dir) if use_db_mode else None,
            )
            cert_path = cfg.get("SMIME_CERT_PATH")
            use_encrypt = bool(cert_path and os.path.exists(cert_path or ""))
            backup_id, status, message = backup.backup_mails(
                backup_storage_path=cfg.get("BACKUP_STORAGE_PATH"),
                encrypt=use_encrypt,
            )
            # 成功或「没有新邮件」都视为正常完成，便于前端统一展示提示
            ok = status in ("success", "no_new_mails")
            return {
                "ok": ok,
                "status": status,
                "message": message,
                "backup_id": backup_id,
            }
        except Exception as e:
            return {
                "ok": False,
                "status": "failed",
                "message": str(e),
                "backup_id": None,
            }

