@echo off
title Demo Launcher
echo ============================================
echo   Demo environment launcher
echo ============================================
start "Neo4j" /min cmd /c "call D:\medproject\demo_env\start_neo4j.bat"
echo [1/3] Neo4j starting (waiting for port 7687)...
powershell -NoProfile -Command "for($i=0;$i -lt 60;$i++){if(Get-NetTCPConnection -State Listen -LocalPort 7687 -ErrorAction SilentlyContinue){exit 0};Start-Sleep -Milliseconds 800};exit 1"
if errorlevel 1 (
    echo [WARN] Neo4j not ready in 60s. Demo2 may fail; Demo1 unaffected.
) else (
    echo [OK] Neo4j ready.
)
echo [2/3] opening Mini RAG window...
start "Demo1" cmd /c "call D:\medproject\demo_env\run_rag.bat"
echo [3/3] opening KG QA window...
start "Demo2" cmd /c "call D:\medproject\demo_env\run_kg.bat"
echo.
echo All windows ready. Press any key to close this launcher.
pause >nul
