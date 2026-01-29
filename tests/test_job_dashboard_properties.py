"""
Property-Based Tests for Job Dashboard Component

Uses Hypothesis to verify correctness properties defined in the design document.
These tests validate that the job dashboard correctly displays all jobs.

**Feature: crawler-ui-integration**
"""

import os
import sys
from unittest.mock import patch, MagicMock

import pytest
from hypothesis import given, settings, strategies as st, assume

sys.path.insert(0, os.path.abspath('.'))

from services.crawler.components.job_dashboard import JobDashboard
from services.crawler.client import (
    CrawlerClient,
    JobStatus,
    ConnectionFailedError,
    JobNotFoundError,
    JobCancellationError
)


# Strategies for generating test data
job_id_strategy = st.text(
    alphabet=st.sampled_from('abcdef0123456789'),
    min_size=8,
    max_size=36
)

country_strategy = st.text(
    alphabet=st.sampled_from('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz '),
    min_size=1,
    max_size=50
).filter(lambda s: s.strip())

status_strategy = st.sampled_from(["pending", "running", "completed", "failed", "cancelled"])

url_strategy = st.one_of(
    st.none(),
    st.text(
        alphabet=st.sampled_from('abcdefghijklmnopqrstuvwxyz0123456789-_/.'),
        min_size=10,
        max_size=100
    ).map(lambda s: f"http://example.com/{s}")
)

timestamp_strategy = st.one_of(
    st.none(),
    st.just("2024-01-15T10:30:00")
)


def create_mock_job_status(
    job_id: str,
    country: str,
    status: str,
    pages_crawled: int = 0,
    pages_saved: int = 0,
    current_url: str = None,
    progress_percent: float = 0.0,
    started_at: str = None,
    completed_at: str = None,
    error: str = None
) -> JobStatus:
    """Create a mock JobStatus object for testing."""
    return JobStatus(
        job_id=job_id,
        country=country,
        status=status,
        pages_crawled=pages_crawled,
        pages_saved=pages_saved,
        current_url=current_url,
        progress_percent=progress_percent,
        started_at=started_at,
        completed_at=completed_at,
        error=error
    )


@st.composite
def job_status_strategy(draw):
    """Strategy for generating valid JobStatus objects."""
    job_id = draw(job_id_strategy)
    country = draw(country_strategy).strip()
    assume(len(country) > 0)
    
    status = draw(status_strategy)
    pages_crawled = draw(st.integers(min_value=0, max_value=500))
    pages_saved = draw(st.integers(min_value=0, max_value=pages_crawled))
    current_url = draw(url_strategy) if status == "running" else None
    progress_percent = draw(st.floats(min_value=0.0, max_value=100.0))
    started_at = draw(timestamp_strategy) if status != "pending" else None
    completed_at = draw(timestamp_strategy) if status in ["completed", "failed", "cancelled"] else None
    error = draw(st.text(min_size=1, max_size=100)) if status == "failed" else None
    
    return create_mock_job_status(
        job_id=job_id,
        country=country,
        status=status,
        pages_crawled=pages_crawled,
        pages_saved=pages_saved,
        current_url=current_url,
        progress_percent=progress_percent,
        started_at=started_at,
        completed_at=completed_at,
        error=error
    )


