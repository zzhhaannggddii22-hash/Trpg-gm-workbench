@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\\Scripts\\python.exe" (
  echo Please run install.bat first.
  pause
  exit /b 1
)
if not exist ".env" (
  echo Please run install.bat first.
  pause
  exit /b 1
)
for /f "tokens=1,* delims==" %%A in ('findstr /b "HOST=" .env') do set HOST=%%B
for /f "tokens=1,* delims==" %%A in ('findstr /b "PORT=" .env') do set PORT=%%B
if "%HOST%"=="" set HOST=0.0.0.0
if "%PORT%"=="" set PORT=8787
echo Starting TRPG Agent P0...
echo Local health: http://127.0.0.1:%PORT%/health
echo LAN health: use your PC IPv4 address with port %PORT%
echo Knowledge is loaded by the server from the configured local path.
echo Keep this window open while playing.
".venv\\Scripts\\python.exe" -m uvicorn server.app:app --host %HOST% --port %PORT%
pause
