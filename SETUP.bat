@echo off
REM Immigration Data Pool - Windows Setup Script
REM This script sets up everything you need to run the system

echo =========================================
echo Immigration Data Pool - Setup
echo =========================================
echo.

REM Step 1: Check Python
echo [1/6] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python 3 not found. Please install Python 3.8+
    echo Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)
python --version
echo OK: Python found
echo.

REM Step 2: Install Python packages
echo [2/6] Installing Python packages...
echo This may take a few minutes...
python -m pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: Failed to install packages
    pause
    exit /b 1
)
echo OK: Python packages installed
echo.

REM Step 3: Install Playwright browsers
echo [3/6] Installing Playwright browsers...
python -m playwright install chromium
if errorlevel 1 (
    echo ERROR: Failed to install Playwright
    pause
    exit /b 1
)
echo OK: Playwright browser installed
echo.

REM Step 4: Check MySQL
echo [4/6] Checking MySQL (Required)...
mysql --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: MySQL not found!
    echo MySQL 8.0+ is REQUIRED (SQLite no longer supported)
    echo Download from: https://dev.mysql.com/downloads/mysql/
    echo.
    echo After installing MySQL:
    echo 1. Add MySQL to PATH
    echo 2. Configure DB credentials in .env file
    echo 3. Re-run this setup script
    pause
    exit /b 1
) else (
    mysql --version
    echo OK: MySQL found
)
echo.

REM Step 5: Create database
echo [5/6] Setting up database...
echo Please enter your MySQL root password when prompted
echo.

REM Create a temporary SQL file
echo CREATE DATABASE IF NOT EXISTS immigration_data_pool CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; > setup_temp.sql
echo USE immigration_data_pool; >> setup_temp.sql
echo CREATE TABLE IF NOT EXISTS crawled_pages (id INT AUTO_INCREMENT PRIMARY KEY, url VARCHAR(2048) NOT NULL, country VARCHAR(100), title VARCHAR(500), content LONGTEXT, metadata JSON, crawled_at DATETIME DEFAULT CURRENT_TIMESTAMP, version INT DEFAULT 1, is_latest BOOLEAN DEFAULT TRUE, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, INDEX idx_country (country), INDEX idx_latest (is_latest), INDEX idx_url (url(255))); >> setup_temp.sql
echo CREATE TABLE IF NOT EXISTS visas (id INT AUTO_INCREMENT PRIMARY KEY, visa_type VARCHAR(200) NOT NULL, country VARCHAR(100) NOT NULL, category VARCHAR(100), requirements JSON, fees JSON, processing_time VARCHAR(200), documents_required JSON, source_urls JSON, summary TEXT, key_points JSON, version INT DEFAULT 1, is_latest BOOLEAN DEFAULT TRUE, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, INDEX idx_country (country), INDEX idx_category (category), INDEX idx_latest (is_latest)); >> setup_temp.sql
echo CREATE TABLE IF NOT EXISTS general_content (id INT AUTO_INCREMENT PRIMARY KEY, country VARCHAR(100) NOT NULL, title VARCHAR(500) NOT NULL, content_type VARCHAR(100), summary TEXT, key_points JSON, content LONGTEXT, source_url VARCHAR(2048), version INT DEFAULT 1, is_latest BOOLEAN DEFAULT TRUE, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, INDEX idx_country (country), INDEX idx_type (content_type), INDEX idx_latest (is_latest)); >> setup_temp.sql
echo CREATE TABLE IF NOT EXISTS countries (code VARCHAR(10) PRIMARY KEY, name VARCHAR(100) NOT NULL, active BOOLEAN DEFAULT TRUE); >> setup_temp.sql
echo CREATE TABLE IF NOT EXISTS categories (code VARCHAR(50) PRIMARY KEY, name VARCHAR(100) NOT NULL, description TEXT); >> setup_temp.sql
echo CREATE TABLE IF NOT EXISTS settings (`key` VARCHAR(100) PRIMARY KEY, value TEXT, type VARCHAR(50), category VARCHAR(100), scope ENUM('application', 'service') DEFAULT 'application', service_name VARCHAR(100) DEFAULT NULL, description TEXT, is_editable BOOLEAN DEFAULT TRUE, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, INDEX idx_settings_category (category), INDEX idx_settings_scope (scope, service_name)); >> setup_temp.sql
echo CREATE TABLE IF NOT EXISTS settings_audit (id INT AUTO_INCREMENT PRIMARY KEY, setting_key VARCHAR(100) NOT NULL, old_value TEXT, new_value TEXT, changed_by VARCHAR(100) DEFAULT 'system', change_reason VARCHAR(255), changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, INDEX idx_audit_key (setting_key), INDEX idx_audit_time (changed_at), INDEX idx_audit_key_time (setting_key, changed_at), FOREIGN KEY (setting_key) REFERENCES settings(`key`) ON DELETE CASCADE); >> setup_temp.sql
echo SELECT 'Database and tables created successfully!' AS status; >> setup_temp.sql

mysql -u root -p < setup_temp.sql
if errorlevel 1 (
    echo ERROR: Failed to create database
    echo Please check your MySQL password and try again
    del setup_temp.sql
    pause
    exit /b 1
)

del setup_temp.sql
echo OK: Database created successfully
echo.

REM Step 6: Check .env file
echo [6/6] Checking configuration...
if not exist .env (
    echo WARNING: .env file not found!
    if exist .env.example (
        copy .env.example .env
        echo Created .env from template
        echo Please edit .env file with your API keys
    ) else (
        echo ERROR: .env.example not found
        echo Please create .env manually
    )
) else (
    findstr /C:"your-key-here" .env >nul
    if not errorlevel 1 (
        echo WARNING: .env file exists but API key looks like placeholder
        echo Please edit .env and add your real OPENROUTER_API_KEY or OPENAI_API_KEY
    ) else (
        echo OK: Configuration file exists
    )
)
echo.

REM Summary
echo =========================================
echo Setup Complete!
echo =========================================
echo.
echo Next Steps:
echo.
echo 1. Verify your .env file has valid API key:
echo    notepad .env
echo.
echo 2. Start the crawler service (in one terminal):
echo    start-crawler-service.bat
echo.
echo 3. In another terminal, start the main app:
echo    streamlit run app.py
echo.
echo 4. Open your browser to:
echo    http://localhost:8501
echo.
echo 5. Start using:
echo    - Crawler page: Collect data from websites
echo    - Manual Upload page: Upload PDF/Word/Excel files
echo    - Classifier page: Extract structured visa data
echo    - Database page: View your data
echo.
echo Documentation:
echo    baseline-docs\for-humans\01-WHAT-IS-THIS.md
echo.
echo If you have issues:
echo    - Check logs in: logs\
echo    - Read: baseline-docs\for-humans\03-SERVICES-GUIDE.md
echo.
pause
