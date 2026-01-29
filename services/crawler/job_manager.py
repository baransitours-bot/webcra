"""
Crawler Job Manager

Manages the job queue and coordinates crawl execution for the crawler service.
Provides thread-safe job creation, status tracking, and lifecycle management.

**Feature: crawler-service-separation**
"""

import uuid
import threading
import traceback
from datetime import datetime
from typing import Dict, List, Optional, Callable
from collections import deque

from services.crawler.models import CrawlJob, JobStatus, JobStatusResponse
from shared.logger import setup_logger


class JobManager:
    """
    Manages crawl jobs including creation, status tracking, and lifecycle.
    
    Thread-safe implementation using locks for concurrent access from
    the API endpoints and background worker.
    """
    
    def __init__(self):
        """Initialize the job manager with empty job storage."""
        self._jobs: Dict[str, CrawlJob] = {}
        self._job_queue: deque = deque()
        self._lock = threading.Lock()
    
    def create_job(self, country: str, seed_urls: List[str], 
                   max_pages: int = 50, max_depth: int = 3,
                   session_name: Optional[str] = None,
                   crawler_mode: str = "browser",
                   delay: float = 2.0,
                   timeout: int = 30000) -> str:
        """
        Create a new crawl job and add it to the queue.
        
        Args:
            country: Country name to crawl
            seed_urls: Starting URLs for the crawl
            max_pages: Maximum pages to crawl (default 50)
            max_depth: Maximum crawl depth (default 3)
            session_name: Optional name for the crawl session
            crawler_mode: Crawler mode ('browser' or 'simple')
            delay: Request delay in seconds
            timeout: Page timeout in milliseconds
            
        Returns:
            Unique job ID string
        """
        job_id = str(uuid.uuid4())
        
        # Create crawl session in database
        from shared.database import Database
        db = Database()
        
        # Auto-generate session name if not provided
        if not session_name:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            session_name = f"{country.title()}_Crawl_{timestamp}"
            
        session_id = db.create_crawl_session(
            session_name=session_name,
            country=country,
            config={
                'max_pages': max_pages,
                'max_depth': max_depth,
                'seed_urls': seed_urls,
                'mode': crawler_mode,
                'delay': delay,
                'timeout': timeout
            }
        )
        
        job = CrawlJob(
            job_id=job_id,
            country=country,
            seed_urls=seed_urls,
            session_id=session_id,
            session_name=session_name,
            max_pages=max_pages,
            max_depth=max_depth,
            crawler_mode=crawler_mode,
            delay=delay,
            timeout=timeout,
            status=JobStatus.PENDING,
            created_at=datetime.now()
        )
        
        with self._lock:
            self._jobs[job_id] = job
            self._job_queue.append(job_id)
        
        return job_id
    
    def get_job_status(self, job_id: str) -> Optional[JobStatusResponse]:
        """
        Get the current status of a job.
        
        Args:
            job_id: The job ID to query
            
        Returns:
            JobStatusResponse if job exists, None otherwise
        """
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return None
            return JobStatusResponse.from_crawl_job(job)
    
    def get_job(self, job_id: str) -> Optional[CrawlJob]:
        """
        Get the raw CrawlJob object for internal use.
        
        Args:
            job_id: The job ID to query
            
        Returns:
            CrawlJob if exists, None otherwise
        """
        with self._lock:
            return self._jobs.get(job_id)
    
    def list_jobs(self) -> List[JobStatusResponse]:
        """
        List all jobs with their current statuses.
        
        Returns:
            List of JobStatusResponse for all jobs, ordered by creation time
        """
        with self._lock:
            jobs = sorted(
                self._jobs.values(),
                key=lambda j: j.created_at,
                reverse=True
            )
            return [JobStatusResponse.from_crawl_job(job) for job in jobs]
    
    def cancel_job(self, job_id: str) -> bool:
        """
        Cancel a pending job.
        
        Only jobs with PENDING status can be cancelled. Jobs that are
        already running, completed, or failed cannot be cancelled.
        
        Args:
            job_id: The job ID to cancel
            
        Returns:
            True if job was cancelled, False otherwise
        """
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return False
            
            if job.status != JobStatus.PENDING:
                return False
            
            job.status = JobStatus.CANCELLED
            job.completed_at = datetime.now()
            
            # Remove from queue if present
            try:
                self._job_queue.remove(job_id)
            except ValueError:
                pass  # Already removed from queue
            
            return True
    
    def get_next_pending_job(self) -> Optional[CrawlJob]:
        """
        Get the next pending job from the queue.
        
        Returns:
            Next CrawlJob to process, or None if queue is empty
        """
        with self._lock:
            while self._job_queue:
                job_id = self._job_queue.popleft()
                job = self._jobs.get(job_id)
                
                if job and job.status == JobStatus.PENDING:
                    return job
            
            return None
    
    def update_job_status(self, job_id: str, status: JobStatus,
                          pages_crawled: int = None,
                          pages_saved: int = None,
                          current_url: str = None,
                          error: str = None) -> bool:
        """
        Update the status and progress of a job.
        
        Args:
            job_id: The job ID to update
            status: New job status
            pages_crawled: Updated pages crawled count
            pages_saved: Updated pages saved count
            current_url: Current URL being processed
            error: Error message if job failed
            
        Returns:
            True if job was updated, False if job not found
        """
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return False
            
            job.status = status
            
            if pages_crawled is not None:
                job.pages_crawled = pages_crawled
            
            if pages_saved is not None:
                job.pages_saved = pages_saved
            
            if current_url is not None:
                job.current_url = current_url
            
            if error is not None:
                job.error = error
            
            # Set timestamps based on status
            if status == JobStatus.RUNNING and job.started_at is None:
                job.started_at = datetime.now()
                # Update session to RUNNING
                from shared.database import Database
                db = Database()
                db.update_crawl_session(job.session_id, status='running')
            
            elif status in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED):
                job.completed_at = datetime.now()
                # Update session status
                from shared.database import Database
                db = Database()
                db.update_crawl_session(
                    job.session_id, 
                    status=status.value,
                    pages_crawled=job.pages_saved
                )
            
            return True
    
    def clear_all_jobs(self) -> None:
        """Clear all jobs from the manager. Useful for testing."""
        with self._lock:
            self._jobs.clear()
            self._job_queue.clear()
    
    def get_job_count(self) -> int:
        """Get the total number of jobs."""
        with self._lock:
            return len(self._jobs)
    
    def get_pending_count(self) -> int:
        """Get the number of pending jobs in the queue."""
        with self._lock:
            return len(self._job_queue)

    def process_job(self, job: CrawlJob, crawler_factory: Callable) -> Dict:
        """
        Process a single crawl job using the provided crawler factory.
        
        This method handles the full lifecycle of a job:
        1. Updates status to RUNNING
        2. Creates crawler and executes crawl
        3. Updates progress during crawl
        4. Updates status to COMPLETED or FAILED
        
        Args:
            job: The CrawlJob to process
            crawler_factory: A callable that accepts (max_pages, max_depth) and returns a configured crawler engine
            
        Returns:
            Crawl result dictionary
            
        **Requirements: 3.1, 3.2, 3.3, 5.1**
        """
        logger = setup_logger('job_processor')
        
        # Update status to running
        self.update_job_status(
            job.job_id,
            JobStatus.RUNNING,
            current_url=job.seed_urls[0] if job.seed_urls else None
        )
        
        logger.info(f"Starting job {job.job_id} for {job.country}")
        
        try:
            # Create crawler using factory with job-specific settings
            crawler = crawler_factory(job.max_pages, job.max_depth)
            
            # Create a progress callback to update job status
            def progress_callback(pages_crawled: int, pages_saved: int, current_url: str):
                self.update_job_status(
                    job.job_id,
                    JobStatus.RUNNING,
                    pages_crawled=pages_crawled,
                    pages_saved=pages_saved,
                    current_url=current_url
                )
            
            # Execute crawl with the crawler
            # Pass the progress callback to the engine if supported
            with crawler as engine:
                if hasattr(engine, 'crawl_country'):
                    # Check if crawl_country supports progress_callback
                    import inspect
                    sig = inspect.signature(engine.crawl_country)
                    if 'progress_callback' in sig.parameters:
                        result = engine.crawl_country(
                            job.country, 
                            job.seed_urls, 
                            session_id=job.session_id,
                            progress_callback=progress_callback
                        )
                    else:
                        result = engine.crawl_country(job.country, job.seed_urls, session_id=job.session_id)
                else:
                    # Fallback for engines without context manager support or unusual interface
                    result = engine.crawl_country(job.country, job.seed_urls, session_id=job.session_id)
            
            # Update job with final results
            self.update_job_status(
                job.job_id,
                JobStatus.COMPLETED,
                pages_crawled=result.get('pages_crawled', 0),
                pages_saved=result.get('pages_saved', 0),
                current_url=None
            )
            
            logger.info(f"Job {job.job_id} (Session: {job.session_id}) completed: {result.get('pages_saved', 0)} pages saved")
            
            return result
            
        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            logger.error(f"Job {job.job_id} failed: {error_msg}")
            logger.error(traceback.format_exc())
            
            # Update job status to failed
            self.update_job_status(
                job.job_id,
                JobStatus.FAILED,
                error=error_msg
            )
            
            return {
                'country': job.country,
                'pages_crawled': 0,
                'pages_saved': 0,
                'errors': [error_msg]
            }

    def process_job_sync(self, job: CrawlJob, config: dict, repository) -> Dict:
        """
        Process a single crawl job using the appropriate crawler engine.
        
        Args:
            job: The CrawlJob to process
            config: Crawler configuration dictionary
            repository: Data repository for saving pages
            
        Returns:
            Crawl result dictionary
        """
        
        def crawler_factory(max_pages: int, max_depth: int):
            # Create a modified config with job-specific settings
            job_config = dict(config)
            
            # Ensure 'crawling' section exists
            if 'crawling' not in job_config:
                job_config['crawling'] = {}
                
            # Apply job settings
            job_config['crawling']['max_pages_per_country'] = max_pages
            job_config['crawling']['max_depth'] = max_depth
            job_config['crawling']['delay_between_requests'] = job.delay
            
            # Apply browser settings if needed
            if 'browser' not in job_config:
                    job_config['browser'] = {}
            job_config['browser']['page_timeout_ms'] = job.timeout
            
            # Select engine based on mode
            if job.crawler_mode == 'simple':
                from services.crawler.engine import CrawlerEngine
                # Ensure simple engine config requirements are met
                if 'user_agent' not in job_config['crawling']:
                    job_config['crawling']['user_agent'] = 'ImmigrationDataCrawler/1.0'
                if 'timeout' not in job_config['crawling']:
                    job_config['crawling']['timeout'] = job.timeout / 1000.0  # Convert ms to seconds
                if 'keywords' not in job_config:
                    job_config['keywords'] = [] # Default empty keywords
                if 'exclude_patterns' not in job_config:
                    job_config['exclude_patterns'] = []
                if 'download_extensions' not in job_config:
                    job_config['download_extensions'] = ['.pdf', '.doc', '.docx']
                    
                return CrawlerEngine(job_config, repository)
            else:
                from services.crawler.browser import BrowserCrawlerEngine
                return BrowserCrawlerEngine(job_config, repository)
        
        return self.process_job(job, crawler_factory)
