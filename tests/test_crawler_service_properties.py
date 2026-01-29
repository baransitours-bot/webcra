"""
Property-Based Tests for Crawler Service Separation

Uses Hypothesis to verify correctness properties defined in the design document.
These tests validate that the crawler service job management behaves correctly
across a wide range of inputs.

**Feature: crawler-service-separation**
"""

import os
import sys

import pytest
from hypothesis import given, settings, strategies as st, assume
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath('.'))

from services.crawler.job_manager import JobManager
from services.crawler.models import CrawlJob, JobStatus, CrawlRequest, JobStatusResponse
from services.crawler.api import app, set_job_manager, get_job_manager


# Strategies for generating test data
country_strategy = st.text(
    alphabet=st.sampled_from('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz '),
    min_size=1,
    max_size=50
).filter(lambda s: s.strip())

url_strategy = st.text(
    alphabet=st.sampled_from('abcdefghijklmnopqrstuvwxyz0123456789-_/'),
    min_size=1,
    max_size=30
).map(lambda s: f"http://example.com/{s}")

url_list_strategy = st.lists(url_strategy, min_size=1, max_size=10)

max_pages_strategy = st.integers(min_value=1, max_value=500)
max_depth_strategy = st.integers(min_value=1, max_value=10)


class TestJobCreationUniqueness:
    """
    **Feature: crawler-service-separation, Property 1: Job Creation Returns Unique IDs**
    **Validates: Requirements 1.2, 4.1**
    
    Property: For any valid crawl request with country name and seed URLs, 
    the API SHALL return a unique job ID that can be used for status tracking.
    """

    @given(
        country=country_strategy,
        seed_urls=url_list_strategy,
        max_pages=max_pages_strategy,
        max_depth=max_depth_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_job_creation_returns_unique_id(
        self, country: str, seed_urls: list, max_pages: int, max_depth: int
    ):
        """
        **Feature: crawler-service-separation, Property 1: Job Creation Returns Unique IDs**
        **Validates: Requirements 1.2, 4.1**
        
        Property: For any valid crawl request, create_job() returns a unique,
        non-empty job ID string.
        """
        country = country.strip()
        assume(len(country) > 0)
        assume(len(seed_urls) > 0)
        
        manager = JobManager()
        
        job_id = manager.create_job(
            country=country,
            seed_urls=seed_urls,
            max_pages=max_pages,
            max_depth=max_depth
        )
        
        # Job ID should be non-empty string
        assert job_id is not None, "Job ID should not be None"
        assert isinstance(job_id, str), "Job ID should be a string"
        assert len(job_id) > 0, "Job ID should not be empty"
        
        # Job should be retrievable by ID
        status = manager.get_job_status(job_id)
        assert status is not None, "Job should be retrievable by ID"
        assert status.job_id == job_id, "Retrieved job ID should match"

    @given(job_count=st.integers(min_value=2, max_value=50))
    @settings(max_examples=100, deadline=None)
    def test_multiple_jobs_have_unique_ids(self, job_count: int):
        """
        **Feature: crawler-service-separation, Property 1: Job Creation Returns Unique IDs**
        **Validates: Requirements 1.2, 4.1**
        
        Property: For any N jobs created, all N job IDs should be unique.
        """
        manager = JobManager()
        job_ids = set()
        
        for i in range(job_count):
            job_id = manager.create_job(
                country=f"Country{i}",
                seed_urls=[f"http://example.com/page{i}"],
                max_pages=50,
                max_depth=3
            )
            job_ids.add(job_id)
        
        # All job IDs should be unique
        assert len(job_ids) == job_count, \
            f"Expected {job_count} unique job IDs, got {len(job_ids)}"

    @given(
        country=country_strategy,
        seed_urls=url_list_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_same_request_creates_different_jobs(
        self, country: str, seed_urls: list
    ):
        """
        **Feature: crawler-service-separation, Property 1: Job Creation Returns Unique IDs**
        **Validates: Requirements 1.2, 4.1**
        
        Property: Even with identical request parameters, each call to create_job()
        should return a different unique ID.
        """
        country = country.strip()
        assume(len(country) > 0)
        assume(len(seed_urls) > 0)
        
        manager = JobManager()
        
        # Create two jobs with identical parameters
        job_id_1 = manager.create_job(country=country, seed_urls=seed_urls)
        job_id_2 = manager.create_job(country=country, seed_urls=seed_urls)
        
        # IDs should be different
        assert job_id_1 != job_id_2, \
            "Identical requests should still create jobs with different IDs"
        
        # Both jobs should be retrievable
        status_1 = manager.get_job_status(job_id_1)
        status_2 = manager.get_job_status(job_id_2)
        
        assert status_1 is not None, "First job should be retrievable"
        assert status_2 is not None, "Second job should be retrievable"


class TestJobListing:
    """
    **Feature: crawler-service-separation, Property 4: Job Listing Contains All Jobs**
    **Validates: Requirements 4.3**
    
    Property: For any N jobs created, the GET /jobs endpoint SHALL return 
    a list containing all N jobs with their current statuses.
    """

    @given(job_count=st.integers(min_value=0, max_value=50))
    @settings(max_examples=100, deadline=None)
    def test_list_jobs_contains_all_created_jobs(self, job_count: int):
        """
        **Feature: crawler-service-separation, Property 4: Job Listing Contains All Jobs**
        **Validates: Requirements 4.3**
        
        Property: For any N jobs created, list_jobs() returns exactly N jobs.
        """
        manager = JobManager()
        created_job_ids = set()
        
        for i in range(job_count):
            job_id = manager.create_job(
                country=f"Country{i}",
                seed_urls=[f"http://example.com/page{i}"]
            )
            created_job_ids.add(job_id)
        
        # List all jobs
        jobs = manager.list_jobs()
        
        # Should have exactly job_count jobs
        assert len(jobs) == job_count, \
            f"Expected {job_count} jobs, got {len(jobs)}"
        
        # All created job IDs should be in the list
        listed_job_ids = {job.job_id for job in jobs}
        assert created_job_ids == listed_job_ids, \
            "Listed jobs should contain all created job IDs"

    @given(
        countries=st.lists(country_strategy, min_size=1, max_size=20)
    )
    @settings(max_examples=100, deadline=None)
    def test_list_jobs_returns_correct_country_info(self, countries: list):
        """
        **Feature: crawler-service-separation, Property 4: Job Listing Contains All Jobs**
        **Validates: Requirements 4.3**
        
        Property: For any jobs created with specific countries, list_jobs()
        returns jobs with matching country information.
        """
        # Filter and clean countries
        countries = [c.strip() for c in countries if c.strip()]
        assume(len(countries) > 0)
        
        manager = JobManager()
        job_country_map = {}
        
        for country in countries:
            job_id = manager.create_job(
                country=country,
                seed_urls=["http://example.com/test"]
            )
            job_country_map[job_id] = country
        
        # List all jobs
        jobs = manager.list_jobs()
        
        # Verify each job has correct country
        for job in jobs:
            expected_country = job_country_map.get(job.job_id)
            assert job.country == expected_country, \
                f"Job {job.job_id} should have country '{expected_country}', got '{job.country}'"

    @given(job_count=st.integers(min_value=1, max_value=30))
    @settings(max_examples=100, deadline=None)
    def test_list_jobs_returns_status_response_objects(self, job_count: int):
        """
        **Feature: crawler-service-separation, Property 4: Job Listing Contains All Jobs**
        **Validates: Requirements 4.3**
        
        Property: list_jobs() returns JobStatusResponse objects with all required fields.
        """
        manager = JobManager()
        
        for i in range(job_count):
            manager.create_job(
                country=f"Country{i}",
                seed_urls=[f"http://example.com/page{i}"]
            )
        
        jobs = manager.list_jobs()
        
        for job in jobs:
            # Verify it's a JobStatusResponse
            assert isinstance(job, JobStatusResponse), \
                "list_jobs() should return JobStatusResponse objects"
            
            # Verify required fields are present
            assert job.job_id is not None, "job_id should not be None"
            assert job.country is not None, "country should not be None"
            assert job.status is not None, "status should not be None"
            assert job.pages_crawled is not None, "pages_crawled should not be None"
            assert job.pages_saved is not None, "pages_saved should not be None"
            assert job.progress_percent is not None, "progress_percent should not be None"


class TestStatusEndpointReturnsCompleteData:
    """
    **Feature: crawler-service-separation, Property 2: Status Endpoint Returns Complete Data**
    **Validates: Requirements 2.1, 2.2, 4.2**
    
    Property: For any created job, querying the status endpoint SHALL return all 
    required fields: job_id, country, status, pages_crawled, pages_saved, and current_url.
    """

    @pytest.fixture(autouse=True)
    def setup_client(self):
        """Set up a fresh job manager and test client for each test."""
        self.manager = JobManager()
        set_job_manager(self.manager)
        self.client = TestClient(app)

    @given(
        country=country_strategy,
        seed_urls=url_list_strategy,
        max_pages=max_pages_strategy,
        max_depth=max_depth_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_status_endpoint_returns_all_required_fields(
        self, country: str, seed_urls: list, max_pages: int, max_depth: int
    ):
        """
        **Feature: crawler-service-separation, Property 2: Status Endpoint Returns Complete Data**
        **Validates: Requirements 2.1, 2.2, 4.2**
        
        Property: For any created job, GET /status/{job_id} returns all required fields.
        """
        country = country.strip()
        assume(len(country) > 0)
        assume(len(seed_urls) > 0)
        
        # Create job via API
        response = self.client.post("/crawl", json={
            "country": country,
            "seed_urls": seed_urls,
            "max_pages": max_pages,
            "max_depth": max_depth
        })
        
        assert response.status_code == 202, f"Expected 202, got {response.status_code}"
        job_id = response.json()["job_id"]
        
        # Query status endpoint
        status_response = self.client.get(f"/status/{job_id}")
        
        assert status_response.status_code == 200, f"Expected 200, got {status_response.status_code}"
        
        data = status_response.json()
        
        # Verify all required fields are present
        required_fields = [
            "job_id", "country", "status", "pages_crawled", 
            "pages_saved", "current_url", "progress_percent"
        ]
        
        for field in required_fields:
            assert field in data, f"Required field '{field}' missing from status response"
        
        # Verify field values match what was submitted
        assert data["job_id"] == job_id, "job_id should match"
        assert data["country"] == country, "country should match"
        assert data["status"] == "pending", "Initial status should be pending"
        assert data["pages_crawled"] == 0, "Initial pages_crawled should be 0"
        assert data["pages_saved"] == 0, "Initial pages_saved should be 0"

    @given(job_count=st.integers(min_value=1, max_value=20))
    @settings(max_examples=100, deadline=None)
    def test_status_endpoint_returns_correct_job_data(self, job_count: int):
        """
        **Feature: crawler-service-separation, Property 2: Status Endpoint Returns Complete Data**
        **Validates: Requirements 2.1, 2.2, 4.2**
        
        Property: For any N jobs created, each status query returns the correct job's data.
        """
        job_data = {}
        
        # Create multiple jobs
        for i in range(job_count):
            country = f"Country{i}"
            seed_urls = [f"http://example.com/page{i}"]
            
            response = self.client.post("/crawl", json={
                "country": country,
                "seed_urls": seed_urls
            })
            
            assert response.status_code == 202
            job_id = response.json()["job_id"]
            job_data[job_id] = {"country": country, "seed_urls": seed_urls}
        
        # Verify each job's status returns correct data
        for job_id, expected in job_data.items():
            status_response = self.client.get(f"/status/{job_id}")
            
            assert status_response.status_code == 200
            data = status_response.json()
            
            assert data["job_id"] == job_id, f"job_id mismatch for {job_id}"
            assert data["country"] == expected["country"], f"country mismatch for {job_id}"

    def test_status_endpoint_returns_404_for_nonexistent_job(self):
        """
        **Feature: crawler-service-separation, Property 2: Status Endpoint Returns Complete Data**
        **Validates: Requirements 4.2**
        
        Property: Querying status for a non-existent job returns 404.
        """
        response = self.client.get("/status/nonexistent-job-id")
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        assert "not found" in response.json()["detail"].lower()


class TestJobCompletionUpdatesStatus:
    """
    **Feature: crawler-service-separation, Property 3: Job Completion Updates Status**
    **Validates: Requirements 2.3, 5.2**
    
    Property: For any crawl job that finishes processing, the job status SHALL be 
    updated to completed (or failed) with final statistics including pages_crawled 
    and pages_saved.
    """

    @given(
        country=country_strategy,
        seed_urls=url_list_strategy,
        pages_crawled=st.integers(min_value=0, max_value=100),
        pages_saved=st.integers(min_value=0, max_value=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_job_completion_updates_status_to_completed(
        self, country: str, seed_urls: list, pages_crawled: int, pages_saved: int
    ):
        """
        **Feature: crawler-service-separation, Property 3: Job Completion Updates Status**
        **Validates: Requirements 2.3, 5.2**
        
        Property: For any job that completes successfully, status is updated to 
        'completed' with final statistics.
        """
        country = country.strip()
        assume(len(country) > 0)
        assume(len(seed_urls) > 0)
        # pages_saved cannot exceed pages_crawled
        assume(pages_saved <= pages_crawled)
        
        manager = JobManager()
        
        # Create a job
        job_id = manager.create_job(country=country, seed_urls=seed_urls)
        
        # Simulate job starting
        manager.update_job_status(job_id, JobStatus.RUNNING)
        
        # Simulate job completion with final statistics
        manager.update_job_status(
            job_id,
            JobStatus.COMPLETED,
            pages_crawled=pages_crawled,
            pages_saved=pages_saved
        )
        
        # Verify status is updated correctly
        status = manager.get_job_status(job_id)
        
        assert status is not None, "Job should exist"
        assert status.status == "completed", f"Status should be 'completed', got '{status.status}'"
        assert status.pages_crawled == pages_crawled, \
            f"pages_crawled should be {pages_crawled}, got {status.pages_crawled}"
        assert status.pages_saved == pages_saved, \
            f"pages_saved should be {pages_saved}, got {status.pages_saved}"
        assert status.completed_at is not None, "completed_at should be set"

    @given(
        country=country_strategy,
        seed_urls=url_list_strategy,
        error_message=st.text(min_size=1, max_size=100).filter(lambda s: s.strip())
    )
    @settings(max_examples=100, deadline=None)
    def test_job_failure_updates_status_to_failed(
        self, country: str, seed_urls: list, error_message: str
    ):
        """
        **Feature: crawler-service-separation, Property 3: Job Completion Updates Status**
        **Validates: Requirements 2.3, 5.2**
        
        Property: For any job that fails, status is updated to 'failed' with error message.
        """
        country = country.strip()
        assume(len(country) > 0)
        assume(len(seed_urls) > 0)
        
        manager = JobManager()
        
        # Create a job
        job_id = manager.create_job(country=country, seed_urls=seed_urls)
        
        # Simulate job starting
        manager.update_job_status(job_id, JobStatus.RUNNING)
        
        # Simulate job failure
        manager.update_job_status(
            job_id,
            JobStatus.FAILED,
            error=error_message
        )
        
        # Verify status is updated correctly
        status = manager.get_job_status(job_id)
        
        assert status is not None, "Job should exist"
        assert status.status == "failed", f"Status should be 'failed', got '{status.status}'"
        assert status.error == error_message, \
            f"Error message should be '{error_message}', got '{status.error}'"
        assert status.completed_at is not None, "completed_at should be set for failed jobs"

    @given(
        job_count=st.integers(min_value=2, max_value=10),
        completed_indices=st.lists(st.integers(min_value=0, max_value=9), min_size=1, max_size=5, unique=True)
    )
    @settings(max_examples=100, deadline=None)
    def test_multiple_jobs_completion_independent(
        self, job_count: int, completed_indices: list
    ):
        """
        **Feature: crawler-service-separation, Property 3: Job Completion Updates Status**
        **Validates: Requirements 2.3, 5.2**
        
        Property: Completing one job does not affect the status of other jobs.
        """
        # Filter completed_indices to be within job_count range
        completed_indices = [i for i in completed_indices if i < job_count]
        assume(len(completed_indices) > 0)
        
        manager = JobManager()
        job_ids = []
        
        # Create multiple jobs
        for i in range(job_count):
            job_id = manager.create_job(
                country=f"Country{i}",
                seed_urls=[f"http://example.com/page{i}"]
            )
            job_ids.append(job_id)
        
        # Complete only some jobs
        for i in completed_indices:
            manager.update_job_status(job_ids[i], JobStatus.RUNNING)
            manager.update_job_status(
                job_ids[i],
                JobStatus.COMPLETED,
                pages_crawled=10,
                pages_saved=5
            )
        
        # Verify completed jobs have correct status
        for i in completed_indices:
            status = manager.get_job_status(job_ids[i])
            assert status.status == "completed", \
                f"Job {i} should be completed, got {status.status}"
        
        # Verify non-completed jobs still have pending status
        for i in range(job_count):
            if i not in completed_indices:
                status = manager.get_job_status(job_ids[i])
                assert status.status == "pending", \
                    f"Job {i} should still be pending, got {status.status}"

    @given(
        country=country_strategy,
        seed_urls=url_list_strategy,
        max_pages=max_pages_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_progress_percentage_calculated_correctly(
        self, country: str, seed_urls: list, max_pages: int
    ):
        """
        **Feature: crawler-service-separation, Property 3: Job Completion Updates Status**
        **Validates: Requirements 2.3**
        
        Property: Progress percentage is calculated correctly based on pages_crawled 
        and max_pages.
        """
        country = country.strip()
        assume(len(country) > 0)
        assume(len(seed_urls) > 0)
        
        manager = JobManager()
        
        # Create a job with specific max_pages
        job_id = manager.create_job(
            country=country,
            seed_urls=seed_urls,
            max_pages=max_pages
        )
        
        # Simulate partial progress
        pages_crawled = max_pages // 2
        manager.update_job_status(
            job_id,
            JobStatus.RUNNING,
            pages_crawled=pages_crawled
        )
        
        # Verify progress percentage
        status = manager.get_job_status(job_id)
        expected_progress = (pages_crawled / max_pages) * 100
        
        assert abs(status.progress_percent - expected_progress) < 0.1, \
            f"Progress should be ~{expected_progress}%, got {status.progress_percent}%"


class TestJobProcessingResilience:
    """
    **Feature: crawler-service-separation, Property 5: Job Processing Resilience**
    **Validates: Requirements 3.2, 3.3**
    
    Property: For any sequence of jobs where some may fail, the service SHALL 
    continue processing subsequent jobs and mark failed jobs appropriately.
    """

    @given(
        job_count=st.integers(min_value=2, max_value=10),
        fail_indices=st.lists(st.integers(min_value=0, max_value=9), min_size=0, max_size=5, unique=True)
    )
    @settings(max_examples=100, deadline=None)
    def test_failed_jobs_do_not_block_subsequent_jobs(
        self, job_count: int, fail_indices: list
    ):
        """
        **Feature: crawler-service-separation, Property 5: Job Processing Resilience**
        **Validates: Requirements 3.2, 3.3**
        
        Property: For any sequence of jobs where some fail, subsequent jobs 
        can still be processed and completed successfully.
        """
        # Filter fail_indices to be within job_count range
        fail_indices = set(i for i in fail_indices if i < job_count)
        
        manager = JobManager()
        job_ids = []
        
        # Create multiple jobs
        for i in range(job_count):
            job_id = manager.create_job(
                country=f"Country{i}",
                seed_urls=[f"http://example.com/page{i}"]
            )
            job_ids.append(job_id)
        
        # Process jobs in order, simulating some failures
        for i, job_id in enumerate(job_ids):
            # Start the job
            manager.update_job_status(job_id, JobStatus.RUNNING)
            
            if i in fail_indices:
                # Simulate failure
                manager.update_job_status(
                    job_id,
                    JobStatus.FAILED,
                    error=f"Simulated error for job {i}"
                )
            else:
                # Simulate success
                manager.update_job_status(
                    job_id,
                    JobStatus.COMPLETED,
                    pages_crawled=10,
                    pages_saved=5
                )
        
        # Verify all jobs have appropriate final status
        for i, job_id in enumerate(job_ids):
            status = manager.get_job_status(job_id)
            
            if i in fail_indices:
                assert status.status == "failed", \
                    f"Job {i} should be failed, got {status.status}"
                assert status.error is not None, \
                    f"Failed job {i} should have error message"
            else:
                assert status.status == "completed", \
                    f"Job {i} should be completed, got {status.status}"
        
        # Verify we can still create and process new jobs after failures
        new_job_id = manager.create_job(
            country="NewCountry",
            seed_urls=["http://example.com/new"]
        )
        
        manager.update_job_status(new_job_id, JobStatus.RUNNING)
        manager.update_job_status(
            new_job_id,
            JobStatus.COMPLETED,
            pages_crawled=5,
            pages_saved=3
        )
        
        new_status = manager.get_job_status(new_job_id)
        assert new_status.status == "completed", \
            "New job after failures should complete successfully"

    @given(
        error_messages=st.lists(
            st.text(min_size=1, max_size=50).filter(lambda s: s.strip()),
            min_size=1,
            max_size=5
        )
    )
    @settings(max_examples=100, deadline=None)
    def test_failed_jobs_preserve_error_messages(self, error_messages: list):
        """
        **Feature: crawler-service-separation, Property 5: Job Processing Resilience**
        **Validates: Requirements 3.3**
        
        Property: For any failed job, the error message is preserved and 
        retrievable via status query.
        """
        manager = JobManager()
        job_error_map = {}
        
        # Create jobs and fail them with specific error messages
        for i, error_msg in enumerate(error_messages):
            job_id = manager.create_job(
                country=f"Country{i}",
                seed_urls=[f"http://example.com/page{i}"]
            )
            
            manager.update_job_status(job_id, JobStatus.RUNNING)
            manager.update_job_status(
                job_id,
                JobStatus.FAILED,
                error=error_msg
            )
            
            job_error_map[job_id] = error_msg
        
        # Verify each job has its correct error message
        for job_id, expected_error in job_error_map.items():
            status = manager.get_job_status(job_id)
            
            assert status.status == "failed", \
                f"Job should be failed, got {status.status}"
            assert status.error == expected_error, \
                f"Error message should be '{expected_error}', got '{status.error}'"

    @given(
        total_jobs=st.integers(min_value=3, max_value=15),
        success_count=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=100, deadline=None)
    def test_mixed_success_failure_sequence(
        self, total_jobs: int, success_count: int
    ):
        """
        **Feature: crawler-service-separation, Property 5: Job Processing Resilience**
        **Validates: Requirements 3.2, 3.3**
        
        Property: For any mix of successful and failed jobs, the final job 
        listing correctly reflects each job's status.
        """
        # Ensure success_count doesn't exceed total_jobs
        success_count = min(success_count, total_jobs)
        fail_count = total_jobs - success_count
        
        manager = JobManager()
        successful_jobs = []
        failed_jobs = []
        
        # Create and process jobs with alternating success/failure
        for i in range(total_jobs):
            job_id = manager.create_job(
                country=f"Country{i}",
                seed_urls=[f"http://example.com/page{i}"]
            )
            
            manager.update_job_status(job_id, JobStatus.RUNNING)
            
            # Alternate between success and failure
            if i < success_count:
                manager.update_job_status(
                    job_id,
                    JobStatus.COMPLETED,
                    pages_crawled=10,
                    pages_saved=5
                )
                successful_jobs.append(job_id)
            else:
                manager.update_job_status(
                    job_id,
                    JobStatus.FAILED,
                    error=f"Error {i}"
                )
                failed_jobs.append(job_id)
        
        # Verify job listing contains all jobs with correct statuses
        all_jobs = manager.list_jobs()
        
        assert len(all_jobs) == total_jobs, \
            f"Expected {total_jobs} jobs, got {len(all_jobs)}"
        
        # Count statuses in listing
        completed_count = sum(1 for j in all_jobs if j.status == "completed")
        failed_count_actual = sum(1 for j in all_jobs if j.status == "failed")
        
        assert completed_count == success_count, \
            f"Expected {success_count} completed jobs, got {completed_count}"
        assert failed_count_actual == fail_count, \
            f"Expected {fail_count} failed jobs, got {failed_count_actual}"

    @given(job_count=st.integers(min_value=1, max_value=10))
    @settings(max_examples=100, deadline=None)
    def test_job_queue_processes_in_order(self, job_count: int):
        """
        **Feature: crawler-service-separation, Property 5: Job Processing Resilience**
        **Validates: Requirements 3.2**
        
        Property: Jobs are retrieved from the queue in FIFO order.
        """
        manager = JobManager()
        created_order = []
        
        # Create jobs
        for i in range(job_count):
            job_id = manager.create_job(
                country=f"Country{i}",
                seed_urls=[f"http://example.com/page{i}"]
            )
            created_order.append(job_id)
        
        # Retrieve jobs from queue and verify order
        retrieved_order = []
        while True:
            job = manager.get_next_pending_job()
            if job is None:
                break
            retrieved_order.append(job.job_id)
            # Mark as running so it's not returned again
            manager.update_job_status(job.job_id, JobStatus.RUNNING)
        
        assert retrieved_order == created_order, \
            "Jobs should be retrieved in FIFO order"


class TestJobSettingsInStatus:
    """
    **Feature: crawler-ui-integration, Property 5: Job Settings in Status**
    **Validates: Requirements 5.3**
    
    Property: For any job created with specific settings, querying the job status 
    SHALL return those settings.
    """

    @given(
        country=country_strategy,
        seed_urls=url_list_strategy,
        max_pages=max_pages_strategy,
        max_depth=max_depth_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_job_status_returns_configured_settings(
        self, country: str, seed_urls: list, max_pages: int, max_depth: int
    ):
        """
        **Feature: crawler-ui-integration, Property 5: Job Settings in Status**
        **Validates: Requirements 5.3**
        
        Property: For any job created with specific max_pages and max_depth settings,
        querying the job status returns those exact settings.
        """
        country = country.strip()
        assume(len(country) > 0)
        assume(len(seed_urls) > 0)
        
        manager = JobManager()
        
        # Create job with specific settings
        job_id = manager.create_job(
            country=country,
            seed_urls=seed_urls,
            max_pages=max_pages,
            max_depth=max_depth
        )
        
        # Query job status
        status = manager.get_job_status(job_id)
        
        # Verify settings are returned correctly
        assert status is not None, "Job status should be retrievable"
        assert status.max_pages == max_pages, \
            f"max_pages should be {max_pages}, got {status.max_pages}"
        assert status.max_depth == max_depth, \
            f"max_depth should be {max_depth}, got {status.max_depth}"

    @pytest.fixture(autouse=True)
    def setup_client(self):
        """Set up a fresh job manager and test client for each test."""
        self.manager = JobManager()
        set_job_manager(self.manager)
        self.client = TestClient(app)

    @given(
        country=country_strategy,
        seed_urls=url_list_strategy,
        max_pages=max_pages_strategy,
        max_depth=max_depth_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_status_endpoint_returns_job_settings(
        self, country: str, seed_urls: list, max_pages: int, max_depth: int
    ):
        """
        **Feature: crawler-ui-integration, Property 5: Job Settings in Status**
        **Validates: Requirements 5.3**
        
        Property: For any job created via API with specific settings,
        the status endpoint returns those settings.
        """
        country = country.strip()
        assume(len(country) > 0)
        assume(len(seed_urls) > 0)
        
        # Create job via API
        response = self.client.post("/crawl", json={
            "country": country,
            "seed_urls": seed_urls,
            "max_pages": max_pages,
            "max_depth": max_depth
        })
        
        assert response.status_code == 202, f"Expected 202, got {response.status_code}"
        job_id = response.json()["job_id"]
        
        # Query status endpoint
        status_response = self.client.get(f"/status/{job_id}")
        
        assert status_response.status_code == 200, f"Expected 200, got {status_response.status_code}"
        
        data = status_response.json()
        
        # Verify settings are present and correct
        assert "max_pages" in data, "max_pages should be in status response"
        assert "max_depth" in data, "max_depth should be in status response"
        assert data["max_pages"] == max_pages, \
            f"max_pages should be {max_pages}, got {data['max_pages']}"
        assert data["max_depth"] == max_depth, \
            f"max_depth should be {max_depth}, got {data['max_depth']}"

    @given(
        job_count=st.integers(min_value=2, max_value=10),
        max_pages_list=st.lists(max_pages_strategy, min_size=2, max_size=10),
        max_depth_list=st.lists(max_depth_strategy, min_size=2, max_size=10)
    )
    @settings(max_examples=100, deadline=None)
    def test_multiple_jobs_preserve_individual_settings(
        self, job_count: int, max_pages_list: list, max_depth_list: list
    ):
        """
        **Feature: crawler-ui-integration, Property 5: Job Settings in Status**
        **Validates: Requirements 5.3**
        
        Property: For any N jobs created with different settings,
        each job's status returns its own specific settings.
        """
        # Ensure lists are long enough
        assume(len(max_pages_list) >= job_count)
        assume(len(max_depth_list) >= job_count)
        
        manager = JobManager()
        job_settings = {}
        
        # Create multiple jobs with different settings
        for i in range(job_count):
            max_pages = max_pages_list[i]
            max_depth = max_depth_list[i]
            
            job_id = manager.create_job(
                country=f"Country{i}",
                seed_urls=[f"http://example.com/page{i}"],
                max_pages=max_pages,
                max_depth=max_depth
            )
            job_settings[job_id] = {"max_pages": max_pages, "max_depth": max_depth}
        
        # Verify each job returns its own settings
        for job_id, expected in job_settings.items():
            status = manager.get_job_status(job_id)
            
            assert status is not None, f"Job {job_id} should be retrievable"
            assert status.max_pages == expected["max_pages"], \
                f"Job {job_id} max_pages should be {expected['max_pages']}, got {status.max_pages}"
            assert status.max_depth == expected["max_depth"], \
                f"Job {job_id} max_depth should be {expected['max_depth']}, got {status.max_depth}"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
