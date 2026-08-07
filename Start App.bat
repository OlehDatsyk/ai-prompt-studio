@echo off
REM =========================================================
REM AI Prompt Studio - Windows Startup Script
REM Creates a virtual environment (if missing), installs
REM dependencies, verifies environment variables, and
REM launches the application.
REM =========================================================

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo === AI Prompt Studio (Was made by Oleh Datsyk) ===
echo.

REM --- Check Python is installed ---
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python was not found on your PATH.
    echo Please install Python 3.11+ from https://python.org and try again.
    pause
    exit /b 1
)

REM --- Create virtual environment if it doesn't exist ---
if not exist "venv\" (
    echo [1/4] Creating virtual environment...
    python -m venv venv
) else (
    echo [1/4] Virtual environment already exists, skipping creation.
)

REM --- Activate virtual environment ---
call venv\Scripts\activate.bat

REM --- Install dependencies ---
echo [2/4] Installing dependencies...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt

REM --- Verify .env file exists ---
echo [3/4] Checking environment variables...
if not exist ".env" (
    echo No .env file found - creating one from .env.example.
    copy .env.example .env >nul
    echo.
    echo [ACTION NEEDED] Open the new .env file and add your API keys,
    echo then re-run this script.
    pause
    exit /b 0
)

REM --- Launch the application ---
echo [4/4] Starting AI Prompt Studio at http://localhost:3005 ...
echo Press CTRL+C to stop the server.
echo.
uvicorn app:app --host 0.0.0.0 --port 3005 --reload

pause
