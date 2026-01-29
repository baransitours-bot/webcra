@echo off
REM ============================================================
REM  IMMIGRATION DATA POOL - ONE CLICK STARTUP
REM  The Red Button - Start Everything
REM ============================================================
setlocal enabledelayedexpansion

title Immigration Data Pool Launcher

echo.
echo  ============================================================
echo   IMMIGRATION DATA POOL - STARTUP
echo  ============================================================
echo.

REM Store script directory
set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

REM Colors for output (if supported)
set "GREEN=[92m"
set "RED=[91m"
set "YELLOW=[93m"
set "CYAN=[96m"
set "RESET=[0m"

REM ============================================================
REM  STEP 1: Check Python
REM ============================================================
echo %CYAN%[1/5] Checking Python...%RESET%

where python >nul 2>&1
if errorlevel 1 (
    echo %RED%ERROR: Python not found in PATH%RESET%
    echo Please install Python 3.10+ and add to PATH
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VER=%%i
echo       Python %PYTHON_VER% found

REM ============================================================
REM  STEP 2: Check/Activate Virtual Environment
REM ============================================================
echo %CYAN%[2/5] Checking virtual environment...%RESET%

if exist "venv\Scripts\activate.bat" (
    echo       Virtual environment found, activating...
    call venv\Scripts\activate.bat
) else (
    echo %YELLOW%      No venv found. Using system Python.%RESET%
    echo       (Run: python -m venv venv ^&^& venv\Scripts\activate ^&^& pip install -r requirements.txt)
)

REM ============================================================
REM  STEP 3: Check .env file
REM ============================================================
echo %CYAN%[3/5] Checking configuration...%RESET%

if not exist ".env" (
    echo %YELLOW%      .env file not found!%RESET%
    echo       Creating from template...

    (
        echo # Immigration Data Pool Configuration
        echo.
        echo # Database - MySQL
        echo DB_HOST=localhost
        echo DB_PORT=3306
        echo DB_NAME=immigration_data_pool
        echo DB_USER=root
        echo DB_PASSWORD=your_password_here
        echo.
        echo # LLM API Key ^(uncomment one^)
        echo # OPENROUTER_API_KEY=your_key_here
        echo # OPENAI_API_KEY=your_key_here
        echo.
        echo # Service Ports
        echo CRAWLER_PORT=8065
        echo DATA_API_PORT=8001
        echo STREAMLIT_PORT=8501
    ) > .env

    echo %RED%      IMPORTANT: Edit .env file with your database credentials!%RESET%
    echo       Opening .env for editing...
    notepad .env
    echo.
    echo       Press any key after you've configured .env...
    pause >nul
)

echo       .env file found

REM ============================================================
REM  STEP 4: Test Database Connection
REM ============================================================
echo %CYAN%[4/5] Testing database connection...%RESET%

python -c "from shared.database import Database; db = Database(); print('       Database connected successfully')" 2>nul
if errorlevel 1 (
    echo %RED%      Database connection failed!%RESET%
    echo       Please check:
    echo         1. MySQL is running
    echo         2. Database credentials in .env are correct
    echo         3. Database 'immigration_data_pool' exists
    echo.
    echo       To create database:
    echo         mysql -u root -p -e "CREATE DATABASE immigration_data_pool CHARACTER SET utf8mb4;"
    echo.
    pause
    exit /b 1
)

REM ============================================================
REM  STEP 5: Start Services
REM ============================================================
echo %CYAN%[5/5] Starting services...%RESET%
echo.

REM Parse arguments for selective startup
set START_ALL=1
set START_UI=0
set START_CRAWLER=0
set START_API=0

if "%1"=="ui" set START_ALL=0 & set START_UI=1
if "%1"=="crawler" set START_ALL=0 & set START_CRAWLER=1
if "%1"=="api" set START_ALL=0 & set START_API=1

if %START_ALL%==1 (
    set START_UI=1
    set START_CRAWLER=1
    set START_API=1
)

REM Start Crawler Service (port 8065)
if %START_CRAWLER%==1 (
    echo       Starting Crawler Service on port 8065...
    start "Crawler Service" cmd /k "cd /d %SCRIPT_DIR% && python -m services.crawler.run_service --port 8065"
    timeout /t 2 /nobreak >nul
)

REM Start Data API (port 8001)
if %START_API%==1 (
    echo       Starting Data API on port 8001...
    start "Data API" cmd /k "cd /d %SCRIPT_DIR% && python -m uvicorn services.data_api.main:app --host 0.0.0.0 --port 8001"
    timeout /t 2 /nobreak >nul
)

REM Start Streamlit Admin UI (port 8501)
if %START_UI%==1 (
    echo       Starting Admin UI on port 8501...
    timeout /t 2 /nobreak >nul

    REM Open browser
    echo.
    echo %GREEN%============================================================%RESET%
    echo %GREEN%  ALL SERVICES STARTED SUCCESSFULLY!%RESET%
    echo %GREEN%============================================================%RESET%
    echo.
    echo   Admin UI:       http://localhost:8501
    echo   Crawler API:    http://localhost:8065
    echo   Data API:       http://localhost:8001
    echo   API Docs:       http://localhost:8001/docs
    echo.
    echo   Press Ctrl+C in each window to stop services.
    echo.

    REM Open browser to Admin UI
    start http://localhost:8501

    REM Start Streamlit (this window)
    streamlit run app.py --server.port 8501
)

endlocal
