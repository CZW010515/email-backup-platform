# 邮件自动备份及Web管理系统

基于Python + Vue.js + Flask的企业级邮件安全备份与管理系统

## 项目简介

本系统通过自动化技术解决企业Maddy邮件服务中的备份管理问题，实现邮件加密传输、定时增量备份与Web可视化管理。

## 技术栈

### 后端
- Python 3.8+
- Flask 3.0
- Flask-RESTful (RESTful API)
- SQLAlchemy (ORM)
- MySQL
- pywin32 (Windows定时任务)

### 前端
- Vue.js 3
- Vue Router
- Element Plus (UI组件库)
- Axios (HTTP请求)
- Vite (构建工具)

## 项目结构

```
项目根目录/
├── backend/              # Flask后端
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── models.py
│   │   ├── api/         # API路由
│   │   └── services/    # 业务逻辑
│   ├── requirements.txt
│   └── run.py
│
├── frontend/            # Vue.js前端
│   ├── src/
│   │   ├── main.js
│   │   ├── App.vue
│   │   ├── router/
│   │   ├── views/
│   │   ├── components/
│   │   └── api/
│   ├── package.json
│   └── vite.config.js
│
└── backup_script/       # Python备份脚本
```

## 快速开始

### 1. 环境准备（重要：在项目根目录创建虚拟环境）

```bash
# 在项目根目录（不是backend目录）创建虚拟环境
# 这样backend和backup_script都能使用

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖（使用根目录的requirements.txt）
pip install -r requirements.txt
```

### 2. 后端启动

```bash
# 确保虚拟环境已激活
# 进入后端目录
cd backend

# 配置数据库
# 修改 app/config.py 中的数据库连接信息

# 启动服务
python run.py
```

后端服务运行在: http://localhost:5000

### 3. 前端启动

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端服务运行在: http://localhost:5173

### 4. 访问系统

打开浏览器访问: http://localhost:5173

## 功能特性

- ✅ 备份记录查询（列表、详情、筛选）
- ✅ 邮件列表查看
- ✅ 邮件恢复功能
- ✅ 手动触发备份
- ✅ 恢复记录查询
- ✅ RESTful API设计
- ✅ 前后端分离架构

## 开发说明

### API接口

所有API接口前缀为 `/api`

- `GET /api/backup-records` - 获取备份记录列表
- `GET /api/backup-records/:id` - 获取备份记录详情
- `GET /api/backup-records/:id/mails` - 获取备份中的邮件列表
- `POST /api/backup/trigger` - 手动触发备份
- `POST /api/restore` - 恢复邮件
- `GET /api/restore-records` - 获取恢复记录

### 数据库配置

修改 `backend/app/config.py` 中的数据库连接：

```python
SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://用户名:密码@主机:端口/数据库名'
```

### 环境变量

可以创建 `.env` 文件配置环境变量：

```
FLASK_ENV=development
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/mail_backup
MADDY_HOST=localhost
MADDY_PORT=143
```

## 待实现功能

- [ ] 完整的备份脚本实现
- [ ] S/MIME加密/解密功能
- [ ] 用户认证和权限管理
- [ ] 定时任务调度
- [ ] 邮件恢复到Maddy服务器
- [ ] 系统配置管理

## 许可证

MIT License

