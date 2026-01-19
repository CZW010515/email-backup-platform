@echo off
chcp 65001 >nul
echo ========================================
echo 启动Maddy邮件服务器
echo ========================================
echo.

REM 删除旧容器（如果存在）
echo 清理旧容器...
docker rm -f maddy 2>nul

echo.
echo 启动Maddy容器...
echo 配置文件: maddy_data/maddy.conf
echo 证书目录: maddy_data/tls/
echo.

REM 获取当前目录路径
set CURRENT_DIR=%cd%

REM 启动Maddy容器（使用成功的配置）
docker run -d ^
  --name maddy ^
  -p 25:25 ^
  -p 143:143 ^
  -p 993:993 ^
  -v "%CURRENT_DIR%\maddy_data:/data" ^
  -e MADDY_HOSTNAME=localhost ^
  -e MADDY_DOMAIN=localhost ^
  foxcpp/maddy:0.7

echo.
echo 等待容器启动...
timeout /t 5 /nobreak >nul

echo.
echo ========================================
echo 容器状态:
docker ps -a | findstr maddy

echo.
echo ========================================
echo 如果容器未运行，查看日志:
echo docker logs maddy
echo.

pause
