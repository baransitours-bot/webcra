# Requirements Document

## Introduction

This feature separates the browser crawler from the Streamlit application into a standalone service. The crawler will run as an independent process/service that communicates with the main application via REST API. This solves the fundamental incompatibility between Streamlit's event loop and Playwright's async browser automation.

## Glossary

- **Crawler Service**: A standalone Python process that runs the browser crawler independently of Streamlit
- **Crawler API**: REST endpoints exposed by the crawler service for job management
- **Crawl Job**: A unit of work representing a request to crawl a specific country's immigration website
- **Job Queue**: A mechanism to queue and process crawl requests sequentially
- **Streamlit App**: The existing web UI that will become a client of the crawler service

## Requirements

### Requirement 1

**User Story:** As a user, I want to start crawl jobs from the Streamlit UI, so that I can initiate crawling without technical knowledge.

#### Acceptance Criteria

1. WHEN a user clicks the crawl button in Streamlit THEN the system SHALL send a crawl request to the crawler service API
2. WHEN the crawler service receives a crawl request THEN the system SHALL queue the job and return a job ID
3. WHEN a crawl job is queued THEN the system SHALL provide the job ID to the Streamlit app for status tracking

### Requirement 2

**User Story:** As a user, I want to see real-time crawl progress, so that I can monitor the crawling status.

#### Acceptance Criteria

1. WHEN a crawl job is running THEN the system SHALL expose a status endpoint with current progress
2. WHEN the Streamlit app polls the status endpoint THEN the system SHALL return pages crawled, pages saved, and current URL
3. WHEN a crawl job completes THEN the system SHALL update the job status to completed with final statistics

### Requirement 3

**User Story:** As a system administrator, I want the crawler to run as a standalone service, so that it operates independently of the Streamlit event loop.

#### Acceptance Criteria

1. WHEN the crawler service starts THEN the system SHALL initialize Playwright in its own process
2. WHEN the crawler service runs THEN the system SHALL process jobs from the queue sequentially
3. WHEN the crawler service encounters an error THEN the system SHALL log the error and continue processing other jobs
4. WHEN the crawler service stops THEN the system SHALL gracefully shutdown browser resources

### Requirement 4

**User Story:** As a developer, I want a simple API interface, so that I can easily integrate the crawler with other systems.

#### Acceptance Criteria

1. WHEN a client sends POST /crawl THEN the system SHALL accept country name and seed URLs as parameters
2. WHEN a client sends GET /status/{job_id} THEN the system SHALL return the current job status
3. WHEN a client sends GET /jobs THEN the system SHALL return a list of all jobs with their statuses
4. WHEN a client sends DELETE /jobs/{job_id} THEN the system SHALL cancel a pending job if not yet started

### Requirement 5

**User Story:** As a user, I want crawl results saved to the database, so that I can query them later.

#### Acceptance Criteria

1. WHEN a page is successfully crawled THEN the system SHALL save it to the SQLite database immediately
2. WHEN a crawl job completes THEN the system SHALL update the job record with final statistics
3. WHEN querying crawl results THEN the system SHALL return data from the shared database
