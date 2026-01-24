#!/bin/bash
# Launch Crawler Service API
# For Linux/Mac
# Requirements: 3.1 - Initialize Playwright in its own process

echo "🕷️  Starting Crawler Service API..."
echo ""

# Check if uvicorn is installed
if ! python -c "import uvicorn" 2>/dev/null; then
    echo "⚠️  Uvicorn not installed. Installing..."
    pip install uvicorn
fi

# Check if fastapi is installed
if ! python -c "import fastapi" 2>/dev/null; then
    echo "⚠️  FastAPI not installed. Installing..."
    pip install fastapi
fi

echo "✅ Launching Crawler Service on http://localhost:8001"
echo "📡 API Endpoints:"
echo "   POST /crawl          - Start a new crawl job"
echo "   GET  /status/{id}    - Get job status"
echo "   GET  /jobs           - List all jobs"
echo "   DELETE /jobs/{id}    - Cancel a pending job"
echo "   GET  /health         - Health check"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Launch the crawler service on port 8001
python -m services.crawler.run_service --host 127.0.0.1 --port 8001
