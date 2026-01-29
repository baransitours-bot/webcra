@echo off
REM Legacy Data Migration Script
REM Migrates old visas and general_content to new flexible classification system

echo ========================================
echo Legacy Data Migration
echo ========================================
echo.

cd /d "%~dp0.."

if not exist "venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found!
    echo Please run SETUP.bat first
    pause
    exit /b 1
)

echo Running migration...
echo.

venv\Scripts\python.exe scripts\migrate_legacy_data.py

echo.
echo ========================================
echo Migration complete!
echo ========================================
echo.

pause
