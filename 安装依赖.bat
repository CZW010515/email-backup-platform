@echo off
chcp 65001 >nul
echo ========================================
echo    邮件备份系统 - 依赖安装脚本
echo ========================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.8或更高版本
    pause
    exit /b 1
)

echo [1/5] 检查Python版本...
python --version
echo.

REM 检查虚拟环境是否存在
if exist "venv\Scripts\activate.bat" (
    echo [2/5] 虚拟环境已存在，跳过创建步骤
) else (
    echo [2/5] 正在创建虚拟环境...
    python -m venv venv
    if errorlevel 1 (
        echo [错误] 虚拟环境创建失败
        pause
        exit /b 1
    )
    echo [成功] 虚拟环境创建完成
)
echo.

REM 激活虚拟环境
echo [3/5] 正在激活虚拟环境...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo [错误] 虚拟环境激活失败
    pause
    exit /b 1
)
echo [成功] 虚拟环境已激活
echo.

REM 升级pip
echo [4/5] 正在升级pip...
python -m pip install --upgrade pip
if errorlevel 1 (
    echo [警告] pip升级失败，继续安装依赖...
) else (
    echo [成功] pip升级完成
)
echo.

REM 安装依赖
echo [5/5] 正在安装项目依赖...
if not exist "requirements.txt" (
    echo [错误] 未找到requirements.txt文件
    pause
    exit /b 1
)

python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [错误] 依赖安装失败，请检查错误信息
    pause
    exit /b 1
)

echo.
echo ========================================
echo    安装完成！
echo ========================================
echo.
echo 提示：下次使用时，请先激活虚拟环境：
echo     venv\Scripts\activate
echo.
pause
