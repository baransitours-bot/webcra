"""
Crawler Service API

FastAPI application providing REST endpoints for crawler job management.
Runs independently of Streamlit to avoid event loop conflicts with Playwright.

**Feature: crawler-service-separation**
"""

import threading
import concurrent.futures
from contextlib import asynccontextmanager
from typing import List, Optional
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse

from services.crawler.models import (
    CrawlRequest,
    CrawlResponse,
    JobStatusResponse,
    JobStatus
)
from services.crawler.job_manager import JobManager
from services.crawler.repository import CrawlerRepository
from shared.logger import setup_logger


# Global instances
MAX_CONCURRENT_JOBS = 2
job_manager = JobManager()
_repository: Optional[CrawlerRepository] = None
_crawler_config: Optional[dict] = None
_processing_thread: Optional[threading.Thread] = None
_stop_processing = threading.Event()
_logger = setup_logger('crawler_api')


def get_job_manager() -> JobManager:
    """Get the global job manager instance."""
    return job_manager


def set_job_manager(manager: JobManager) -> None:
    """Set the global job manager instance (for testing)."""
    global job_manager
    job_manager = manager


def get_repository() -> CrawlerRepository:
    """Get or create the repository instance."""
    global _repository
    if _repository is None:
        _repository = CrawlerRepository()
    return _repository


def set_repository(repo: CrawlerRepository) -> None:
    """Set the repository instance (for testing)."""
    global _repository
    _repository = repo


def get_crawler_config() -> dict:
    """Get the crawler configuration."""
    global _crawler_config
    if _crawler_config is None:
        # Default configuration with proper structure for BrowserConfig
        _crawler_config = {
            'browser': {
                'page_timeout_ms': 30000,
                'dynamic_wait_ms': 2000,
                'browser_launch_timeout_ms': 60000,
                'max_retries': 3,
                'headless': True,
                'block_resources': True,
                'block_stylesheets': True,
                'enable_performance_monitoring': True
            },
            'crawling': {
                'max_pages_per_country': 50,
                'max_depth': 3,
                'delay_between_requests': 1.0
            }
        }
    return _crawler_config


def set_crawler_config(config: dict) -> None:
    """Set the crawler configuration."""
    global _crawler_config
    _crawler_config = config


def _process_jobs_worker():
    """
    Background worker that processes jobs from the queue.
    
    Runs in a separate thread and processes jobs in parallel using ThreadPoolExecutor.
    
    **Requirements: 3.2** - Process jobs from the queue
    **Requirements: 3.3** - Log errors and continue processing other jobs
    """
    _logger.info(f"Job processing worker started (Max concurrent: {MAX_CONCURRENT_JOBS})")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_CONCURRENT_JOBS) as executor:
        futures = set()
        
        while not _stop_processing.is_set():
            try:
                # Clean up completed futures
                done = {f for f in futures if f.done()}
                futures.difference_update(done)
                
                # If we are at capacity, wait for a job to finish
                if len(futures) >= MAX_CONCURRENT_JOBS:
                    done_futures, _ = concurrent.futures.wait(
                        futures, 
                        return_when=concurrent.futures.FIRST_COMPLETED,
                        timeout=1.0
                    )
                    futures.difference_update(done_futures)
                    continue

                # Get next pending job
                job = job_manager.get_next_pending_job()
                
                if job is None:
                    # No pending jobs
                    _stop_processing.wait(timeout=1.0)
                    continue
                
                _logger.info(f"Submitting job {job.job_id} (Session: {job.session_id}) for {job.country}")
                
                # Define wrapper to run job
                def run_job(j):
                    try:
                        cfg = get_crawler_config()
                        repo = get_repository()
                        res = job_manager.process_job_sync(j, cfg, repo)
                        _logger.info(f"Job {j.job_id} completed: {res.get('pages_saved', 0)} pages saved")
                    except Exception as e:
                        _logger.error(f"Error processing job {j.job_id}: {e}")

                # Submit job
                future = executor.submit(run_job, job)
                futures.add(future)
                
            except Exception as e:
                _logger.error(f"Error in job processing worker: {e}")
                _stop_processing.wait(timeout=1.0)
    
    _logger.info("Job processing worker stopped")


