"""
定时任务调度器（基于 pywin32 Windows 任务计划）
用于在Windows系统上创建和管理定时备份任务

根据项目要求：基于Python的邮件自动备份及Web管理系统
开发环境：Maddy、Python、Flask、MySQL、pywin32、OpenSSL
"""

import os
import sys

# 添加项目根目录到路径（确保可以导入app模块）
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, "backend"))

from backup_script.backup import MailBackup
from app import create_app
from app.config import DevelopmentConfig
import logging

# 导入pywin32 Windows任务计划模块（必需）
try:
    from backup_script.windows_scheduler import WindowsTaskScheduler, PYWIN32_AVAILABLE
except ImportError:
    PYWIN32_AVAILABLE = False

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class BackupScheduler:
    """备份任务调度器（基于 pywin32 Windows 任务计划）"""

    def __init__(self, task_name="MailBackupTask"):
        """
        初始化备份任务调度器

        Args:
            task_name: Windows任务计划名称，默认为 "MailBackupTask"
        
        Raises:
            RuntimeError: 如果 pywin32 未安装或不可用
        """
        if not PYWIN32_AVAILABLE:
            raise RuntimeError(
                "pywin32未安装，无法使用Windows任务计划功能。\n"
                "请安装pywin32: pip install pywin32==311"
            )

        self.task_name = task_name
        self.windows_scheduler = WindowsTaskScheduler(task_name=task_name)
        logger.info(f"备份任务调度器已初始化（任务名称: {task_name}）")

    def run_backup(self):
        """执行备份任务（由Windows任务计划调用）"""
        logger.info("开始执行定时备份任务...")

        try:
            app = create_app(DevelopmentConfig)
            config = DevelopmentConfig()

            # 检查是否使用数据库模式（与 backup_service 一致）
            maddy_db_path = project_root / "maddy_data" / "mail.db"
            maddy_messages_dir = project_root / "maddy_data" / "messages"
            use_db_mode = maddy_db_path.exists() and maddy_messages_dir.exists()

            backup = MailBackup(
                host=config.MADDY_HOST,
                port=config.MADDY_PORT,
                user=config.MADDY_USER,
                password=config.MADDY_PASSWORD,
                use_ssl=config.MADDY_USE_SSL,
                maddy_db_path=str(maddy_db_path) if use_db_mode else None,
                maddy_messages_dir=str(maddy_messages_dir) if use_db_mode else None,
            )

            # 仅当 S/MIME 证书已配置时启用加密，否则不加密
            use_encrypt = bool(
                getattr(config, "SMIME_CERT_PATH", None)
                and os.path.exists(getattr(config, "SMIME_CERT_PATH", "") or "")
            )
            backup_id, status, message = backup.backup_mails(
                backup_storage_path=config.BACKUP_STORAGE_PATH, encrypt=use_encrypt
            )

            if status == "success":
                logger.info(f"备份任务完成，记录ID: {backup_id}，{message}")
                return backup_id
            elif status == "no_new_mails":
                logger.info(message)
                return None
            else:
                logger.error(f"备份任务失败: {message}")
                return None

        except Exception as e:
            logger.error(f"备份任务执行出错: {str(e)}")
            raise

    def create_task(self, schedule_time=None):
        """
        创建Windows任务计划

        Args:
            schedule_time: 定时规则，例如 "02:00" 表示每天凌晨2点
                           如果为None，使用配置文件中的设置
        
        Returns:
            bool: 创建成功返回True，失败返回False
        """
        config = DevelopmentConfig()
        schedule_str = schedule_time or config.BACKUP_SCHEDULE

        # 解析时间格式
        if ":" in schedule_str:
            # 格式: "02:00" (每天指定时间)
            hour, minute = schedule_str.split(":")
            time_str = f"{hour}:{minute}"
        elif schedule_str.startswith("0 "):
            # Cron格式: "0 2 * * *" (每天凌晨2点)
            parts = schedule_str.split()
            if len(parts) >= 2:
                hour = parts[1]
                time_str = f"{hour}:00"
            else:
                time_str = "02:00"
        else:
            time_str = "02:00"

        # 获取备份脚本的完整绝对路径
        # 使用 backup.py 作为执行脚本（因为这是实际的备份逻辑）
        backup_script_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "backup.py")
        )

        # 创建Windows任务计划
        if self.windows_scheduler.create_task(backup_script_path, time_str):
            logger.info(f"Windows任务计划已创建: 每天 {time_str} 执行备份")
            logger.info(f"任务名称: {self.task_name}")
            logger.info("任务将在Windows任务计划程序中自动运行，无需保持程序运行")
            logger.info("可以在Windows任务计划程序中查看和管理该任务")
            return True
        else:
            logger.error("创建Windows任务计划失败")
            return False

    def delete_task(self):
        """
        删除Windows任务计划

        Returns:
            bool: 删除成功返回True，失败返回False
        """
        if self.windows_scheduler.delete_task():
            logger.info(f"Windows任务计划已删除: {self.task_name}")
            return True
        else:
            logger.error(f"删除Windows任务计划失败: {self.task_name}")
            return False

    def task_exists(self):
        """
        检查Windows任务计划是否存在

        Returns:
            bool: 存在返回True，不存在返回False
        """
        return self.windows_scheduler.task_exists()

    def get_task_info(self):
        """
        获取Windows任务计划信息

        Returns:
            dict: 任务信息字典，如果任务不存在则返回None
        """
        return self.windows_scheduler.get_task_info()

    def enable_task(self, enabled=True):
        """
        启用或禁用Windows任务计划

        Args:
            enabled: True表示启用，False表示禁用

        Returns:
            bool: 操作成功返回True，失败返回False
        """
        if self.windows_scheduler.enable_task(enabled):
            status = "启用" if enabled else "禁用"
            logger.info(f"Windows任务计划已{status}: {self.task_name}")
            return True
        else:
            logger.error(f"{'启用' if enabled else '禁用'}Windows任务计划失败: {self.task_name}")
            return False

    def trigger_now(self):
        """
        立即触发一次备份（不通过任务计划）

        注意：这个方法会立即执行备份，不会创建任务计划
        """
        logger.info("手动触发备份任务...")
        return self.run_backup()


def main():
    """主函数 - 创建Windows任务计划"""
    try:
        scheduler = BackupScheduler()

        # 检查任务是否已存在
        if scheduler.task_exists():
            logger.warning(f"任务计划已存在: {scheduler.task_name}")
            logger.info("如需重新创建，请先删除现有任务")
            return

        # 创建任务计划
        if scheduler.create_task():
            logger.info("任务计划创建成功！")
            logger.info("备份任务将在指定时间自动执行")
        else:
            logger.error("任务计划创建失败")
            sys.exit(1)

    except RuntimeError as e:
        logger.error(str(e))
        sys.exit(1)
    except Exception as e:
        logger.error(f"发生错误: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
