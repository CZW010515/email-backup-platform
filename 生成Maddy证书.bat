@echo off
chcp 65001 >nul
echo ========================================
echo 生成Maddy TLS证书
echo ========================================
echo.

REM 创建证书目录
if not exist "maddy_data\tls" mkdir maddy_data\tls

echo 使用OpenSSL生成自签名证书...
echo 如果没有OpenSSL，将使用Docker容器生成
echo.

REM 检查是否有OpenSSL
where openssl >nul 2>&1
if %errorlevel% neq 0 (
    echo 未找到OpenSSL，使用Docker生成证书...
    docker run --rm -v "%cd%\maddy_data:/data" alpine/openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout /data/tls/privkey.pem -out /data/tls/fullchain.pem -subj "/CN=localhost"
) else (
    echo 使用本地OpenSSL生成证书...
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout maddy_data\tls\privkey.pem -out maddy_data\tls\fullchain.pem -subj "/CN=localhost"
)

if exist "maddy_data\tls\privkey.pem" (
    echo.
    echo ✓ 证书生成成功！
    echo   私钥: maddy_data\tls\privkey.pem
    echo   证书: maddy_data\tls\fullchain.pem
) else (
    echo.
    echo ✗ 证书生成失败
    echo   将尝试使用禁用TLS的配置
)

echo.
pause


