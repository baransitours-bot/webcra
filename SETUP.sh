#!/bin/bash
# Immigration Data Pool - Complete Setup Script
# This script sets up everything you need to run the system

set -e  # Exit on error

echo "========================================="
echo "Immigration Data Pool - Setup"
echo "========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Step 1: Check Python
echo -e "${YELLOW}[1/6] Checking Python...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.8+${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 --version)
echo -e "${GREEN}✅ Found: $PYTHON_VERSION${NC}"
echo ""

# Step 2: Install Python packages
echo -e "${YELLOW}[2/6] Installing Python packages...${NC}"
echo "This may take a few minutes..."
python3 -m pip install -r requirements.txt --quiet
echo -e "${GREEN}✅ Python packages installed${NC}"
echo ""

# Step 3: Install Playwright browsers
echo -e "${YELLOW}[3/6] Installing Playwright browsers...${NC}"
python3 -m playwright install chromium --quiet
echo -e "${GREEN}✅ Playwright browser installed${NC}"
echo ""

# Step 4: Check MySQL
echo -e "${YELLOW}[4/6] Checking MySQL...${NC}"
if ! command -v mysql &> /dev/null; then
    echo -e "${RED}❌ MySQL not found. Please install MySQL 8.0+${NC}"
    exit 1
fi
MYSQL_VERSION=$(mysql --version)
echo -e "${GREEN}✅ Found: $MYSQL_VERSION${NC}"
echo ""

# Step 5: Create database
echo -e "${YELLOW}[5/6] Setting up database...${NC}"
echo "Please enter your MySQL root password when prompted:"

# Try to create database (will ask for password)
mysql -u root -p << 'EOF'
CREATE DATABASE IF NOT EXISTS immigration_data_pool
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE immigration_data_pool;

-- Create tables
CREATE TABLE IF NOT EXISTS crawled_pages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    url VARCHAR(2048) NOT NULL,
    country VARCHAR(100),
    title VARCHAR(500),
    content LONGTEXT,
    metadata JSON,
    crawled_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    version INT DEFAULT 1,
    is_latest BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_country (country),
    INDEX idx_latest (is_latest),
    INDEX idx_url (url(255))
);

CREATE TABLE IF NOT EXISTS visas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    visa_type VARCHAR(200) NOT NULL,
    country VARCHAR(100) NOT NULL,
    category VARCHAR(100),
    requirements JSON,
    fees JSON,
    processing_time VARCHAR(200),
    documents_required JSON,
    source_urls JSON,
    summary TEXT,
    key_points JSON,
    version INT DEFAULT 1,
    is_latest BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_country (country),
    INDEX idx_category (category),
    INDEX idx_latest (is_latest)
);

CREATE TABLE IF NOT EXISTS general_content (
    id INT AUTO_INCREMENT PRIMARY KEY,
    country VARCHAR(100) NOT NULL,
    title VARCHAR(500) NOT NULL,
    content_type VARCHAR(100),
    summary TEXT,
    key_points JSON,
    content LONGTEXT,
    source_url VARCHAR(2048),
    version INT DEFAULT 1,
    is_latest BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_country (country),
    INDEX idx_type (content_type),
    INDEX idx_latest (is_latest)
);

CREATE TABLE IF NOT EXISTS countries (
    code VARCHAR(10) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    active BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS categories (
    code VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS settings (
    `key` VARCHAR(100) PRIMARY KEY,
    value TEXT,
    type VARCHAR(50),
    category VARCHAR(100)
);

SELECT 'Database and tables created successfully!' AS status;
EOF

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Database created successfully${NC}"
else
    echo -e "${RED}❌ Failed to create database. Check your MySQL password.${NC}"
    exit 1
fi
echo ""

# Step 6: Check .env file
echo -e "${YELLOW}[6/6] Checking configuration...${NC}"
if [ ! -f .env ]; then
    echo -e "${RED}❌ .env file not found!${NC}"
    echo "Creating .env from template..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo -e "${YELLOW}⚠️  Please edit .env file with your API keys${NC}"
    else
        echo -e "${RED}❌ .env.example not found. Please create .env manually.${NC}"
    fi
else
    # Check if API key is set
    if grep -q "your-key-here" .env || grep -q "xxx" .env; then
        echo -e "${YELLOW}⚠️  .env file exists but API key looks like placeholder${NC}"
        echo -e "${YELLOW}   Please edit .env and add your real OPENROUTER_API_KEY or OPENAI_API_KEY${NC}"
    else
        echo -e "${GREEN}✅ Configuration file exists${NC}"
    fi
fi
echo ""

# Summary
echo "========================================="
echo -e "${GREEN}✅ Setup Complete!${NC}"
echo "========================================="
echo ""
echo "📋 Next Steps:"
echo ""
echo "1. Verify your .env file has valid API key:"
echo "   nano .env"
echo ""
echo "2. Start the crawler service:"
echo "   ./start-crawler-service.sh"
echo ""
echo "3. In another terminal, start the main app:"
echo "   streamlit run app.py"
echo ""
echo "4. Open your browser to:"
echo "   http://localhost:8501"
echo ""
echo "5. Start using:"
echo "   - Crawler page: Collect data from websites"
echo "   - Manual Upload page: Upload PDF/Word/Excel files"
echo "   - Classifier page: Extract structured visa data"
echo "   - Database page: View your data"
echo ""
echo "📖 Documentation:"
echo "   baseline-docs/for-humans/01-WHAT-IS-THIS.md"
echo ""
echo "🆘 If you have issues:"
echo "   - Check logs in: logs/"
echo "   - Read: baseline-docs/for-humans/03-SERVICES-GUIDE.md"
echo ""
