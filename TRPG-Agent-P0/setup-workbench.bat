@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo This script no longer downloads or repairs the Workbench.
echo Your existing knowledge folder is treated as user data and will not be modified.
echo The server resolves supported local layouts and reports file-level diagnostics at /api/gm/status.
echo To configure a non-standard location, set GM_WORKBENCH_PATH in .env.
exit /b 0
