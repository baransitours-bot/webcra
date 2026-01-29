"""
Crawler Service Client

Client library for Streamlit to communicate with the crawler service.
Provides methods for starting crawls, checking status, and managing jobs.

**Feature: crawler-service-separation**
**Requirements: 1.1, 2.2**
"""

import time
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

import requests
from requests.exceptions import ConnectionError, Timeout, RequestException

from services.crawler.models import JobStatusResponse, CrawlResponse


class CrawlerClientError(Exception):
    """Base exception for crawler client errors."""
    
    def __init__(self, message: str, status_code: Optional[int] = None, 
                 original_error: Optional[Exception] = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.original_error = original_error


class ConnectionFailedError(CrawlerClientError):
    """Raised when connection to crawler service fails."""
    pass


class JobNotFoundError(CrawlerClientError):
    """Raised when a job is not found."""
    pass


class JobCancellationError(CrawlerClientError):
    """Raised when job cancellation fails."""
    pass


@dataclass
class JobStatus:
    """
    Client-side representation of job status.
    
    Provides a simple interface for accessing job status information.
    """
    job_id: str
    country: str
    status: str
    pages_crawled: int
    pages_saved: int
    current_url: Optional[str]
    progress_percent: float
    session_id: Optional[str] = None  # NEW: Session tracking
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None
    
    @classmethod
    def from_response(cls, response: Dict[str, Any]) -> "JobStatus":
        """Create JobStatus from API response dictionary."""
        return cls(
            job_id=response.get("job_id", ""),
            country=response.get("country", ""),
            status=response.get("status", ""),
            pages_crawled=response.get("pages_crawled", 0),
            pages_saved=response.get("pages_saved", 0),
            current_url=response.get("current_url"),
            progress_percent=response.get("progress_percent", 0.0),
            session_id=response.get("session_id"), # Capture session ID
            started_at=response.get("started_at"),
            completed_at=response.get("completed_at"),
            error=response.get("error")
        )
    
    @property
    def is_pending(self) -> bool:
        """Check if job is pending."""
        return self.status == "pending"
    
    @property
    def is_running(self) -> bool:
        """Check if job is running."""
        return self.status == "running"
    
    @property
    def is_completed(self) -> bool:
        """Check if job completed successfully."""
        return self.status == "completed"
    
    @property
    def is_failed(self) -> bool:
        """Check if job failed."""
        return self.status == "failed"
    
    @property
    def is_cancelled(self) -> bool:
        """Check if job was cancelled."""
        return self.status == "cancelled"
    
    @property
    def is_finished(self) -> bool:
        """Check if job is in a terminal state."""
        return self.status in ("completed", "failed", "cancelled")


class CrawlerClient:
    """
    Client for communicating with the crawler service.
    
    Provides methods for starting crawls, checking status, listing jobs,
    and cancelling pending jobs.
    
    **Requirements: 1.1** - Send crawl requests from Streamlit
    **Requirements: 2.2** - Poll status endpoint for progress
    """
    
    DEFAULT_BASE_URL = "http://localhost:8065"
    DEFAULT_TIMEOUT = 30  # seconds
    DEFAULT_RETRY_COUNT = 3
    DEFAULT_RETRY_DELAY = 1.0  # seconds
    
    def __init__(
        self, 
        base_url: str = DEFAULT_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
        retry_count: int = DEFAULT_RETRY_COUNT,
        retry_delay: float = DEFAULT_RETRY_DELAY
    ):
        """
        Initialize the crawler client.
        
        Args:
            base_url: Base URL of the crawler service
            timeout: Request timeout in seconds
            retry_count: Number of retries for failed requests
            retry_delay: Delay between retries in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retry_count = retry_count
        self.retry_delay = retry_delay
    
    def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        **kwargs
    ) -> requests.Response:
        """
        Make an HTTP request with retry logic.
        
        Args:
            method: HTTP method (GET, POST, DELETE)
            endpoint: API endpoint path
            **kwargs: Additional arguments for requests
            
        Returns:
            Response object
            
        Raises:
            ConnectionFailedError: If connection fails after retries
        """
        url = f"{self.base_url}{endpoint}"
        kwargs.setdefault("timeout", self.timeout)
        
        last_error = None
        for attempt in range(self.retry_count):
            try:
                response = requests.request(method, url, **kwargs)
                return response
            except ConnectionError as e:
                last_error = e
                if attempt < self.retry_count - 1:
                    time.sleep(self.retry_delay * (attempt + 1))  # Exponential backoff
            except Timeout as e:
                last_error = e
                if attempt < self.retry_count - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
            except RequestException as e:
                last_error = e
                break  # Don't retry other request exceptions
        
        raise ConnectionFailedError(
            f"Failed to connect to crawler service at {self.base_url}",
            original_error=last_error
        )
    
    def is_service_available(self) -> bool:
        """
        Check if the crawler service is available.
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            response = self._make_request("GET", "/health")
            return response.status_code == 200
        except CrawlerClientError:
            return False
    
    def get_health(self) -> Dict[str, Any]:
        """
        Get health status of the crawler service.
        
        Returns:
            Health status dictionary
            
        Raises:
            ConnectionFailedError: If connection fails
        """
        response = self._make_request("GET", "/health")
        
        if response.status_code != 200:
            raise CrawlerClientError(
                f"Health check failed with status {response.status_code}",
                status_code=response.status_code
            )
        
        return response.json()
    
    def start_crawl(
        self, 
        country: str, 
        seed_urls: List[str],
        max_pages: int = 50,
        max_depth: int = 3,
        session_name: Optional[str] = None,
        crawler_mode: str = "browser",
        delay: float = 2.0,
        timeout: int = 30000
    ) -> str:
        """
        Start a new crawl job.
        
        Args:
            country: Country name to crawl
            seed_urls: List of starting URLs
            max_pages: Maximum pages to crawl (default: 50)
            max_depth: Maximum crawl depth (default: 3)
            session_name: Optional name for the crawl session
            crawler_mode: Crawler mode ('browser' or 'simple')
            delay: Request delay in seconds
            timeout: Page timeout in milliseconds
            
        Returns:
            Job ID for tracking the crawl
            
        Raises:
            ConnectionFailedError: If connection fails
            CrawlerClientError: If request fails
            
        **Requirements: 1.1** - Send crawl request to crawler service API
        """
        payload = {
            "country": country,
            "seed_urls": seed_urls,
            "max_pages": max_pages,
            "max_depth": max_depth,
            "session_name": session_name,
            "crawler_mode": crawler_mode,
            "delay": delay,
            "timeout": timeout
        }
        
        response = self._make_request("POST", "/crawl", json=payload)
        
        if response.status_code == 202:
            data = response.json()
            return data["job_id"]
        elif response.status_code == 422:
            # Validation error
            detail = response.json().get("detail", "Validation error")
            raise CrawlerClientError(
                f"Invalid crawl request: {detail}",
                status_code=response.status_code
            )
        else:
            raise CrawlerClientError(
                f"Failed to start crawl: {response.text}",
                status_code=response.status_code
            )
    
    def get_status(self, job_id: str) -> JobStatus:
        """
        Get the status of a crawl job.
        
        Args:
            job_id: ID of the job to check
            
        Returns:
            JobStatus object with current status
            
        Raises:
            JobNotFoundError: If job doesn't exist
            ConnectionFailedError: If connection fails
            
        **Requirements: 2.2** - Poll status endpoint for progress
        """
        response = self._make_request("GET", f"/status/{job_id}")
        
        if response.status_code == 200:
            return JobStatus.from_response(response.json())
        elif response.status_code == 404:
            raise JobNotFoundError(
                f"Job not found: {job_id}",
                status_code=404
            )
        else:
            raise CrawlerClientError(
                f"Failed to get job status: {response.text}",
                status_code=response.status_code
            )
    
    def list_jobs(self) -> List[JobStatus]:
        """
        List all crawl jobs.
        
        Returns:
            List of JobStatus objects
            
        Raises:
            ConnectionFailedError: If connection fails
        """
        response = self._make_request("GET", "/jobs")
        
        if response.status_code == 200:
            jobs_data = response.json()
            return [JobStatus.from_response(job) for job in jobs_data]
        else:
            raise CrawlerClientError(
                f"Failed to list jobs: {response.text}",
                status_code=response.status_code
            )
    
    def cancel_job(self, job_id: str) -> bool:
        """
        Cancel a pending crawl job.
        
        Args:
            job_id: ID of the job to cancel
            
        Returns:
            True if job was cancelled successfully
            
        Raises:
            JobNotFoundError: If job doesn't exist
            JobCancellationError: If job cannot be cancelled
            ConnectionFailedError: If connection fails
        """
        response = self._make_request("DELETE", f"/jobs/{job_id}")
        
        if response.status_code == 200:
            return True
        elif response.status_code == 404:
            raise JobNotFoundError(
                f"Job not found: {job_id}",
                status_code=404
            )
        elif response.status_code == 409:
            detail = response.json().get("detail", "Cannot cancel job")
            raise JobCancellationError(
                detail,
                status_code=409
            )
        else:
            raise CrawlerClientError(
                f"Failed to cancel job: {response.text}",
                status_code=response.status_code
            )
    
    def wait_for_completion(
        self, 
        job_id: str, 
        poll_interval: float = 2.0,
        timeout: Optional[float] = None,
        on_progress: Optional[callable] = None
    ) -> JobStatus:
        """
        Wait for a job to complete, polling for status updates.
        
        Args:
            job_id: ID of the job to wait for
            poll_interval: Seconds between status checks
            timeout: Maximum seconds to wait (None for no timeout)
            on_progress: Optional callback called with JobStatus on each poll
            
        Returns:
            Final JobStatus when job completes
            
        Raises:
            TimeoutError: If timeout is reached before completion
            JobNotFoundError: If job doesn't exist
            ConnectionFailedError: If connection fails
        """
        start_time = time.time()
        
        while True:
            status = self.get_status(job_id)
            
            if on_progress:
                on_progress(status)
            
            if status.is_finished:
                return status
            
            if timeout is not None:
                elapsed = time.time() - start_time
                if elapsed >= timeout:
                    raise TimeoutError(
                        f"Timeout waiting for job {job_id} to complete"
                    )
            
            time.sleep(poll_interval)
