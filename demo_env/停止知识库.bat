@echo off
chcp 65001 >nul
title 停止知识库服务
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5001 " ^| findstr "LISTENING"') do (
    echo 结束进程 PID %%a
    taskkill /F /PID %%a >nul 2>&1
)
echo 5001 端口已释放。
timeout /t 2 >nul
