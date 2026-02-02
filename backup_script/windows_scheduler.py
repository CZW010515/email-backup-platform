"""
Windows任务计划调度器（使用pywin32）
用于在Windows系统上创建和管理定时备份任务
"""

import os
import sys
import logging

logger = logging.getLogger(__name__)

try:
    import win32com.client
    import win32api
    import win32con
    PYWIN32_AVAILABLE = True
except ImportError:
    PYWIN32_AVAILABLE = False
    logger.warning("pywin32未安装，Windows任务计划功能不可用")


class WindowsTaskScheduler:
    """Windows任务计划调度器"""

    def __init__(self, task_name="MailBackupTask"):
        """
        初始化Windows任务计划调度器

        Args:
            task_name: 任务计划名称
        """
        if not PYWIN32_AVAILABLE:
            raise RuntimeError("pywin32未安装，无法使用Windows任务计划功能")

        self.task_name = task_name
        self.scheduler = None
        self.root_folder = None

    def connect(self):
        """连接到Windows任务计划服务"""
        try:
            self.scheduler = win32com.client.Dispatch('Schedule.Service')
            self.scheduler.Connect()
            self.root_folder = self.scheduler.GetFolder('\\')
            logger.info("已连接到Windows任务计划服务")
            return True
        except Exception as e:
            logger.error(f"连接Windows任务计划服务失败: {str(e)}")
            return False

    def create_task(self, script_path, schedule_time="02:00", description="邮件自动备份任务"):
        """
        创建Windows任务计划

        Args:
            script_path: 要执行的Python脚本路径（完整路径）
            schedule_time: 执行时间，格式 "HH:MM"，例如 "02:00"
            description: 任务描述

        Returns:
            bool: 是否创建成功
        """
        if not self.connect():
            return False

        try:
            # 检查任务是否已存在
            try:
                existing_task = self.root_folder.GetTask(self.task_name)
                logger.info(f"任务 '{self.task_name}' 已存在，将删除旧任务")
                self.root_folder.DeleteTask(self.task_name, 0)
            except Exception:
                pass  # 任务不存在，继续创建

            # 创建任务定义
            task_def = self.scheduler.NewTask(0)

            # 设置任务信息
            task_def.RegistrationInfo.Description = description
            task_def.RegistrationInfo.Author = "Mail Backup System"
            task_def.Settings.Enabled = True
            task_def.Settings.Hidden = False
            task_def.Settings.StartWhenAvailable = True
            task_def.Settings.RunOnlyIfNetworkAvailable = False
            task_def.Settings.ExecutionTimeLimit = "PT0S"  # 无时间限制
            task_def.Settings.DeleteExpiredTaskAfter = ""   # 空字符串表示不自动删除过期任务（不能填False）

            # 设置触发器（每天指定时间执行）
            trigger = task_def.Triggers.Create(2)  # TASK_TRIGGER_DAILY = 2
            trigger.StartBoundary = self._get_start_boundary(schedule_time)
            trigger.Enabled = True
            trigger.Repetition.Interval = "P1D"  # 每天重复

            # 设置操作（执行Python脚本）
            action = task_def.Actions.Create(0)  # TASK_ACTION_EXEC = 0
            
            # 优先使用虚拟环境中的Python解释器，否则使用当前Python解释器
            venv_python = os.path.join(os.path.dirname(os.path.dirname(__file__)), "venv", "Scripts", "python.exe")
            if os.path.exists(venv_python):
                python_exe = venv_python
                logger.info(f"使用虚拟环境Python: {python_exe}")
            else:
                python_exe = sys.executable
                logger.info(f"使用系统Python: {python_exe}")
            
            action.Path = python_exe
            action.Arguments = f'"{script_path}"'
            action.WorkingDirectory = os.path.dirname(script_path)

            # 设置运行账户（使用当前用户）
            task_def.Principal.LogonType = 3  # TASK_LOGON_INTERACTIVE_TOKEN = 3
            task_def.Principal.RunLevel = 0  # TASK_RUNLEVEL_LUA = 0

            # 注册任务
            self.root_folder.RegisterTaskDefinition(
                self.task_name,
                task_def,
                6,  # TASK_CREATE_OR_UPDATE = 6
                None,
                None,
                3  # TASK_LOGON_INTERACTIVE_TOKEN = 3
            )

            logger.info(f"Windows任务计划 '{self.task_name}' 创建成功")
            logger.info(f"执行时间: 每天 {schedule_time}")
            logger.info(f"执行脚本: {script_path}")
            return True

        except Exception as e:
            logger.error(f"创建Windows任务计划失败: {str(e)}")
            return False

    def delete_task(self):
        """删除Windows任务计划"""
        if not self.connect():
            return False

        try:
            self.root_folder.DeleteTask(self.task_name, 0)
            logger.info(f"Windows任务计划 '{self.task_name}' 已删除")
            return True
        except Exception as e:
            logger.error(f"删除Windows任务计划失败: {str(e)}")
            return False

    def task_exists(self):
        """检查任务是否存在"""
        if not self.connect():
            return False

        try:
            self.root_folder.GetTask(self.task_name)
            return True
        except Exception:
            return False

    def get_task_info(self):
        """获取任务信息"""
        if not self.connect():
            return None

        try:
            task = self.root_folder.GetTask(self.task_name)
            info = {
                'name': task.Name,
                'path': task.Path,
                'state': task.State,
                'enabled': task.Enabled,
                'last_run_time': task.LastRunTime,
                'next_run_time': task.NextRunTime,
                'last_task_result': task.LastTaskResult,
            }
            return info
        except Exception as e:
            logger.error(f"获取任务信息失败: {str(e)}")
            return None

    def enable_task(self, enabled=True):
        """启用或禁用任务"""
        if not self.connect():
            return False

        try:
            task = self.root_folder.GetTask(self.task_name)
            task.Enabled = enabled
            logger.info(f"任务 '{self.task_name}' 已{'启用' if enabled else '禁用'}")
            return True
        except Exception as e:
            logger.error(f"设置任务状态失败: {str(e)}")
            return False

    def run_task_now(self):
        """立即运行任务"""
        if not self.connect():
            return False

        try:
            task = self.root_folder.GetTask(self.task_name)
            task.Run(None)
            logger.info(f"任务 '{self.task_name}' 已触发执行")
            return True
        except Exception as e:
            logger.error(f"触发任务执行失败: {str(e)}")
            return False

    def _get_start_boundary(self, schedule_time):
        """
        获取任务开始时间边界（ISO 8601格式）

        Args:
            schedule_time: 时间字符串，格式 "HH:MM"

        Returns:
            str: ISO 8601格式的时间字符串
        """
        from datetime import datetime, timedelta
        import re

        # 解析时间
        if ":" in schedule_time:
            hour, minute = schedule_time.split(":")
            hour = int(hour)
            minute = int(minute)
        else:
            # 默认凌晨2点
            hour = 2
            minute = 0

        # 获取今天的日期
        today = datetime.now()
        start_time = today.replace(hour=hour, minute=minute, second=0, microsecond=0)

        # 如果时间已过，设置为明天
        if start_time < today:
            start_time += timedelta(days=1)

        # 转换为ISO 8601格式: YYYY-MM-DDTHH:MM:SS
        return start_time.strftime("%Y-%m-%dT%H:%M:%S")


