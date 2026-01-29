# Crawler Service Documentation

The Crawler Service is a standalone FastAPI application that runs the browser crawler independently of the Streamlit UI. This separation solves event loop conflicts between Streamlit and Playwright's async browser automation.

## Architecture

```
┌─────────────────────┐     HTTP/REST      ┌─────────────────────┐
│   Streamlit App     │◄──────────────────►│  Crawler Service    │
│   (UI Client)       │                    │  (FastAPI + Uvicorn)│
└─────────────────────┘                    └──────────┬──────────┘
         │                                            │
         │                                            │
         ▼                                            ▼
┌─────────────────────┐                    ┌─────────────────────┐
│   SQLite Database   │◄───────────────────│  Browser Crawler    │
│   (Shared Storage)  │                    │  (Playwright)       │
└─────────────────────┘                    └─────────────────────┘
```

## Running the Crawler Service

### Quick Start

**Windows:**
```batch
start-crawler-service.bat
```

**Linux/Mac:**
```bash
./start-crawler-service.sh
```

### Manual Start

```bash
# Default settings (localhost:8001)
python -m services.crawler.run_service

# Custom host and port
python -m services.crawler.run_service --host 0.0.0.0 --port 8001

# Development mode with auto-reload
python -m services.crawler.run_service --reload

# With custom log level
python -m services.crawler.run_service --log-level debug
```

### Command Line Options

| Option | Default | Description |
|--------|---------|-------------|
| `--host` | `127.0.0.1` | Host address to bind to |
| `--port` | `8001` | Port to listen on |
| `--reload` | `false` | Enable auto-reload for development |
| `--workers` | `1` | Number of worker processes (use 1 for Playwright) |
| `--log-level` | `info` | Logging level (debug, info, warning, error, critical) |

## API Endpoints

Base URL: `http://localhost:8001`

### Health Check

Check if the service is running.

```
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "crawler",
  "jobs_total": 5,
  "jobs_pending": 2
}
```

### Start a Crawl Job

Queue a new crawl job for a country.

```
POST /crawl
Content-Type: application/json
```

**Request Body:**
```json
{
  "country": "Canada",
  "seed_urls": [
    "https://www.canada.ca/en/immigration-refugees-citizenship.html"
  ],
  "max_pages": 50,
  "max_depth": 3
}
```

**Parameters:**
| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `country` | string | Yes | - | Country name for the crawl |
| `seed_urls` | array | Yes | - | List of starting URLs to crawl |
| `max_pages` | integer | No | 50 | Maximum pages to crawl |
| `max_depth` | integer | No | 3 | Maximum link depth to follow |

**Response (202 Accepted):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Crawl job queued for Canada"
}
```

### Get Job Status

Get the current status of a crawl job.

```
GET /status/{job_id}
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "country": "Canada",
  "status": "running",
  "pages_crawled": 15,
  "pages_saved": 12,
  "current_url": "https://www.canada.ca/en/immigration/work-permit.html",
  "progress_percent": 30.0,
  "started_at": "2024-01-15T10:30:00Z",
  "completed_at": null,
  "error": null
}
```

**Status Values:**
| Status | Description |
|--------|-------------|
| `pending` | Job is queued, waiting to start |
| `running` | Job is currently processing |
| `completed` | Job finished successfully |
| `failed` | Job encountered an error |
| `cancelled` | Job was cancelled by user |

### List All Jobs

Get a list of all crawl jobs.

```
GET /jobs
```

**Response:**
```json
[
  {
    "job_id": "550e8400-e29b-41d4-a716-446655440000",
    "country": "Canada",
    "status": "completed",
    "pages_crawled": 50,
    "pages_saved": 45,
    "current_url": null,
    "progress_percent": 100.0,
    "started_at": "2024-01-15T10:30:00Z",
    "completed_at": "2024-01-15T10:45:00Z",
    "error": null
  },
  {
    "job_id": "660e8400-e29b-41d4-a716-446655440001",
    "country": "Australia",
    "status": "pending",
    "pages_crawled": 0,
    "pages_saved": 0,
    "current_url": null,
    "progress_percent": 0.0,
    "started_at": null,
    "completed_at": null,
    "error": null
  }
]
```

### Cancel a Job

Cancel a pending crawl job. Only jobs with `pending` status can be cancelled.

```
DELETE /jobs/{job_id}
```

**Response (Success):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "cancelled",
  "message": "Job cancelled successfully"
}
```

