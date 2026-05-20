"""
Flask应用启动文件
"""

from pathlib import Path

from dotenv import load_dotenv

from app import create_app
from app.config import config
import os

# 加载项目根目录 .env（若存在）
_root = Path(__file__).resolve().parent.parent
load_dotenv(_root / ".env")

# 获取环境变量，默认为development
env = os.environ.get("FLASK_ENV", "development")
app = create_app(config[env])

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