class TestJobDashboardCompleteness:
    """
    **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
    **Validates: Requirements 2.1**
    
    Property: For any set of N jobs created, the job dashboard SHALL display 
    all N jobs with their current statuses.
    """

    @given(job_count=st.integers(min_value=0, max_value=50))
    @settings(max_examples=100, deadline=None)
    def test_get_jobs_returns_all_jobs(self, job_count: int):
        """
        **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
        **Validates: Requirements 2.1**
        
        Property: For any N jobs returned by the service, get_jobs() returns 
        exactly N jobs.
        """
        # Create mock jobs
        mock_jobs = [
            create_mock_job_status(
                job_id=f"job-{i}",
                country=f"Country{i}",
                status="pending"
            )
            for i in range(job_count)
        ]
        
        with patch.object(CrawlerClient, 'list_jobs', return_value=mock_jobs):
            jobs = JobDashboard.get_jobs()
        
        assert len(jobs) == job_count, \
            f"Expected {job_count} jobs, got {len(jobs)}"

    @given(jobs=st.lists(job_status_strategy(), min_size=1, max_size=30))
    @settings(max_examples=100, deadline=None)
    def test_get_jobs_preserves_job_data(self, jobs: list):
        """
        **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
        **Validates: Requirements 2.1**
        
        Property: For any set of jobs, get_jobs() returns jobs with all 
        their data preserved (job_id, country, status, etc.).
        """
        with patch.object(CrawlerClient, 'list_jobs', return_value=jobs):
            returned_jobs = JobDashboard.get_jobs()
        
        assert len(returned_jobs) == len(jobs), \
            f"Expected {len(jobs)} jobs, got {len(returned_jobs)}"
        
        # Verify each job's data is preserved
        for original, returned in zip(jobs, returned_jobs):
            assert returned.job_id == original.job_id, \
                f"job_id mismatch: expected {original.job_id}, got {returned.job_id}"
            assert returned.country == original.country, \
                f"country mismatch: expected {original.country}, got {returned.country}"
            assert returned.status == original.status, \
                f"status mismatch: expected {original.status}, got {returned.status}"
            assert returned.pages_crawled == original.pages_crawled, \
                f"pages_crawled mismatch"
            assert returned.pages_saved == original.pages_saved, \
                f"pages_saved mismatch"

    @given(jobs=st.lists(job_status_strategy(), min_size=1, max_size=20))
    @settings(max_examples=100, deadline=None)
    def test_get_jobs_returns_all_statuses(self, jobs: list):
        """
        **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
        **Validates: Requirements 2.1**
        
        Property: For any set of jobs with various statuses, get_jobs() 
        returns all jobs regardless of their status.
        """
        with patch.object(CrawlerClient, 'list_jobs', return_value=jobs):
            returned_jobs = JobDashboard.get_jobs()
        
        # Count jobs by status in original
        original_status_counts = {}
        for job in jobs:
            original_status_counts[job.status] = original_status_counts.get(job.status, 0) + 1
        
        # Count jobs by status in returned
        returned_status_counts = {}
        for job in returned_jobs:
            returned_status_counts[job.status] = returned_status_counts.get(job.status, 0) + 1
        
        assert original_status_counts == returned_status_counts, \
            f"Status counts mismatch: expected {original_status_counts}, got {returned_status_counts}"

    @given(base_url=st.sampled_from([
        "http://localhost:8001",
        "http://localhost:8080",
        "http://127.0.0.1:8001"
    ]))
    @settings(max_examples=100, deadline=None)
    def test_get_jobs_handles_connection_failure(self, base_url: str):
        """
        **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
        **Validates: Requirements 2.1**
        
        Property: When the service is unavailable, get_jobs() returns an 
        empty list without raising exceptions.
        """
        with patch.object(
            CrawlerClient, 
            'list_jobs', 
            side_effect=ConnectionFailedError("Connection refused")
        ):
            jobs = JobDashboard.get_jobs(base_url)
        
        assert jobs == [], \
            "get_jobs() should return empty list when connection fails"

    @given(base_url=st.sampled_from([
        "http://localhost:8001",
        "http://localhost:8080"
    ]))
    @settings(max_examples=100, deadline=None)
    def test_get_jobs_handles_unexpected_errors(self, base_url: str):
        """
        **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
        **Validates: Requirements 2.1**
        
        Property: When unexpected errors occur, get_jobs() returns an 
        empty list without propagating exceptions.
        """
        with patch.object(
            CrawlerClient, 
            'list_jobs', 
            side_effect=Exception("Unexpected error")
        ):
            jobs = JobDashboard.get_jobs(base_url)
        
        assert jobs == [], \
            "get_jobs() should return empty list on unexpected errors"

    @given(
        job_count=st.integers(min_value=1, max_value=20),
        call_count=st.integers(min_value=1, max_value=5)
    )
    @settings(max_examples=100, deadline=None)
    def test_get_jobs_consistent_results(self, job_count: int, call_count: int):
        """
        **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
        **Validates: Requirements 2.1**
        
        Property: For any fixed set of jobs, multiple calls to get_jobs() 
        return consistent results.
        """
        mock_jobs = [
            create_mock_job_status(
                job_id=f"job-{i}",
                country=f"Country{i}",
                status="pending"
            )
            for i in range(job_count)
        ]
        
        with patch.object(CrawlerClient, 'list_jobs', return_value=mock_jobs):
            results = [JobDashboard.get_jobs() for _ in range(call_count)]
        
        # All results should have the same count
        counts = [len(r) for r in results]
        assert all(c == job_count for c in counts), \
            f"All calls should return {job_count} jobs, got {counts}"
        
        # All results should have the same job IDs
        first_ids = {j.job_id for j in results[0]}
        for result in results[1:]:
            result_ids = {j.job_id for j in result}
            assert result_ids == first_ids, \
                "All calls should return the same job IDs"


