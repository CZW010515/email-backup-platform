# Changelog

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [Unreleased]

### Added

- 开源文档：README（徽章、Mermaid）、`docs/`、`SECURITY.md`、MIT `LICENSE`
- README「亮点」分四大类详述 +「应用场景」表；用户手册扩充核心亮点与演示要点
- 根目录 `.env.example`；`maddy_data/passwd.example`

### Changed

- 文档对齐 excel-template-report：**docs/用户手册.md**、**docs/设计说明.md**、**docs/配置说明.md**
- 原根目录《系统设计说明》《系统功能流程图》改为跳转至 docs/
- 数据库连接改为 `DATABASE_URL` / `DB_*` 环境变量
- `backend/run.py` 自动加载根目录 `.env`
- `.gitignore` 排除 Maddy 运行时数据与 `passwd`

### Security

- 移除 `config.py` 中硬编码 `root:root` 数据库密码

## [1.0.0] - 2026-05-20

### Added

- 邮件自动备份与 Web 管理：Flask + Vue3 + Maddy + S/MIME
- IMAP 增量备份、恢复、垃圾邮件策略、JWT 登录
