@echo off
chcp 65001 >nul
title 修复 Windows 安全中心 / 病毒和威胁防护
echo.
echo  将以管理员权限运行修复脚本，请在 UAC 弹窗中点击“是”。
echo.

net session >nul 2>&1
if %errorlevel%==0 (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0fix-defender.ps1"
) else (
    powershell -NoProfile -Command "Start-Process -FilePath '%~dp0fix-defender.ps1' -Verb RunAs"
)

echo.
echo  完成后请重启电脑。
pause