def create_windows_task(script_path, schedule_time="02:00", task_name="MailBackupTask"):
    """
    便捷函数：创建Windows任务计划

    Args:
        script_path: 要执行的Python脚本路径
        schedule_time: 执行时间，格式 "HH:MM"
        task_name: 任务名称

    Returns:
        bool: 是否创建成功
    """
    if not PYWIN32_AVAILABLE:
        logger.error("pywin32未安装，无法创建Windows任务计划")
        return False

    scheduler = WindowsTaskScheduler(task_name=task_name)
    return scheduler.create_task(script_path, schedule_time)


def delete_windows_task(task_name="MailBackupTask"):
    """
    便捷函数：删除Windows任务计划

    Args:
        task_name: 任务名称

    Returns:
        bool: 是否删除成功
    """
    if not PYWIN32_AVAILABLE:
        logger.error("pywin32未安装，无法删除Windows任务计划")
        return False

    scheduler = WindowsTaskScheduler(task_name=task_name)
    return scheduler.delete_task()


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    if not PYWIN32_AVAILABLE:
        print("错误: pywin32未安装")
        print("请运行: pip install pywin32")
        sys.exit(1)

    # 获取当前脚本路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    scheduler_script = os.path.join(current_dir, "scheduler.py")

    print(f"脚本路径: {scheduler_script}")
    print(f"任务名称: MailBackupTask")
    print(f"执行时间: 每天 02:00")

    scheduler = WindowsTaskScheduler()
    if scheduler.create_task(scheduler_script, schedule_time="02:00"):
        print("\n✅ Windows任务计划创建成功！")
        print("\n任务信息:")
        info = scheduler.get_task_info()
        if info:
            for key, value in info.items():
                print(f"  {key}: {value}")
    else:
        print("\n❌ Windows任务计划创建失败")