**Response (409 Conflict - Job not pending):**
```json
{
  "detail": "Cannot cancel job 550e8400-e29b-41d4-a716-446655440000: job is not in pending state (current status: running)"
}
```

## Error Responses

All endpoints may return the following error responses:

### 404 Not Found
```json
{
  "detail": "Job not found: invalid-job-id"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Failed to create crawl job: <error message>"
}
```

## Usage Examples

### Using curl

```bash
# Check service health
curl http://localhost:8001/health

# Start a crawl job
curl -X POST http://localhost:8001/crawl \
  -H "Content-Type: application/json" \
  -d '{"country": "Canada", "seed_urls": ["https://www.canada.ca/en/immigration-refugees-citizenship.html"]}'

# Check job status
curl http://localhost:8001/status/550e8400-e29b-41d4-a716-446655440000

# List all jobs
curl http://localhost:8001/jobs

# Cancel a job
curl -X DELETE http://localhost:8001/jobs/550e8400-e29b-41d4-a716-446655440000
```

### Using Python

```python
import requests

BASE_URL = "http://localhost:8001"

# Start a crawl job
response = requests.post(f"{BASE_URL}/crawl", json={
    "country": "Canada",
    "seed_urls": ["https://www.canada.ca/en/immigration-refugees-citizenship.html"],
    "max_pages": 50,
    "max_depth": 3
})
job_id = response.json()["job_id"]
print(f"Job started: {job_id}")

# Poll for status
import time
while True:
    status = requests.get(f"{BASE_URL}/status/{job_id}").json()
    print(f"Status: {status['status']}, Pages: {status['pages_crawled']}")
    
    if status["status"] in ["completed", "failed", "cancelled"]:
        break
    time.sleep(5)
```

### Using the Client Library

The project includes a client library for easy integration:

```python
from services.crawler.client import CrawlerClient

# Create client
client = CrawlerClient(base_url="http://localhost:8001")

# Start a crawl
job_id = client.start_crawl(
    country="Canada",
    seed_urls=["https://www.canada.ca/en/immigration-refugees-citizenship.html"]
)

# Get status
status = client.get_status(job_id)
print(f"Progress: {status.progress_percent}%")

# List all jobs
jobs = client.list_jobs()

# Cancel a job
client.cancel_job(job_id)
```

## Integration with Streamlit UI

The Streamlit UI automatically uses the crawler service when available. To use the crawler from the UI:

1. Start the crawler service (see "Running the Crawler Service" above)
2. Launch the Streamlit app: `streamlit run app.py`
3. Navigate to the Crawler page
4. Enter country and URLs, then click "Start Crawl"

The UI will poll the service for status updates and display progress in real-time.

## Troubleshooting

### Service won't start

**Check if port is in use:**
```bash
# Windows
netstat -ano | findstr :8001

# Linux/Mac
lsof -i :8001
```

**Try a different port:**
```bash
python -m services.crawler.run_service --port 8002
```

### Jobs stuck in pending

The service processes jobs sequentially. If a job is stuck:

1. Check the logs for errors
2. Restart the service to clear the queue
3. Check if Playwright/browser is installed correctly

### Browser errors

Ensure Playwright browsers are installed:
```bash
playwright install chromium
```

### Connection refused

Make sure the service is running and accessible:
```bash
curl http://localhost:8001/health
```

If using Docker or remote server, ensure the host is set to `0.0.0.0`:
```bash
python -m services.crawler.run_service --host 0.0.0.0
```
