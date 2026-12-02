@echo off
chcp 65001 >nul
title 清理演示数据
cd /d D:\medproject

echo 将要清理演示上传的资料（不会动原有 4 份指南）：
echo   文件名：高血压患者健康教育手册（演示用）
echo.
set /p ok=确认清理请输入 y 回车，其他键取消：
if /i not "%ok%"=="y" (
    echo 已取消。
    pause
    exit /b 0
)

.\env\.venv\Scripts\python.exe docs\脚本\cleanup_demo_upload.py "高血压患者健康教育手册（演示用）"
echo.
echo 记得重启网页服务（关掉 MedKB-5001 窗口，再跑 演示_知识库.bat）。
pause
