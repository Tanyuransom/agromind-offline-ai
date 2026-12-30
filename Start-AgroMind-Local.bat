@echo off
title AgroMind Local AI - 100%% Offline E-Agriculture Local API
cd /d "%~dp0"
echo ============================================================================
echo   CSC 4121 AI Final Exam - AgroMind Local AI (100%% Offline)
echo   Local API & Dashboard: http://127.0.0.1:8000
echo   OpenAPI 3.1 Spec     : http://127.0.0.1:8000/openapi.json
echo ============================================================================
python -m agromind --host 127.0.0.1 --port 8000 --open-browser
pause
