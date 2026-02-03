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
│   └── run.py
│
├── requirements.txt      # Python依赖（统一在根目录）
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
MADDY_PORT=993
MADDY_USE_SSL=true
```

**传输加密说明**：Maddy 已配置 **IMAP 993（TLS）** 与 **SMTP 465（TLS）**，本系统默认连 993 做备份/恢复，实现传输加密。25/143 为明文端口（兼容用）；若仅用 SSL，可只用 993（IMAP）和 465（SMTP）。

**两套证书说明**（按任务书“传输加密 + 邮件加密”）：

| 用途 | 谁用 | 放在哪 | 怎么生成 | 怎么使用 |
|------|------|--------|----------|----------|
| **第一套：传输过程中加密** | **Maddy 服务器** | `maddy_data/tls/`（fullchain.pem + privkey.pem） | 运行 **启动Maddy.py** 时若不存在会自动用 OpenSSL 生成 | Maddy 读该目录，用于 IMAP 993、SMTP TLS 等；本系统不持有该私钥 |
| **第二套：邮件内容加密** | **备份脚本 / 恢复服务** | 项目根目录 **`certs/`**（cert.pem + key.pem） | 运行 **启动Maddy.py** 时若不存在会自动生成；或单独运行 **`python 生成S-MIME证书.py`** | 备份时用 cert.pem 加密邮件文件，恢复时用 key.pem 解密；默认读 `certs/`，也可用环境变量 `SMIME_CERT_PATH`、`SMIME_KEY_PATH` 指定路径 |

## 定时任务配置

### 使用 schedule 库（跨平台，开发环境推荐）

```bash
# 启动定时任务服务
cd backup_script
python scheduler.py
```

### 使用 Windows 任务计划（Windows 生产环境推荐）

```bash
# 安装 pywin32（如果未安装）
pip install pywin32
python -m pywin32_postinstall -install

# 创建 Windows 任务计划
cd backup_script
python windows_scheduler.py
```

详细说明请参考：[Windows任务计划使用说明](backup_script/README_WINDOWS_TASK.md)

## 待实现功能

- [x] 完整的备份脚本实现
- [x] S/MIME加密/解密功能
- [x] 用户认证和权限管理
- [x] 定时任务调度（支持 schedule 和 pywin32）
- [x] 邮件恢复到Maddy服务器
- [ ] 系统配置管理界面

## 许可证

MIT License

