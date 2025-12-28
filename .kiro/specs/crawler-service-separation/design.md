# Design Document: Crawler Service Separation

## Overview

This design separates the browser crawler into a standalone FastAPI service that runs independently of Streamlit. The service exposes REST endpoints for job management and runs Playwright in its own process, avoiding event loop conflicts.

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

## Components and Interfaces

### 1. Crawler Service (FastAPI Application)

**File:** `services/crawler/api.py`

```python
# REST API Endpoints
POST /crawl          # Start a new crawl job
GET  /status/{id}    # Get job status
GET  /jobs           # List all jobs
DELETE /jobs/{id}    # Cancel a pending job
GET  /health         # Health check
```

### 2. Job Manager

**File:** `services/crawler/job_manager.py`

Manages the job queue and coordinates crawl execution.

```python
class JobManager:
    def create_job(country: str, seed_urls: List[str]) -> str
    def get_job_status(job_id: str) -> JobStatus
    def list_jobs() -> List[JobStatus]
    def cancel_job(job_id: str) -> bool
    def process_jobs() -> None  # Background worker
```

### 3. Job Status Model

**File:** `services/crawler/models.py`

```python
class JobStatus:
    job_id: str
    country: str
    status: str  # pending, running, completed, failed, cancelled
    pages_crawled: int
    pages_saved: int
    current_url: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error: Optional[str]
```

### 4. Streamlit Client

**File:** `services/crawler/client.py`

Client library for Streamlit to communicate with the crawler service.

```python
class CrawlerClient:
    def __init__(self, base_url: str = "http://localhost:8001")
    def start_crawl(country: str, seed_urls: List[str]) -> str
    def get_status(job_id: str) -> JobStatus
    def list_jobs() -> List[JobStatus]
    def cancel_job(job_id: str) -> bool
```

## Data Models

### CrawlJob (In-Memory)

```python
@dataclass
class CrawlJob:
    job_id: str
    country: str
    seed_urls: List[str]
    status: str
    pages_crawled: int = 0
    pages_saved: int = 0
    current_url: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
```

### API Request/Response Models

```python
class CrawlRequest(BaseModel):
    country: str
    seed_urls: List[str]
    max_pages: int = 50
    max_depth: int = 3

class CrawlResponse(BaseModel):
    job_id: str
    status: str
    message: str

class JobStatusResponse(BaseModel):
    job_id: str
    country: str
    status: str
    pages_crawled: int
    pages_saved: int
    current_url: Optional[str]
    progress_percent: float
    started_at: Optional[str]
    completed_at: Optional[str]
    error: Optional[str]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Job Creation Returns Unique IDs
*For any* valid crawl request with country name and seed URLs, the API SHALL return a unique job ID that can be used for status tracking.
**Validates: Requirements 1.2, 4.1**

### Property 2: Status Endpoint Returns Complete Data
*For any* created job, querying the status endpoint SHALL return all required fields: job_id, country, status, pages_crawled, pages_saved, and current_url.
**Validates: Requirements 2.1, 2.2, 4.2**

### Property 3: Job Completion Updates Status
*For any* crawl job that finishes processing, the job status SHALL be updated to completed (or failed) with final statistics including pages_crawled and pages_saved.
**Validates: Requirements 2.3, 5.2**

### Property 4: Job Listing Contains All Jobs
*For any* N jobs created, the GET /jobs endpoint SHALL return a list containing all N jobs with their current statuses.
**Validates: Requirements 4.3**

### Property 5: Job Processing Resilience
*For any* sequence of jobs where some may fail, the service SHALL continue processing subsequent jobs and mark failed jobs appropriately.
**Validates: Requirements 3.2, 3.3**

### Property 6: Database Persistence Round-Trip
*For any* successfully crawled page, querying the database after the crawl SHALL return that page's data unchanged.
**Validates: Requirements 5.1, 5.3**

## Error Handling

| Error Type | Handling Strategy |
|------------|-------------------|
| Service unavailable | Client retries with exponential backoff |
| Job not found | Return 404 with descriptive message |
| Browser crash | Mark job as failed, log error, continue with next job |
| Network timeout | Retry page, skip after max retries |
| Invalid request | Return 400 with validation errors |

## Testing Strategy

### Unit Tests
- Test job creation and ID generation
- Test status transitions
- Test API request/response serialization

### Property-Based Tests
- Use Hypothesis library for Python
- Each property test runs minimum 100 iterations
- Tests tagged with property reference comments

### Integration Tests
- Test full crawl workflow end-to-end
- Test service startup and shutdown
- Test concurrent job submissions
