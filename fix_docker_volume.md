# 修复 Maddy 数据库访问问题

## 问题
Maddy 在 Windows + Docker 环境下无法访问 SQLite 数据库文件，出现 "unable to open database file" 错误。

## 解决方案：使用 Docker 命名卷

### 步骤 1: 停止并删除当前容器
```powershell
docker stop maddy
docker rm maddy
```

### 步骤 2: 创建 Docker 命名卷
```powershell
docker volume create maddy_data
```

### 步骤 3: 复制现有数据到卷中（如果需要保留数据）
```powershell
# 创建临时容器来复制数据
docker run --rm -v maddy_data:/data -v ${PWD}/maddy_data:/source alpine sh -c "cp -r /source/* /data/"
```

### 步骤 4: 更新 docker-compose.yml
将绑定挂载改为命名卷：
```yaml
services:
  maddy:
    image: foxcpp/maddy:latest
    container_name: maddy
    ports:
      - "465:465"
      - "993:993"
    volumes:
      - maddy_data:/data  # 使用命名卷而不是绑定挂载
    environment:
      - MADDY_HOSTNAME=localhost
      - MADDY_DOMAIN=localhost
    restart: unless-stopped

volumes:
  maddy_data:  # 定义命名卷
```

### 步骤 5: 启动容器
```powershell
docker-compose up -d
```

## 替代方案：如果不想使用命名卷

如果必须使用绑定挂载，可以尝试：
1. 确保数据库文件权限正确
2. 使用 WSL2 后端而不是 Hyper-V
3. 在 SQLite DSN 中添加 `_busy_timeout=5000` 参数（已在配置中添加）
