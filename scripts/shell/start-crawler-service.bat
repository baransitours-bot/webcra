@echo off
REM Launch Crawler Service API
REM For Windows
REM Requirements: 3.1 - Initialize Playwright in its own process
REM Change directory to project root
cd /d "%~dp0..\.."
echo.
echo 🕷️  Starting Crawler Service API...
echo.

REM Check if uvicorn is installed
python -c "import uvicorn" 2>nul
if errorlevel 1 (
    echo ⚠️  Uvicorn not installed. Installing...
    pip install uvicorn
)

REM Check if fastapi is installed
python -c "import fastapi" 2>nul
if errorlevel 1 (
    echo ⚠️  FastAPI not installed. Installing...
    pip install fastapi
)

echo ✅ Launching Crawler Service on http://localhost:8001
echo 📡 API Endpoints:
echo    POST /crawl          - Start a new crawl job
echo    GET  /status/{id}    - Get job status
echo    GET  /jobs           - List all jobs
echo    DELETE /jobs/{id}    - Cancel a pending job
echo    GET  /health         - Health check
echo.
echo Press Ctrl+C to stop
echo.

REM Launch the crawler service on port 8001
python -m services.crawler.run_service --host 127.0.0.1 --port 8001

pause
