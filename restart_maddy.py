#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
重启 Maddy 容器以应用数据库更改
"""
import subprocess
import time

print("=" * 60)
print("重启 Maddy 容器")
print("=" * 60)

# 检查容器是否运行
print("\n检查 Maddy 容器状态...")
result = subprocess.run(
    ["docker", "ps", "--filter", "name=maddy", "--format", "{{.Names}}"],
    capture_output=True,
    text=True
)

if "maddy" in result.stdout:
    print("    [INFO] Maddy 容器正在运行")
    
    # 重启容器
    print("\n重启 Maddy 容器...")
    restart_result = subprocess.run(
        ["docker", "restart", "maddy"],
        capture_output=True,
        text=True
    )
    
    if restart_result.returncode == 0:
        print("    [OK] Maddy 容器重启成功")
        print("    等待容器启动...")
        time.sleep(5)
        
        # 检查容器状态
        status_result = subprocess.run(
            ["docker", "ps", "--filter", "name=maddy", "--format", "{{.Status}}"],
            capture_output=True,
            text=True
        )
        if "Up" in status_result.stdout:
            print("    [OK] Maddy 容器已成功启动")
        else:
            print("    [WARNING] 容器状态未知")
    else:
        print(f"    [ERROR] 重启失败: {restart_result.stderr}")
else:
    print("    [INFO] Maddy 容器未运行，尝试启动...")
    start_result = subprocess.run(
        ["docker", "start", "maddy"],
        capture_output=True,
        text=True
    )
    
    if start_result.returncode == 0:
        print("    [OK] Maddy 容器启动成功")
        time.sleep(5)
    else:
        print(f"    [ERROR] 启动失败: {start_result.stderr}")

print("\n" + "=" * 60)
print("完成！请重新测试 Thunderbird")
print("=" * 60)
