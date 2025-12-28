# Requirements Document

## Introduction

This feature completes the integration of the crawler service with the Streamlit UI. The crawler service is now a standalone FastAPI application, and the UI needs to be updated to fully leverage the service architecture, including proper service status display, job management, and seamless fallback handling.

## Glossary

- **Crawler Service**: The standalone FastAPI application that runs browser crawling independently
- **Crawler Client**: Python client library for communicating with the crawler service
- **Service Mode**: Execution mode where crawling is done via the crawler service API
- **Direct Mode**: Legacy execution mode where crawling is done directly in the Streamlit process
- **Job Dashboard**: UI component showing all crawler jobs and their statuses

## Requirements

### Requirement 1

**User Story:** As a user, I want to see the crawler service status prominently, so that I know if the service is running before starting a crawl.

#### Acceptance Criteria

1. WHEN the crawler page loads THEN the system SHALL display a service status indicator showing whether the crawler service is running
2. WHEN the crawler service is not running THEN the system SHALL display clear instructions on how to start it
3. WHEN the service status changes THEN the system SHALL update the indicator without requiring a page refresh

### Requirement 2

**User Story:** As a user, I want to view and manage all crawler jobs, so that I can monitor progress and cancel pending jobs.

#### Acceptance Criteria

1. WHEN viewing the crawler page THEN the system SHALL display a job dashboard showing all jobs with their statuses
2. WHEN a job is pending THEN the system SHALL provide a cancel button for that job
3. WHEN viewing job details THEN the system SHALL show pages crawled, pages saved, current URL, and progress percentage
4. WHEN a job completes or fails THEN the system SHALL update the dashboard automatically

### Requirement 3

**User Story:** As a user, I want the UI to automatically use the crawler service when available, so that browser crawling works reliably.

#### Acceptance Criteria

1. WHEN browser mode is selected and service is available THEN the system SHALL use service mode automatically
2. WHEN browser mode is selected and service is unavailable THEN the system SHALL display a warning and disable the start button
3. WHEN simple mode is selected THEN the system SHALL allow both service and direct modes

### Requirement 4

**User Story:** As a user, I want real-time progress updates during crawling, so that I can see what's happening.

#### Acceptance Criteria

1. WHEN a crawl job is running THEN the system SHALL poll for status updates every 2 seconds
2. WHEN status updates are received THEN the system SHALL display current URL, pages crawled, and progress bar
3. WHEN multiple jobs are running THEN the system SHALL show progress for each job

### Requirement 5

**User Story:** As a developer, I want the crawler configuration to be properly passed to the service, so that job settings are respected.

#### Acceptance Criteria

1. WHEN starting a crawl via service THEN the system SHALL pass max_pages, max_depth, and seed_urls from the UI configuration
2. WHEN the service processes a job THEN the system SHALL use the job-specific settings instead of defaults
3. WHEN querying job status THEN the system SHALL return the configured settings for that job

