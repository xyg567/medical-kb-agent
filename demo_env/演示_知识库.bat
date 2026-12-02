@echo off
chcp 65001 >nul
title 医疗知识库 · 演示启动器
cd /d D:\medproject

echo ============================================
echo   医疗知识库 · 演示启动（只起网页，不起 Neo4j）
echo ============================================

netstat -ano | findstr "LISTENING" | findstr ":5001 " >nul
if errorlevel 1 (
    echo [1/3] 启动网页服务（首次加载模型约 10 秒）...
    start "MedKB-5001" cmd /k "cd /d D:\medproject\code\kb_agent && set PYTHONIOENCODING=utf-8 && D:\medproject\env\.venv\Scripts\python.exe kb_web.py"
) else (
    echo [1/3] 服务已在运行，跳过启动。
)

echo [2/3] 等待服务就绪...
powershell -NoProfile -Command "for($i=0;$i -lt 60;$i++){try{$r=Invoke-WebRequest -Uri http://127.0.0.1:5001/stats -UseBasicParsing -TimeoutSec 2;if($r.StatusCode -eq 200){exit 0}}catch{};Start-Sleep -Milliseconds 1000};exit 1"
if errorlevel 1 (
    echo [错误] 60 秒内没起来，看看 MedKB-5001 那个窗口的报错。
    pause
    exit /b 1
)

echo [3/3] 打开浏览器...
start "" "http://127.0.0.1:5001/"

echo.
echo ================= 演示问题清单 =================
echo  1. 乳腺癌的内分泌治疗            -^> 摘录模式，5 条原文 + 页码
echo  2. 点底部「第34页」               -^> 弹出 PDF 原页，核对
echo  3. 切「AI总结」再问一次          -^> 流式回答（约 5-10 秒）
echo  4. 今天天气怎么样                -^> 拒答 + 覆盖范围
echo  5. 上传：演示资料\高血压患者健康教育手册（演示用）.pdf
echo  6. 高血压患者每天食盐摄入量应控制在多少  -^> 命中新资料
echo ================================================
echo.
echo 演示结束后：运行「清理演示数据.bat」把第 5 步加的块删掉。
pause
