"""
备份服务层
"""
import threading
from flask import current_app
from backup_script.backup import MailBackup


class BackupService:
    """备份服务"""
    
    @staticmethod
    def trigger_backup():
        """
        触发备份任务（异步执行）
        
        Returns:
            bool: 是否成功启动备份任务
        """
        try:
            cfg = current_app.config

            # 在后台线程中执行备份
            def run_backup():
                backup = MailBackup(
                    host=cfg.get("MADDY_HOST"),
                    port=cfg.get("MADDY_PORT"),
                    user=cfg.get("MADDY_USER"),
                    password=cfg.get("MADDY_PASSWORD"),
                    use_ssl=cfg.get("MADDY_USE_SSL", True)
                )
                backup.backup_mails(
                    backup_storage_path=cfg.get("BACKUP_STORAGE_PATH"),
                    encrypt=True
                )

            thread = threading.Thread(target=run_backup, daemon=True)
            thread.start()

            return True
        except Exception as e:
            print(f"启动备份任务失败: {str(e)}")
            return False

