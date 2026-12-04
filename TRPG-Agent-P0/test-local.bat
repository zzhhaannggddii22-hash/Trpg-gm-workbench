@echo off
chcp 65001 >nul
echo Testing local health endpoint...
curl http://127.0.0.1:8787/health
echo.
pause
