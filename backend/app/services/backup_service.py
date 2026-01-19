"""
备份服务层
"""
import subprocess
import threading
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from backup_script.backup import MailBackup
from app.config import DevelopmentConfig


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
            config = DevelopmentConfig()
            
            # 在后台线程中执行备份
            def run_backup():
                backup = MailBackup(
                    host=config.MADDY_HOST,
                    port=config.MADDY_PORT,
                    user=config.MADDY_USER,
                    password=config.MADDY_PASSWORD,
                    use_ssl=config.MADDY_USE_SSL
                )
                backup.backup_mails(
                    backup_storage_path=config.BACKUP_STORAGE_PATH,
                    encrypt=True
                )
            
            thread = threading.Thread(target=run_backup, daemon=True)
            thread.start()
            
            return True
        except Exception as e:
            print(f"启动备份任务失败: {str(e)}")
            return False

