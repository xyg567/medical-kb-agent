@echo off
title Demo2 - Medical KG QA (keep open)
color 0B
mode con: cols=110 lines=44
set PYTHONIOENCODING=utf-8
cd /d D:\medproject\ref\QASystemOnMedicalKG
D:\medproject\env\kg\pykg\Scripts\python.exe chatbot_graph.py
echo.
echo (if program exits, Neo4j is not ready - run start_neo4j.bat first)
cmd /k
