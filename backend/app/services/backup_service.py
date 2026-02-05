"""
备份服务层
"""
import threading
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
        触发备份任务（异步执行）
        
        Returns:
            bool: 是否成功启动备份任务
        """
        try:
            cfg = current_app.config

            # 在后台线程中执行备份
            def run_backup():
                # 检查是否使用数据库模式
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
                # 按任务书要求：备份邮件使用 S/MIME 加密存储；无证书时自动明文保存
                cert_path = cfg.get("SMIME_CERT_PATH")
                use_encrypt = bool(cert_path and os.path.exists(cert_path or ""))
                backup.backup_mails(
                    backup_storage_path=cfg.get("BACKUP_STORAGE_PATH"),
                    encrypt=use_encrypt
                )

            thread = threading.Thread(target=run_backup, daemon=True)
            thread.start()

            return True
        except Exception as e:
            print(f"启动备份任务失败: {str(e)}")
            return False