def start_job_processor():
    """
    Start the background job processor thread.
    
    **Requirements: 3.1** - Initialize Playwright in its own process
    """
    global _processing_thread, _stop_processing
    
    if _processing_thread is not None and _processing_thread.is_alive():
        _logger.warning("Job processor already running")
        return
    
    _stop_processing.clear()
    _processing_thread = threading.Thread(
        target=_process_jobs_worker,
        name="CrawlerJobProcessor",
        daemon=True
    )
    _processing_thread.start()
    _logger.info("Job processor thread started")


def stop_job_processor():
    """
    Stop the background job processor thread.
    
    **Requirements: 3.4** - Gracefully shutdown browser resources
    """
    global _processing_thread, _stop_processing
    
    if _processing_thread is None:
        return
    
    _logger.info("Stopping job processor...")
    _stop_processing.set()
    
    if _processing_thread.is_alive():
        _processing_thread.join(timeout=30.0)
        
        if _processing_thread.is_alive():
            _logger.warning("Job processor did not stop gracefully")
    
    _processing_thread = None
    _logger.info("Job processor stopped")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    
    Starts the job processor on startup and stops it on shutdown.
    """
    # Startup
    _logger.info("Crawler service starting up...")
    start_job_processor()
    
    yield
    
    # Shutdown
    _logger.info("Crawler service shutting down...")
    stop_job_processor()


# Create FastAPI application with lifespan
app = FastAPI(
    title="Crawler Service API",
    description="REST API for managing web crawl jobs",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint.
    
    Returns service status and basic statistics.
    
    **Requirements: 4.1**
    """
    return {
        "status": "healthy",
        "service": "crawler",
        "jobs_total": job_manager.get_job_count(),
        "jobs_pending": job_manager.get_pending_count()
    }


@app.post(
    "/crawl",
    response_model=CrawlResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Jobs"]
)
async def start_crawl(request: CrawlRequest):
    """
    Start a new crawl job.
    
    Accepts country name and seed URLs, queues the job, and returns a job ID
    for status tracking.
    
    **Requirements: 4.1** - Accept country name and seed URLs as parameters
    **Requirements: 1.2** - Queue the job and return a job ID
    """
    try:
        job_id = job_manager.create_job(
            country=request.country,
            seed_urls=request.seed_urls,
            max_pages=request.max_pages,
            max_depth=request.max_depth,
            session_name=request.session_name,
            crawler_mode=request.crawler_mode,
            delay=request.delay,
            timeout=request.timeout
        )
        
        # Get session_id from the job
        job = job_manager.get_job(job_id)
        session_id = job.session_id if job else None
        
        return CrawlResponse(
            job_id=job_id,
            session_id=session_id,
            status=JobStatus.PENDING.value,
            message=f"Crawl job queued for {request.country}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create crawl job: {str(e)}"
        )


@app.get(
    "/status/{job_id}",
    response_model=JobStatusResponse,
    tags=["Jobs"]
)
async def get_job_status(job_id: str):
    """
    Get the status of a crawl job.
    
    Returns current job status including progress metrics.
    
    **Requirements: 4.2** - Return the current job status
    **Requirements: 2.1, 2.2** - Expose status with pages crawled, saved, and current URL
    """
    job_status = job_manager.get_job_status(job_id)
    
    if job_status is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job not found: {job_id}"
        )
    
    return job_status


@app.get(
    "/jobs",
    response_model=List[JobStatusResponse],
    tags=["Jobs"]
)
async def list_jobs():
    """
    List all crawl jobs.
    
    Returns a list of all jobs with their current statuses.
    
    **Requirements: 4.3** - Return a list of all jobs with their statuses
    """
    return job_manager.list_jobs()


@app.delete(
    "/jobs/{job_id}",
    tags=["Jobs"]
)
async def cancel_job(job_id: str):
    """
    Cancel a pending crawl job.
    
    Only jobs with PENDING status can be cancelled. Jobs that are already
    running, completed, or failed cannot be cancelled.
    
    **Requirements: 4.4** - Cancel a pending job if not yet started
    """
    # First check if job exists
    job_status = job_manager.get_job_status(job_id)
    
    if job_status is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job not found: {job_id}"
        )
    
    # Try to cancel
    cancelled = job_manager.cancel_job(job_id)
    
    if not cancelled:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot cancel job {job_id}: job is not in pending state (current status: {job_status.status})"
        )
    
    return {
        "job_id": job_id,
        "status": "cancelled",
        "message": "Job cancelled successfully"
    }
