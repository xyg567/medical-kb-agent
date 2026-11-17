@echo off
title Demo1 - Mini RAG (keep open)
color 0A
mode con: cols=110 lines=48
set HF_HOME=D:\medproject\env\hf-cache
set HF_HUB_OFFLINE=1
set PYTHONIOENCODING=utf-8
cd /d D:\medproject
echo [Setup] running normal question: TACE indication
.\env\.venv\Scripts\python.exe code\kb_agent\mini_rag.py
echo(
echo ============================================================
echo  NOW YOU: type the line below and press Enter
echo  (refusal demo - out of corpus question)
echo.
echo .\env\.venv\Scripts\python.exe code\kb_agent\mini_rag.py "aspirin for hair loss"
echo ============================================================
cmd /k