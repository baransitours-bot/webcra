"""
Crawler Service Models

Data models for the crawler service API including job status tracking,
request/response models, and status reporting.

**Feature: crawler-service-separation**
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from enum import Enum

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    """Enumeration of possible job statuses."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class CrawlJob:
    """
    In-memory representation of a crawl job.
    
    Tracks all state for a single crawl operation including
    progress metrics and timing information.
    """
    job_id: str
    country: str
    seed_urls: List[str]
    session_id: Optional[str] = None
    session_name: Optional[str] = None
    status: JobStatus = JobStatus.PENDING
    max_pages: int = 50
    max_depth: int = 3
    crawler_mode: str = "browser"
    delay: float = 2.0
    timeout: int = 30000
    pages_crawled: int = 0
    pages_saved: int = 0
    current_url: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)


class CrawlRequest(BaseModel):
    """
    API request model for starting a new crawl job.
    
    Validates incoming crawl requests with sensible defaults.
    """
    country: str = Field(..., min_length=1, description="Country name to crawl")
    seed_urls: List[str] = Field(..., min_length=1, description="Starting URLs for the crawl")
    session_name: Optional[str] = Field(default=None, description="Optional name for the crawl session")
    max_pages: int = Field(default=50, ge=1, le=500, description="Maximum pages to crawl")
    max_depth: int = Field(default=3, ge=1, le=10, description="Maximum crawl depth")
    crawler_mode: str = Field(default="browser", description="Crawler mode: 'browser' or 'simple'")
    delay: float = Field(default=2.0, ge=0.0, description="Delay between requests in seconds")
    timeout: int = Field(default=30000, ge=1000, description="Page load timeout in milliseconds")


class CrawlResponse(BaseModel):
    """
    API response model for crawl job creation.
    
    Returns the job ID and initial status after job creation.
    """
    job_id: str = Field(..., description="Unique identifier for the crawl job")
    session_id: Optional[str] = Field(default=None, description="Session ID created for this job")
    status: str = Field(..., description="Current job status")
    message: str = Field(..., description="Human-readable status message")


class JobStatusResponse(BaseModel):
    """
    API response model for job status queries.
    
    Provides complete status information including progress metrics.
    """
    job_id: str = Field(..., description="Unique identifier for the crawl job")
    session_id: Optional[str] = Field(default=None, description="Session ID linked to this job")
    country: str = Field(..., description="Country being crawled")
    status: str = Field(..., description="Current job status")
    pages_crawled: int = Field(default=0, description="Number of pages crawled so far")
    pages_saved: int = Field(default=0, description="Number of pages saved to database")
    current_url: Optional[str] = Field(default=None, description="URL currently being processed")
    progress_percent: float = Field(default=0.0, description="Estimated progress percentage")
    started_at: Optional[str] = Field(default=None, description="ISO timestamp when job started")
    completed_at: Optional[str] = Field(default=None, description="ISO timestamp when job completed")
    error: Optional[str] = Field(default=None, description="Error message if job failed")
    max_pages: int = Field(default=50, description="Job-specific max pages setting")
    max_depth: int = Field(default=3, description="Job-specific max depth setting")
    
    @classmethod
    def from_crawl_job(cls, job: CrawlJob) -> "JobStatusResponse":
        """Create a JobStatusResponse from a CrawlJob instance."""
        # Calculate progress percentage
        progress = 0.0
        if job.max_pages > 0:
            progress = min(100.0, (job.pages_crawled / job.max_pages) * 100)
        
        return cls(
            job_id=job.job_id,
            session_id=job.session_id,
            country=job.country,
            status=job.status.value,
            pages_crawled=job.pages_crawled,
            pages_saved=job.pages_saved,
            current_url=job.current_url,
            progress_percent=round(progress, 1),
            started_at=job.started_at.isoformat() if job.started_at else None,
            completed_at=job.completed_at.isoformat() if job.completed_at else None,
            error=job.error,
            max_pages=job.max_pages,
            max_depth=job.max_depth
        )
