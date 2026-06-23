@echo off
setlocal

REM Run from the directory where this script lives (works on any machine/path).
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo Python was not found. Install Python 3.10+ and add it to PATH.
    echo https://www.python.org/downloads/
    pause
    exit /b 1
)

if not exist "requirements.txt" (
    echo requirements.txt not found. Run this script from the project root.
    pause
    exit /b 1
)

echo Installing dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo Starting FIFA World Cup 2026 dashboard...
echo Open http://localhost:8501 in your browser.
echo Press Ctrl+C to stop the server.
echo.

python -m streamlit run app.py

pause
