"""
API模块初始化 - 注册所有蓝图
"""

from app.api.auth import auth_bp
from app.api.backup import backup_bp
from app.api.restore import restore_bp

# 导出所有蓝图
__all__ = ['auth_bp', 'backup_bp', 'restore_bp']