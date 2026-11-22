@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   AIFoodBot - AI calorie counter
echo ============================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found!
    echo Run setup first:
    echo   python -m venv .venv
    echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    exit /b 1
)

if not exist ".env" (
    echo [ERROR] .env file not found!
    echo Copy .env.example to .env and fill in BOT_TOKEN and OPENAI_API_KEY
    pause
    exit /b 1
)

echo Starting bot...
echo.
".venv\Scripts\python.exe" main.py
pause
