@echo off
title Medical KB - One-click launcher
echo ============================================
echo  Medical Knowledge Base - start all services
echo ============================================

REM 1. Neo4j (graph DB)
netstat -ano | findstr "LISTENING" | findstr ":7687 " >nul
if errorlevel 1 (
    echo [1/3] Starting Neo4j (minimized window)...
    start "Neo4j" /min cmd /c "call D:\medproject\demo_env\start_neo4j.bat"
    powershell -NoProfile -Command "for($i=0;$i -lt 60;$i++){if(Get-NetTCPConnection -State Listen -LocalPort 7687 -ErrorAction SilentlyContinue){exit 0};Start-Sleep -Milliseconds 800};exit 1"
) else (
    echo [1/3] Neo4j already running.
)

REM 2. Graph QA service (port 5000)
netstat -ano | findstr "LISTENING" | findstr ":5000 " >nul
if errorlevel 1 (
    echo [2/3] Starting Graph QA (port 5000)...
    start "GraphQA-5000" cmd /k "cd /d D:\medproject\ref\QASystemOnMedicalKG && set PYTHONIOENCODING=utf-8 && .\.venv\Scripts\python.exe web.py"
) else (
    echo [2/3] Graph QA already running.
)

REM 3. Knowledge-base web (port 5001)
netstat -ano | findstr "LISTENING" | findstr ":5001 " >nul
if errorlevel 1 (
    echo [3/3] Starting Knowledge-base web (port 5001)...
    start "MedKB-5001" cmd /k "cd /d D:\medproject\code\kb_agent && set PYTHONIOENCODING=utf-8 && D:\medproject\env\.venv\Scripts\python.exe kb_web.py"
) else (
    echo [3/3] Knowledge-base web already running.
)

echo.
echo Opening browser...
start "" "http://127.0.0.1:5001/"
echo.
echo All services ready. Keep the 3 black windows open.
echo Close them to stop the services.
timeout /t 6 >nul
