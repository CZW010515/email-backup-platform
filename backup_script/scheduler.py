"""
定时任务调度
支持两种模式：
1. schedule库（跨平台，适用于开发环境）
2. pywin32 Windows任务计划（Windows生产环境推荐）
"""

import os
import sys
import schedule
import time
import threading
from backup_script.backup import MailBackup
from app import create_app
from app.config import DevelopmentConfig
import logging

# 尝试导入pywin32
try:
    from backup_script.windows_scheduler import WindowsTaskScheduler, PYWIN32_AVAILABLE
except ImportError:
    PYWIN32_AVAILABLE = False

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class BackupScheduler:
    """备份任务调度器"""

    def __init__(self, use_windows_task=False):
        """
        初始化备份任务调度器

        Args:
            use_windows_task: 是否使用Windows任务计划（仅Windows系统有效）
        """
        self.running = False
        self.thread = None
        self.use_windows_task = use_windows_task and PYWIN32_AVAILABLE
        self.windows_scheduler = None

        if self.use_windows_task:
            try:
                self.windows_scheduler = WindowsTaskScheduler(task_name="MailBackupTask")
                logger.info("已启用Windows任务计划模式")
            except Exception as e:
                logger.warning(f"无法启用Windows任务计划，将使用schedule库: {str(e)}")
                self.use_windows_task = False

    def run_backup(self):
        """执行备份任务"""
        logger.info("开始执行定时备份任务...")

        try:
            app = create_app(DevelopmentConfig)
            config = DevelopmentConfig()

            # 创建备份实例
            backup = MailBackup(
                host=config.MADDY_HOST,
                port=config.MADDY_PORT,
                user=config.MADDY_USER,
                password=config.MADDY_PASSWORD,
                use_ssl=config.MADDY_USE_SSL,
            )

            # 执行备份
            backup_id = backup.backup_mails(
                backup_storage_path=config.BACKUP_STORAGE_PATH, encrypt=True
            )

            if backup_id:
                logger.info(f"备份任务完成，记录ID: {backup_id}")
            else:
                logger.error("备份任务失败")

        except Exception as e:
            logger.error(f"备份任务执行出错: {str(e)}")

    def start(self, schedule_time=None, create_windows_task=False):
        """
        启动定时任务

        Args:
            schedule_time: 定时规则，例如 "02:00" 表示每天凌晨2点
                           如果为None，使用配置文件中的设置
            create_windows_task: 是否创建Windows任务计划（仅Windows系统有效）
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

        # 如果使用Windows任务计划
        if self.use_windows_task and create_windows_task:
            # 获取当前脚本路径
            current_dir = os.path.dirname(os.path.abspath(__file__))
            script_path = os.path.join(current_dir, "scheduler.py")
            
            if self.windows_scheduler.create_task(script_path, time_str):
                logger.info(f"Windows任务计划已创建: 每天 {time_str} 执行备份")
                logger.info("任务将在Windows任务计划程序中自动运行，无需保持程序运行")
                return
            else:
                logger.warning("创建Windows任务计划失败，将使用schedule库模式")

        # 使用schedule库（跨平台模式）
        schedule.every().day.at(time_str).do(self.run_backup)
        logger.info(f"定时任务已设置: 每天 {time_str} 执行备份")

        self.running = True

        # 在后台线程中运行
        def run_scheduler():
            while self.running:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次

        self.thread = threading.Thread(target=run_scheduler, daemon=True)
        self.thread.start()
        logger.info("定时任务调度器已启动（schedule库模式）")

    def stop(self):
        """停止定时任务"""
        self.running = False
        logger.info("定时任务调度器已停止")

    def trigger_now(self):
        """立即触发一次备份"""
        logger.info("手动触发备份任务...")
        self.run_backup()


def main():
    """主函数 - 启动定时任务"""
    scheduler = BackupScheduler()

    try:
        # 启动定时任务
        scheduler.start()

        # 保持运行
        logger.info("定时任务服务运行中，按 Ctrl+C 停止...")
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("收到停止信号...")
        scheduler.stop()
        logger.info("定时任务服务已停止")


if __name__ == "__main__":
    main()