class TestJobDashboardCancelJob:
    """
    **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
    **Validates: Requirements 2.2**
    
    Tests for the cancel_job functionality.
    """

    @given(job_id=job_id_strategy)
    @settings(max_examples=100, deadline=None)
    def test_cancel_job_success(self, job_id: str):
        """
        **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
        **Validates: Requirements 2.2**
        
        Property: For any pending job, cancel_job() returns success when 
        the service successfully cancels the job.
        """
        assume(len(job_id) > 0)
        
        with patch.object(CrawlerClient, 'cancel_job', return_value=True):
            result = JobDashboard.cancel_job(job_id)
        
        assert result["success"] is True, \
            "cancel_job should return success=True when cancellation succeeds"
        assert "success" in result["message"].lower() or job_id in result["message"], \
            "Success message should indicate successful cancellation"

    @given(job_id=job_id_strategy)
    @settings(max_examples=100, deadline=None)
    def test_cancel_job_not_found(self, job_id: str):
        """
        **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
        **Validates: Requirements 2.2**
        
        Property: For any non-existent job, cancel_job() returns failure 
        with appropriate message.
        """
        assume(len(job_id) > 0)
        
        with patch.object(
            CrawlerClient, 
            'cancel_job', 
            side_effect=JobNotFoundError(f"Job {job_id} not found")
        ):
            result = JobDashboard.cancel_job(job_id)
        
        assert result["success"] is False, \
            "cancel_job should return success=False when job not found"
        assert "not found" in result["message"].lower(), \
            "Message should indicate job was not found"

    @given(job_id=job_id_strategy)
    @settings(max_examples=100, deadline=None)
    def test_cancel_job_not_pending(self, job_id: str):
        """
        **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
        **Validates: Requirements 2.2**
        
        Property: For any non-pending job, cancel_job() returns failure 
        with appropriate message.
        """
        assume(len(job_id) > 0)
        
        with patch.object(
            CrawlerClient, 
            'cancel_job', 
            side_effect=JobCancellationError("Job is not pending")
        ):
            result = JobDashboard.cancel_job(job_id)
        
        assert result["success"] is False, \
            "cancel_job should return success=False when job cannot be cancelled"

    @given(job_id=job_id_strategy)
    @settings(max_examples=100, deadline=None)
    def test_cancel_job_connection_failure(self, job_id: str):
        """
        **Feature: crawler-ui-integration, Property 2: Job Dashboard Completeness**
        **Validates: Requirements 2.2**
        
        Property: When service is unavailable, cancel_job() returns failure 
        without raising exceptions.
        """
        assume(len(job_id) > 0)
        
        with patch.object(
            CrawlerClient, 
            'cancel_job', 
            side_effect=ConnectionFailedError("Connection refused")
        ):
            result = JobDashboard.cancel_job(job_id)
        
        assert result["success"] is False, \
            "cancel_job should return success=False when connection fails"
        assert "connect" in result["message"].lower(), \
            "Message should indicate connection failure"
