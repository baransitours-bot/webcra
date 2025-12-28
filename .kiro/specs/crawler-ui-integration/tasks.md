# Implementation Plan

- [x] 1. Update data models to include job settings in status







  - [x] 1.1 Add max_pages and max_depth fields to JobStatusResponse

    - Update `services/crawler/models.py` to include new fields
    - Update `from_crawl_job` method to populate new fields
    - _Requirements: 5.3_

  - [x] 1.2 Write property test for job settings in status


    - **Property 5: Job Settings in Status**
    - **Validates: Requirements 5.3**

- [x] 2. Create service status component






  - [x] 2.1 Create `services/crawler/components/service_status.py`


    - Implement `check_service()` function using CrawlerClient
    - Implement `render()` function with status indicator
    - Show start instructions when service is unavailable
    - _Requirements: 1.1, 1.2_

  - [x] 2.2 Write property test for service status accuracy


    - **Property 1: Service Status Accuracy**
    - **Validates: Requirements 1.1**

- [x] 3. Create job dashboard component






  - [x] 3.1 Create `services/crawler/components/job_dashboard.py`


    - Implement `render()` function to display all jobs
    - Implement `render_job_card()` for individual job display
    - Show progress bar, pages crawled/saved, current URL
    - Add cancel button for pending jobs
    - _Requirements: 2.1, 2.2, 2.3_

  - [x] 3.2 Write property test for job dashboard completeness


    - **Property 2: Job Dashboard Completeness**
    - **Validates: Requirements 2.1**


- [x] 4. Update run tab with mode selection logic






  - [x] 4.1 Update `services/crawler/components/run_tab.py`











    - Add automatic service mode for browser crawling
    - Disable start button when browser mode + service unavailable
    - Allow user choice for simple mode
    - _Requirements: 3.1, 3.2, 3.3_

  - [x] 4.2 Write property test for mode selection logic


    - **Property 3: Mode Selection Logic**
    - **Validates: Requirements 3.1, 3.2, 3.3**



- [x] 5. Checkpoint - Ensure all tests pass



  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Update crawler page to integrate components





  - [x] 6.1 Update `pages/1_🕷️_Crawler.py`


    - Add service status indicator at top of page
    - Add job dashboard as new tab
    - Wire up components together
    - _Requirements: 1.1, 2.1, 4.2_

  - [x] 6.2 Update component exports in `services/crawler/components/__init__.py`


    - Export ServiceStatus and JobDashboard
    - _Requirements: 1.1, 2.1_

- [x] 7. Add real-time polling for job progress






  - [x] 7.1 Implement auto-refresh for job dashboard


    - Add polling mechanism with 2-second interval
    - Update job statuses automatically
    - Stop polling when all jobs are finished
    - _Requirements: 4.1, 4.2, 4.3_

- [ ] 8. Final Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

