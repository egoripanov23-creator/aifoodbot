@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   AIFoodBot - First time setup
echo ============================================
echo.

set "PY_CMD="
py -3.12 -V >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set "PY_CMD=py -3.12"
    goto :found
)
python -V >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set "PY_CMD=python"
    goto :found
)

echo [ERROR] Python 3.12 not found!
echo Install it from https://www.python.org/downloads/
echo Remember to check "Add Python to PATH" during installation.
pause
exit /b 1

:found
echo Using: %PY_CMD%
echo.

echo [1/3] Creating virtual environment...
%PY_CMD% -m venv .venv
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to create virtual environment
    pause
    exit /b 1
)

echo [2/3] Installing dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)

echo [3/3] Creating .env from template...
if not exist ".env" (
    copy .env.example .env >nul
    echo Created .env - open it and fill in BOT_TOKEN and AI_API_KEY
) else (
    echo .env already exists, skipping
)

echo.
echo ============================================
echo   Setup complete!
echo ============================================
echo Next steps:
echo   1. Open .env and set BOT_TOKEN (from @BotFather)
echo   2. Run start.bat to launch the bot
echo.
pause
