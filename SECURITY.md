# 安全说明

## 公开仓库前必读

### 1. 不要提交

| 路径 | 说明 |
|------|------|
| `.env` | 数据库、JWT、Maddy 密码 |
| `certs/`、`*.pem`、`*.key` | S/MIME 与 TLS 私钥 |
| `backup_storage/` | 真实备份邮件数据 |
| `maddy_data/passwd` | 邮箱账号 bcrypt 哈希 |
| `maddy_data/mail.db*` | Maddy 邮件库 |
| `maddy_data/tls/` | Maddy 传输层证书私钥 |
| `venv/`、`node_modules/` | 依赖目录 |

### 2. 环境变量

使用根目录 [.env.example](.env.example) 复制为 `.env`，设置：

- `DB_PASSWORD` / `DATABASE_URL`
- `SECRET_KEY`、`JWT_SECRET_KEY`
- `MADDY_PASSWORD`（若与演示默认 `test123` 不同）

若曾在 Gitee 提交过 `root:root` 等数据库连接串，请 **轮换 MySQL 密码**。

### 3. 两套证书

| 用途 | 目录 | 提交策略 |
|------|------|----------|
| 传输加密（Maddy TLS） | `maddy_data/tls/` | **不提交**，本地/容器生成 |
| 内容加密（S/MIME 备份） | `certs/` | **不提交**，`启动Maddy.py` 可生成 |

### 4. 默认账号

- Web 管理端：`admin` / `admin123`（见 `init.sql` / `create_test_data.py`）
- Maddy 邮箱：演示密码常为 `test123`（脚本内默认值）

生产环境必须修改。

若上述文件曾被跟踪：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/untrack-sensitive.ps1
```

## 报告漏洞

请通过 GitHub Issues 说明，勿粘贴真实密钥或备份邮件内容。
