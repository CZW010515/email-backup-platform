# Email Backup System

**邮件自动备份及 Web 管理系统** — Maddy 邮件服务 + Flask + Vue3（传输 TLS · S/MIME 内容加密 · 可视化管理）

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?logo=flask&logoColor=white)
![Vue](https://img.shields.io/badge/Vue-3-4FC08D?logo=vuedotjs&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8-4479A1?logo=mysql&logoColor=white)
![Docker](https://img.shields.io/badge/Maddy-Docker-2496ED?logo=docker&logoColor=white)

面向企业 **Maddy** 邮件场景，构建「**可加密、可调度、可恢复、可审计**」的邮件备份与管理平台：传输走 **TLS**，落盘走 **S/MIME**，管理走 **Vue3 控制台**，策略与拦截可在 Web 端配置并同步到邮件服务器。

**项目文档（三册）** 见 **[docs/README.md](docs/README.md)**：用户手册、设计说明、配置说明。

> 后端 `http://127.0.0.1:5000`，前端 `http://127.0.0.1:5178`，Maddy `993/465`（需 Docker）。

---

## 目录

- [亮点](#亮点)
- [应用场景](#应用场景)
- [系统架构](#系统架构)
- [功能说明](#功能说明)
- [技术栈](#技术栈)
- [前置要求](#前置要求)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [项目结构](#项目结构)
- [API 参考](#api-参考)
- [文档](#文档)
- [生产部署检查清单](#生产部署检查清单)
- [常见问题](#常见问题)
- [安全提示](#安全提示)
- [参与贡献](#参与贡献)
- [更新日志](#更新日志)
- [许可证](#许可证)
- [作者](#作者)

---

## 亮点

### 安全与合规

- **双套证书、职责分离**：**TLS**（`maddy_data/tls/`，Maddy 负责传输加密）与 **S/MIME**（`certs/`，备份系统负责邮件文件内容加解密），满足「传输加密 + 内容加密」类课程/毕设要求，也贴近企业分级防护思路。
- **IMAP over TLS 拉取**：默认 **993 + SSL**，避免明文嗅探；备份链路不依赖把邮件服务器目录直接暴露给外网。
- **加密落盘**：备份目录中的 `.eml` 经 `backup_script/encryption.py` 处理后再存储，即使备份盘泄露也增加还原难度。
- **JWT 鉴权 Web 管理**：管理端 API 需 Bearer Token；支持修改密码、会话隔离，避免未授权触发备份/恢复。

### 备份与恢复

- **IMAP 模式保留邮箱文件夹**：`FORCE_IMAP_BACKUP=true`（默认开启）时正确区分 **INBOX / Sent** 等文件夹；恢复时写回对应目录，避免「已发送」全部变成收件箱的常见问题。
- **多邮箱自动发现**：未配置 `BACKUP_IMAP_USERS` 时，从 `maddy_data/passwd` 扫描账号，适合多用户企业邮箱批量备份。
- **按需手动备份**：Web 触发 `POST /api/backup/trigger` 支持指定账号、时间范围、内容模式等参数（见用户手册），不必每次都全量扫库。
- **增量与元数据索引**：备份结果写入 MySQL（`backup_records` + `mail_index`），可按主题、发件人、文件夹、时间检索，而不是只能翻文件夹。
- **选择性恢复**：在备份详情中勾选邮件，解密后通过 IMAP 写回 Maddy；全程有 `restore_records` 审计。

### 邮件安全治理

- **违禁词正则引擎**：Web 端维护规则（含内置种子词），保存后同步 `maddy_data/mail_policy.json`，与 Maddy 出站/入站策略联动。
- **发件人黑名单**：一键拉黑地址，减少重复垃圾邮件。
- **拦截日志可视化**：读取 `interception_log.jsonl` 等记录，在「邮件安全」页集中查看，便于运维复盘。

### 工程与体验

- **前后端分离全栈**：Vue3 + Element Plus + ECharts 控制台；Flask REST + SQLAlchemy 后端；结构清晰，适合作品集与二次开发。
- **Maddy 一键联调**：`启动Maddy.py` + `docker-compose.yml` 自动拉起邮件服务、生成演示证书与测试账号（`test123`），降低环境搭建成本。
- **灵活调度**：`backup_script/scheduler.py`（跨平台）与 `windows_scheduler.py`（任务计划）双方案，适配实验室 Windows 与 Linux 服务器。
- **仪表盘一眼看懂**：首页展示备份次数、邮件总量、占用空间、恢复次数等统计卡片。
- **开源可上架**：环境变量 + `.env.example`；敏感目录（`certs/`、`backup_storage/`、`passwd`、`mail.db`）已 `.gitignore`；附 SECURITY 检查清单与三册文档。

---

## 应用场景

| 场景 | 系统如何支撑 |
|------|----------------|
| **日常自动备份** | 定时任务凌晨增量拉取新邮件 → 加密入库 → 次日管理员在 Web 查看记录 |
| **误删邮件恢复** | 按备份批次找到历史邮件 → 勾选恢复 → 写回 Maddy 对应文件夹 |
| **合规审计** | MySQL 留存备份/恢复时间与操作者；备份文件加密存储可离线归档 |
| **垃圾邮件治理** | 配置违禁词/黑名单 → 策略文件同步 → 查看拦截日志调整规则 |
| **毕设/实训演示** | Docker Maddy + 演示账号 + `create_test_data.py` 无邮件服也可先看 UI |

---

## 系统架构

```mermaid
flowchart TB
  subgraph Browser
    UI[Vue3 Admin :5178]
  end
  subgraph Application
    API[Flask REST :5000]
    JOB[backup_script / scheduler]
  end
  subgraph Mail
    MADDY[Maddy Docker<br/>IMAP 993 · SMTP 465]
  end
  subgraph Storage
    DB[(MySQL mail_backup)]
    FILES[backup_storage<br/>S/MIME .eml]
  end
  UI -->|JWT /api| API
  API --> DB
  API --> FILES
  JOB -->|IMAP TLS| MADDY
  JOB --> FILES
  API -->|restore| MADDY
```

**备份流程**

```mermaid
sequenceDiagram
  participant S as scheduler / 手动触发
  participant B as backup_script
  participant M as Maddy IMAP
  participant F as backup_storage
  participant D as MySQL
  S->>B: 执行备份
  B->>M: LOGIN + FETCH
  B->>F: 加密写入 .eml
  B->>D: backup_records + mail_index
```

---

## 功能说明

| 页面 | 路径 | 说明 |
|------|------|------|
| 首页 | `/` | 备份/恢复统计 |
| 备份记录 | `/backup-records` | 列表、筛选、手动备份 |
| 备份详情 | `/backup-records/:id` | 邮件索引列表 |
| 恢复记录 | `/restore-records` | 历史恢复任务 |
| 邮件安全 | `/mail-security` | 违禁词、黑名单、拦截日志 |
| 个人中心 | `/profile` | 资料、改密 |

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3 · Flask 3 · SQLAlchemy · PyJWT · PyMySQL |
| 前端 | Vue 3 · Vite 5 · Element Plus · ECharts · Axios |
| 邮件 | Maddy（Docker）· IMAP SSL · S/MIME（cryptography） |
| 数据库 | MySQL 8 |
| 调度 | `schedule` · `pywin32`（Windows 任务计划） |

---

## 前置要求

| 项 | 要求 |
|----|------|
| Python | 3.10+，根目录 `venv` |
| Node | 18+，pnpm 推荐 |
| MySQL | 8.x，库名 `mail_backup` |
| Docker | 运行 Maddy（Windows 用 Docker Desktop） |

---

## 快速开始

### 1. 克隆与配置

```bash
git clone https://github.com/CZW010515/email-backup.git
cd email-backup
```

```powershell
Copy-Item .env.example .env
# 编辑 DB_PASSWORD、SECRET_KEY
```

### 2. 依赖与数据库

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt

mysql -u root -p -e "CREATE DATABASE mail_backup CHARACTER SET utf8mb4;"
mysql -u root -p mail_backup < backend\database\init.sql
```

### 3. Maddy 邮件服务器

```powershell
python 启动Maddy.py
```

### 4. 后端

```powershell
cd backend
python run.py
```

### 5. 前端

```powershell
cd frontend
pnpm install
pnpm dev
```

访问：**http://127.0.0.1:5178**  
Web 登录：**admin / admin123**

详细步骤：[docs/用户手册.md](docs/用户手册.md) 第 5 章

---

## 配置说明

| 文件 | 说明 |
|------|------|
| [.env.example](.env.example) | 数据库、JWT、Maddy、备份路径 |
| [docs/配置说明.md](docs/配置说明.md) | 双证书、垃圾邮件策略 |

**两套证书**（均本地生成，勿提交 Git）：

| 用途 | 路径 |
|------|------|
| Maddy 传输 TLS | `maddy_data/tls/` |
| 备份 S/MIME | `certs/cert.pem`、`certs/key.pem` |

---

## 项目结构

```text
email-backup/
├── backend/              # Flask API
│   ├── app/api/          # auth, backup, restore, spam, dashboard
│   ├── app/services/
│   └── database/init.sql
├── frontend/             # Vue3 管理端
├── backup_script/        # IMAP 备份、加密、定时任务
├── maddy_data/           # Maddy 配置（mail.db/passwd 运行时忽略）
├── 启动Maddy.py          # Docker + 证书 + 演示账号
├── docs/
├── 系统设计说明.md        # 毕设长文
├── 系统功能流程图.md
├── SECURITY.md
└── LICENSE
```

---

## API 参考

```http
Authorization: Bearer <token>
```

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/auth/login` | 登录 |
| GET | `/api/dashboard/stats` | 统计 |
| GET | `/api/backup-records` | 备份列表 |
| GET | `/api/backup-records/:id/mails` | 邮件列表 |
| POST | `/api/backup/trigger` | 触发备份 |
| POST | `/api/restore` | 恢复 |
| GET | `/api/restore-records` | 恢复记录 |
| GET/POST | `/api/spam/keywords` | 违禁词 |
| GET | `/api/spam/interceptions` | 拦截日志 |

详见 [docs/设计说明.md](docs/设计说明.md)。

---

## 文档

**项目文档（三册）** 见 **[docs/README.md](docs/README.md)**：用户手册、设计说明、配置说明。

| 文档 | 说明 |
|------|------|
| [docs/用户手册.md](docs/用户手册.md) | 部署、界面操作、备份恢复、排障 |
| [docs/设计说明.md](docs/设计说明.md) | 架构、数据库、API、流水线、源码索引 |
| [docs/配置说明.md](docs/配置说明.md) | 环境变量、双证书、Maddy、反垃圾 |
| [SECURITY.md](SECURITY.md) | **公开前必读** |

> 根目录 [系统设计说明.md](系统设计说明.md)、[系统功能流程图.md](系统功能流程图.md) 已迁移至 `docs/`，仅保留跳转链接。

---

## 生产部署检查清单

- [ ] 修改 `admin` 默认密码与 Maddy 邮箱密码
- [ ] 设置强 `SECRET_KEY`、`JWT_SECRET_KEY`、`DB_PASSWORD`
- [ ] 确认未提交 `.env`、`certs/`、`backup_storage/`、`maddy_data/passwd`、`mail.db`
- [ ] 生产使用 Gunicorn + Nginx，关闭 `DEBUG`
- [ ] 限制 CORS 为前端正式域名

---

## 常见问题

<details>
<summary><b>前端无法访问 API</b></summary>

确认 Flask 在 5000 运行，且 Vite 代理指向 <code>http://localhost:5000</code>（端口见 <code>frontend/vite.config.js</code>，当前为 <strong>5178</strong>）。
</details>

<details>
<summary><b>Maddy 连接失败</b></summary>

确认 Docker 已启动并执行 <code>python 启动Maddy.py</code>；IMAP 使用 993 + <code>MADDY_USE_SSL=true</code>。
</details>

<details>
<summary><b>已发送邮件文件夹不对</b></summary>

设置 <code>FORCE_IMAP_BACKUP=true</code>（默认已开），走 IMAP 以保留 Sent/INBOX。
</details>

<details>
<summary><b>push 仓库很大</b></summary>

检查是否误提交 <code>backup_storage/</code>、<code>maddy_data/mail.db</code>、<code>venv/</code>。
</details>

---

## 安全提示

公开仓库前请阅读 **[SECURITY.md](SECURITY.md)**。`maddy_data/passwd` 含 bcrypt 哈希，已通过 `.gitignore` 排除；若曾提交请从历史移除并轮换密码。

---

## 参与贡献

欢迎 [Issue](https://github.com/CZW010515/email-backup/issues) 与 PR，见 [CONTRIBUTING.md](CONTRIBUTING.md)。

---

## 更新日志

见 [CHANGELOG.md](CHANGELOG.md)。

---

## 许可证

[MIT License](LICENSE) © 2026 Chang Zhiwei

---

## 作者

**Chang Zhiwei** · GitHub: [CZW010515](https://github.com/CZW010515)

---

## 相关仓库

- GitHub：<https://github.com/CZW010515/email-backup>
- Gitee（历史）：<https://gitee.com/CZW010515/email-backup>
