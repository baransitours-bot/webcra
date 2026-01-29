#!/bin/bash
# ============================================================
#  IMMIGRATION DATA POOL - ONE CLICK STARTUP
#  The Red Button - Start Everything
# ============================================================

set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo ""
echo "============================================================"
echo "  IMMIGRATION DATA POOL - STARTUP"
echo "============================================================"
echo ""

# Store script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# ============================================================
#  STEP 1: Check Python
# ============================================================
echo -e "${CYAN}[1/5] Checking Python...${NC}"

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}ERROR: Python3 not found${NC}"
    echo "Please install Python 3.10+"
    exit 1
fi

PYTHON_VER=$(python3 --version 2>&1 | cut -d' ' -f2)
echo "      Python $PYTHON_VER found"

# ============================================================
#  STEP 2: Check/Activate Virtual Environment
# ============================================================
echo -e "${CYAN}[2/5] Checking virtual environment...${NC}"

if [ -f "venv/bin/activate" ]; then
    echo "      Virtual environment found, activating..."
    source venv/bin/activate
else
    echo -e "${YELLOW}      No venv found. Using system Python.${NC}"
    echo "      (Run: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt)"
fi

# ============================================================
#  STEP 3: Check .env file
# ============================================================
echo -e "${CYAN}[3/5] Checking configuration...${NC}"

if [ ! -f ".env" ]; then
    echo -e "${YELLOW}      .env file not found!${NC}"
    echo "      Creating from template..."

    cat > .env << 'EOF'
# Immigration Data Pool Configuration

# Database - MySQL
DB_HOST=localhost
DB_PORT=3306
DB_NAME=immigration_data_pool
DB_USER=root
DB_PASSWORD=your_password_here

# LLM API Key (uncomment one)
# OPENROUTER_API_KEY=your_key_here
# OPENAI_API_KEY=your_key_here

# Service Ports
CRAWLER_PORT=8002
DATA_API_PORT=8001
STREAMLIT_PORT=8501
EOF

    echo -e "${RED}      IMPORTANT: Edit .env file with your database credentials!${NC}"
    echo ""
    echo "      Edit .env, then run this script again."

    # Try to open in editor
    if command -v nano &> /dev/null; then
        nano .env
    elif command -v vim &> /dev/null; then
        vim .env
    fi

    exit 1
fi

echo "      .env file found"

# ============================================================
#  STEP 4: Test Database Connection
# ============================================================
echo -e "${CYAN}[4/5] Testing database connection...${NC}"

if ! python3 -c "from shared.database import Database; db = Database(); print('      Database connected successfully')" 2>/dev/null; then
    echo -e "${RED}      Database connection failed!${NC}"
    echo "      Please check:"
    echo "        1. MySQL is running"
    echo "        2. Database credentials in .env are correct"
    echo "        3. Database 'immigration_data_pool' exists"
    echo ""
    echo "      To create database:"
    echo "        mysql -u root -p -e \"CREATE DATABASE immigration_data_pool CHARACTER SET utf8mb4;\""
    echo ""
    exit 1
fi

# ============================================================
#  STEP 5: Start Services
# ============================================================
echo -e "${CYAN}[5/5] Starting services...${NC}"
echo ""

# Parse arguments for selective startup
START_ALL=1
START_UI=0
START_CRAWLER=0
START_API=0

case "$1" in
    ui)
        START_ALL=0
        START_UI=1
        ;;
    crawler)
        START_ALL=0
        START_CRAWLER=1
        ;;
    api)
        START_ALL=0
        START_API=1
        ;;
esac

if [ $START_ALL -eq 1 ]; then
    START_UI=1
    START_CRAWLER=1
    START_API=1
fi

# Function to cleanup background processes on exit
cleanup() {
    echo ""
    echo "Shutting down services..."
    if [ ! -z "$CRAWLER_PID" ]; then
        kill $CRAWLER_PID 2>/dev/null || true
    fi
    if [ ! -z "$API_PID" ]; then
        kill $API_PID 2>/dev/null || true
    fi
    exit 0
}
trap cleanup SIGINT SIGTERM

# Start Crawler Service (port 8002)
if [ $START_CRAWLER -eq 1 ]; then
    echo "      Starting Crawler Service on port 8002..."
    python3 -m services.crawler.run_service --port 8002 &
    CRAWLER_PID=$!
    sleep 2
fi

# Start Data API (port 8001)
if [ $START_API -eq 1 ]; then
    echo "      Starting Data API on port 8001..."
    python3 -m uvicorn services.data_api.main:app --host 0.0.0.0 --port 8001 &
    API_PID=$!
    sleep 2
fi

# Start Streamlit Admin UI (port 8501)
if [ $START_UI -eq 1 ]; then
    echo "      Starting Admin UI on port 8501..."
    sleep 2

    echo ""
    echo -e "${GREEN}============================================================${NC}"
    echo -e "${GREEN}  ALL SERVICES STARTED SUCCESSFULLY!${NC}"
    echo -e "${GREEN}============================================================${NC}"
    echo ""
    echo "  Admin UI:       http://localhost:8501"
    echo "  Crawler API:    http://localhost:8065"
    echo "  Data API:       http://localhost:8001"
    echo "  API Docs:       http://localhost:8001/docs"
    echo ""
    echo "  Press Ctrl+C to stop all services."
    echo ""

    # Open browser (platform-specific)
    if command -v xdg-open &> /dev/null; then
        xdg-open http://localhost:8501 &
    elif command -v open &> /dev/null; then
        open http://localhost:8501 &
    fi

    # Start Streamlit (foreground - this window)
    streamlit run app.py --server.port 8501
fi
