# Implementation Plan

- [x] 1. Create core data models and job manager





  - [x] 1.1 Create job status models in `services/crawler/models.py`


    - Define CrawlJob dataclass with all status fields
    - Define CrawlRequest and CrawlResponse Pydantic models
    - Define JobStatusResponse model
    - _Requirements: 2.1, 2.2, 4.1_
  - [x] 1.2 Write property test for job creation uniqueness


    - **Property 1: Job Creation Returns Unique IDs**
    - **Validates: Requirements 1.2, 4.1**
  - [x] 1.3 Create job manager in `services/crawler/job_manager.py`


    - Implement create_job() with UUID generation
    - Implement get_job_status() for status retrieval
    - Implement list_jobs() for job listing
    - Implement cancel_job() for pending job cancellation
    - _Requirements: 1.2, 4.2, 4.3, 4.4_
  - [x] 1.4 Write property test for job listing


    - **Property 4: Job Listing Contains All Jobs**
    - **Validates: Requirements 4.3**

- [x] 2. Create FastAPI service





  - [x] 2.1 Create API endpoints in `services/crawler/api.py`


    - POST /crawl endpoint for starting jobs
    - GET /status/{job_id} endpoint for status
    - GET /jobs endpoint for listing
    - DELETE /jobs/{job_id} endpoint for cancellation
    - GET /health endpoint for health check
    - _Requirements: 4.1, 4.2, 4.3, 4.4_
  - [x] 2.2 Write property test for status endpoint


    - **Property 2: Status Endpoint Returns Complete Data**
    - **Validates: Requirements 2.1, 2.2, 4.2**
  - [x] 2.3 Integrate job manager with existing browser crawler


    - Connect job processing to SyncBrowserCrawler
    - Update job status during crawl progress
    - Handle crawler errors gracefully
    - _Requirements: 3.1, 3.2, 3.3, 5.1_
  - [x] 2.4 Write property test for job completion


    - **Property 3: Job Completion Updates Status**
    - **Validates: Requirements 2.3, 5.2**

- [x] 3. Checkpoint - Ensure API tests pass









  - Ensure all tests pass, ask the user if questions arise.

- [x] 4. Create background job processor





  - [x] 4.1 Implement background worker in job manager


    - Process jobs from queue sequentially
    - Update job status to running when started
    - Update job status to completed/failed when done
    - _Requirements: 3.2, 3.3_
  - [x] 4.2 Write property test for job processing resilience


    - **Property 5: Job Processing Resilience**
    - **Validates: Requirements 3.2, 3.3**
  - [x] 4.3 Create service entry point `services/crawler/run_service.py`


    - Initialize FastAPI app with uvicorn
    - Start background job processor thread
    - Handle graceful shutdown
    - _Requirements: 3.1, 3.4_

- [x] 5. Create Streamlit client





  - [x] 5.1 Create client library in `services/crawler/client.py`


    - Implement start_crawl() method
    - Implement get_status() method
    - Implement list_jobs() method
    - Implement cancel_job() method
    - Add connection error handling
    - _Requirements: 1.1, 2.2_
  - [x] 5.2 Update Streamlit app to use client


    - Replace direct crawler calls with client calls
    - Add polling for job status updates
    - Display progress in UI
    - _Requirements: 1.1, 2.1, 2.2_

- [x] 6. Checkpoint - Ensure integration works





  - Ensure all tests pass, ask the user if questions arise.

- [x] 7. Create startup scripts





  - [x] 7.1 Create batch script for Windows `start-crawler-service.bat`


    - Start crawler service on port 8001
    - _Requirements: 3.1_
  - [x] 7.2 Create shell script for Linux/Mac `start-crawler-service.sh`


    - Start crawler service on port 8001
    - _Requirements: 3.1_
  - [x] 7.3 Update documentation




    - Add instructions for running crawler service
    - Document API endpoints
    - _Requirements: 4.1, 4.2, 4.3, 4.4_

- [x] 8. Final Checkpoint - Ensure all tests pass





  - Ensure all tests pass, ask the user if questions arise.
