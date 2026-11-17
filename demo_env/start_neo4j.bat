@echo off
title Neo4j Server (keep open during demo)
set JAVA_HOME=D:\medproject\env\kg\jre\jdk-11.0.33+10-jre
set Path=%JAVA_HOME%\bin;%Path%
netstat -ano | findstr "LISTENING" | findstr ":7687 " >nul
if not errorlevel 1 (
    echo [OK] Neo4j already running. This window can be closed.
    timeout /t 4 >nul
    exit
)
cd /d D:\medproject\env\kg\neo4j\neo4j-community-4.4.48
echo Starting Neo4j console...
call .\bin\neo4j.bat console
pause
