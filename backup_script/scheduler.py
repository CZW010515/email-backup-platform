"""
定时任务调度
"""

import schedule
import time
import threading
from backup_script.backup import MailBackup
from app import create_app
from app.config import DevelopmentConfig
import logging

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class BackupScheduler:
    """备份任务调度器"""

    def __init__(self):
        self.running = False
        self.thread = None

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

    def start(self, schedule_time=None):
        """
        启动定时任务

        Args:
            schedule_time: 定时规则，例如 "02:00" 表示每天凌晨2点
                           如果为None，使用配置文件中的设置
        """
        config = DevelopmentConfig()
        schedule_str = schedule_time or config.BACKUP_SCHEDULE

        # 解析定时规则
        if ":" in schedule_str:
            # 格式: "02:00" (每天指定时间)
            hour, minute = schedule_str.split(":")
            schedule.every().day.at(f"{hour}:{minute}").do(self.run_backup)
            logger.info(f"定时任务已设置: 每天 {hour}:{minute} 执行备份")
        elif schedule_str.startswith("0 "):
            # Cron格式: "0 2 * * *" (每天凌晨2点)
            parts = schedule_str.split()
            if len(parts) >= 2:
                hour = parts[1]
                schedule.every().day.at(f"{hour}:00").do(self.run_backup)
                logger.info(f"定时任务已设置: 每天 {hour}:00 执行备份")
        else:
            # 默认每天凌晨2点
            schedule.every().day.at("02:00").do(self.run_backup)
            logger.info("定时任务已设置: 每天 02:00 执行备份")

        self.running = True

        # 在后台线程中运行
        def run_scheduler():
            while self.running:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次

        self.thread = threading.Thread(target=run_scheduler, daemon=True)
        self.thread.start()
        logger.info("定时任务调度器已启动")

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

