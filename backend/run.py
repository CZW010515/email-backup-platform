"""
Flask应用启动文件
"""

from app import create_app
from app.config import config
import os

# 获取环境变量，默认为development
env = os.environ.get("FLASK_ENV", "development")
app = create_app(config[env])

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

