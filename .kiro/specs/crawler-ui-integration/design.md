# Design Document: Crawler UI Integration

## Overview

This design completes the integration between the Streamlit UI and the standalone crawler service. The UI will display service status, provide a job dashboard for monitoring and management, and automatically select the appropriate execution mode based on service availability.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Streamlit UI                                 │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ Service     │  │ Config Tab  │  │ Run Tab                 │  │
│  │ Status      │  │             │  │ - Mode Selection        │  │
│  │ Indicator   │  │             │  │ - Start/Cancel Controls │  │
│  └──────┬──────┘  └─────────────┘  └───────────┬─────────────┘  │
│         │                                       │                │
│  ┌──────┴──────────────────────────────────────┴─────────────┐  │
│  │                    Job Dashboard                           │  │
│  │  - Job List with Status                                    │  │
│  │  - Progress Indicators                                     │  │
│  │  - Cancel Buttons for Pending Jobs                         │  │
│  └────────────────────────────┬──────────────────────────────┘  │
└───────────────────────────────┼──────────────────────────────────┘
                                │
                                │ HTTP/REST (CrawlerClient)
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Crawler Service (FastAPI)                      │
│  - POST /crawl                                                   │
│  - GET /status/{job_id}                                          │
│  - GET /jobs                                                     │
│  - DELETE /jobs/{job_id}                                         │
│  - GET /health                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## Components and Interfaces

### 1. Service Status Component

**File:** `services/crawler/components/service_status.py`

```python
class ServiceStatus:
    @staticmethod
    def render() -> bool:
        """Render service status indicator, return True if service is available"""
    
    @staticmethod
    def check_service() -> dict:
        """Check service health and return status info"""
```

### 2. Job Dashboard Component

**File:** `services/crawler/components/job_dashboard.py`

```python
class JobDashboard:
    @staticmethod
    def render():
        """Render job dashboard with all jobs and controls"""
    
    @staticmethod
    def render_job_card(job: JobStatus):
        """Render a single job card with status and controls"""
    
    @staticmethod
    def cancel_job(job_id: str) -> bool:
        """Cancel a pending job"""
```

### 3. Updated Run Tab

**File:** `services/crawler/components/run_tab.py` (update existing)

- Add automatic service mode selection for browser crawling
- Integrate with job dashboard for progress display
- Add service availability check before starting

### 4. Updated Crawler Page

**File:** `pages/1_🕷️_Crawler.py` (update existing)

- Add service status indicator at top
- Add job dashboard tab
- Integrate components

## Data Models

### JobStatusResponse (existing, add fields)

```python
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
    # New fields
    max_pages: int  # Job-specific max pages setting
    max_depth: int  # Job-specific max depth setting
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Service Status Accuracy
*For any* service state (running or not), the status check function SHALL return the correct availability status.
**Validates: Requirements 1.1**

### Property 2: Job Dashboard Completeness
*For any* set of N jobs created, the job dashboard SHALL display all N jobs with their current statuses.
**Validates: Requirements 2.1**

### Property 3: Mode Selection Logic
*For any* combination of crawler mode (browser/simple) and service availability, the system SHALL select the correct execution mode according to the rules: browser+available=service, browser+unavailable=disabled, simple=user choice.
**Validates: Requirements 3.1, 3.2, 3.3**

### Property 4: Configuration Passthrough
*For any* crawl request with custom max_pages and max_depth settings, the created job SHALL have those exact settings stored and used during processing.
**Validates: Requirements 5.1, 5.2**

### Property 5: Job Settings in Status
*For any* job created with specific settings, querying the job status SHALL return those settings.
**Validates: Requirements 5.3**

## Error Handling

| Error Type | Handling Strategy |
|------------|-------------------|
| Service unavailable | Show warning, disable browser mode start button |
| Connection timeout | Retry with exponential backoff, show error after 3 attempts |
| Job not found | Show error message, refresh job list |
| Cancel failed | Show reason (job not pending), refresh status |

## Testing Strategy

### Unit Tests
- Test service status check function
- Test mode selection logic
- Test job dashboard rendering with mock data

### Property-Based Tests
- Use Hypothesis library for Python
- Each property test runs minimum 100 iterations
- Tests tagged with property reference comments

### Integration Tests
- Test full flow: start job via UI → poll status → job completes
- Test cancel flow: start job → cancel while pending
- Test error handling: service unavailable scenarios

