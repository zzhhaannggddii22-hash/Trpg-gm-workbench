@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================
echo   TRPG Agent P0 - Windows Installer
echo ========================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher not found.
  echo Please install Python 3.11 or newer from https://www.python.org/downloads/windows/
  echo During installation, enable "Add Python to PATH".
  pause
  exit /b 1
)
py -3 --version
if errorlevel 1 (
  echo Python 3 not found. Please install Python 3.11 or newer.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo Created .env from template.
)
if not exist "logs" mkdir logs
if not exist "data" mkdir data
echo.
echo Installation complete.
echo Next: double-click configure.bat, edit .env, then run start.bat.
pause
exit /b 0
:failed
echo.
echo Installation failed. Check the error above.
pause
exit /b 1
