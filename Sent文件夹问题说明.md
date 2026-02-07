# 已发送邮件无法进入发件箱问题说明

## 问题描述

在使用 Thunderbird 发送邮件时，有时会出现以下错误：
- "您的邮件已发送,但由于网络或文件访问错误,未能将副本放入发件备份文件夹中 (Sent)"
- "GetMailbox Sent: unable to open database file: no such file or directory"

## 问题原因

这个问题通常由以下几个原因导致：

### 1. Sent 文件夹不存在
- Maddy 邮件服务器在创建用户时，可能没有自动创建 Sent 文件夹
- 数据库中的 `mboxes` 表缺少对应用户的 Sent 文件夹记录

### 2. Sent 文件夹配置错误
- Sent 文件夹的 `specialuse` 字段未正确设置为 `\Sent`
- `uidvalidity` 或 `uidnext` 字段值无效（为 0 或 NULL）
- 邮件计数 (`msgsCount`) 与实际邮件数量不匹配

### 3. 数据库访问问题（Windows + Docker 环境）
- Windows 系统下使用 Docker 绑定挂载时，SQLite 数据库文件可能存在权限或路径问题
- 数据库文件被锁定，多个进程同时访问导致冲突

### 4. 数据库损坏
- SQLite 数据库文件可能损坏
- WAL (Write-Ahead Logging) 文件可能有问题

## 解决方案

### 方案 1: 使用诊断修复脚本（推荐）

运行综合诊断和修复脚本：

```powershell
python 诊断并修复Sent文件夹问题.py
```

这个脚本会：
1. 检查 Maddy 容器状态
2. 检查数据库文件完整性
3. 诊断所有用户的 Sent 文件夹状态
4. 自动修复发现的问题
5. 通过 IMAP 验证修复结果

### 方案 2: 手动修复特定用户

如果只需要修复特定用户（如 `test@localhost`）：

```powershell
python fix_sent_folder.py
```

### 方案 3: 修复所有用户

修复所有用户的 Sent 文件夹：

```powershell
python fix_all_sent_folders.py
```

### 方案 4: 创建 Sent 文件夹

如果只是缺少 Sent 文件夹：

```powershell
python create_sent_folders.py
```

### 方案 5: 修复数据库问题

如果数据库本身有问题：

```powershell
# 先停止 Maddy 容器
docker-compose stop maddy

# 修复数据库
python fix_maddy_db.py

# 重新启动容器
docker-compose start maddy
```

### 方案 6: 解决 Windows + Docker 数据库访问问题

如果是在 Windows 环境下使用 Docker，可能需要使用 Docker 命名卷而不是绑定挂载。参考 `fix_docker_volume.md` 文件。

## 预防措施

### 1. 确保 Sent 文件夹在用户创建时自动创建

可以在创建用户后立即运行 `create_sent_folders.py` 脚本。

### 2. 定期检查数据库完整性

定期运行诊断脚本：

```powershell
python diagnose_maddy_db.py
```

### 3. 使用 WAL 模式

确保数据库使用 WAL (Write-Ahead Logging) 模式，这可以提高并发性能并减少锁定问题。

### 4. 在 Windows 环境下使用 Docker 命名卷

如果使用 Windows + Docker，建议使用 Docker 命名卷而不是绑定挂载，以避免文件权限和路径问题。

## 验证修复

修复后，可以通过以下方式验证：

### 1. 运行测试脚本

```powershell
python test_sent_save.py
```

### 2. 在 Thunderbird 中测试

1. 发送一封测试邮件
2. 检查 Sent 文件夹中是否出现该邮件
3. 如果仍然失败，尝试：
   - 右键点击账户 -> 同步 -> 同步所有文件夹
   - 或者删除并重新添加账户

### 3. 检查 Maddy 日志

```powershell
docker logs maddy
```

查看是否有相关错误信息。

## 常见问题

### Q: 修复后仍然无法保存到 Sent 文件夹？

A: 
1. 确保 Maddy 容器已重启：`docker-compose restart maddy`
2. 在 Thunderbird 中重新同步文件夹
3. 检查 Maddy 日志是否有其他错误
4. 如果使用 Windows + Docker，考虑使用 Docker 命名卷

### Q: 数据库被锁定怎么办？

A:
1. 停止 Maddy 容器：`docker-compose stop maddy`
2. 等待几秒钟确保所有连接关闭
3. 运行修复脚本
4. 重新启动容器：`docker-compose start maddy`

### Q: 如何为所有新用户自动创建 Sent 文件夹？

A: 可以在创建用户的脚本中添加自动创建 Sent 文件夹的逻辑，或者定期运行 `create_sent_folders.py` 脚本。

## 相关文件

- `诊断并修复Sent文件夹问题.py` - 综合诊断和修复脚本
- `fix_sent_folder.py` - 修复特定用户的 Sent 文件夹
- `fix_all_sent_folders.py` - 修复所有用户的 Sent 文件夹
- `create_sent_folders.py` - 创建 Sent 文件夹
- `fix_maddy_db.py` - 修复 Maddy 数据库
- `diagnose_maddy_db.py` - 诊断 Maddy 数据库
- `test_sent_save.py` - 测试 Sent 文件夹功能
- `fix_docker_volume.md` - Windows + Docker 环境修复指南
