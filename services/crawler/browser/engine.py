"""
Browser Crawler Engine - Main Public Interface

This is the main entry point for browser-based crawling.
It automatically selects the appropriate implementation based on the Python version
and platform (async for Python 3.13+ on Windows, sync otherwise).

Usage:
    from services.crawler.browser import BrowserCrawlerEngine
    
    with BrowserCrawlerEngine(config, repository) as engine:
        result = engine.crawl_country("Germany", ["https://example.com"])
"""

import sys
import asyncio
import time
from typing import Dict, List, Optional

from shared.logger import setup_logger
from services.crawler.browser.config import BrowserConfig, USE_ASYNC_PLAYWRIGHT
from services.crawler.browser.errors import BrowserCrawlerError
from services.crawler.browser.metrics import CrawlMetrics, get_current_memory_mb


class BrowserCrawlerEngine:
    """
    Browser-based crawling engine with automatic async/sync selection.
    
    This class provides a unified interface for browser crawling that works
    across different Python versions and platforms. It automatically selects:
    - Async implementation for Python 3.13+ on Windows (required for subprocess support)
    - Sync implementation for other platforms/versions
    
    Usage as context manager (recommended):
        with BrowserCrawlerEngine(config, repo) as engine:
            result = engine.crawl_country("Germany", seed_urls)
    
    Manual lifecycle management:
        engine = BrowserCrawlerEngine(config, repo)
        engine.start()
        try:
            result = engine.crawl_country("Germany", seed_urls)
        finally:
            engine.stop()
    
    Attributes:
        config: Browser configuration
        repo: Data repository for saving crawled pages
        logger: Logger instance
    """
    
    def __init__(self, config: dict, repository):
        """
        Initialize browser crawler engine.
        
        Args:
            config: Crawler configuration dictionary
            repository: Data access layer for saving pages
        """
        self.config = BrowserConfig(config)
        self.repo = repository
        self.logger = setup_logger('browser_crawler_engine')
        
        # Log initialization
        self.logger.info("=" * 60)
        self.logger.info("BROWSER CRAWLER ENGINE INITIALIZATION")
        self.logger.info("=" * 60)
        self.logger.info(f"Configuration loaded:")
        self.logger.info(f"  - Page timeout: {self.config.page_timeout_ms}ms")
        self.logger.info(f"  - Dynamic wait: {self.config.dynamic_wait_ms}ms")
        self.logger.info(f"  - Browser launch timeout: {self.config.browser_launch_timeout_ms}ms")
        self.logger.info(f"  - Max retries: {self.config.max_retries}")
        self.logger.info(f"  - Headless mode: {self.config.headless}")
        self.logger.info(f"  - Using async API: {USE_ASYNC_PLAYWRIGHT}")
        
        # Create the appropriate crawler implementation
        self._crawler = None
        self._is_initialized = False
        self._initialization_error: Optional[str] = None
        
        self.logger.info("Browser crawler engine instance created")
    
    def __enter__(self):
        """Context manager entry - start browser."""
        try:
            self.start()
            return self
        except Exception as e:
            self._is_initialized = False
            self._initialization_error = str(e)
            raise BrowserCrawlerError(
                f"Failed to initialize browser crawler: {e}",
                original_error=e,
                error_type=BrowserCrawlerError.TYPE_INITIALIZATION
            )
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - stop browser."""
        try:
            self.stop()
        except Exception as e:
            self.logger.warning(f"Error during cleanup: {e}")
        
        self._is_initialized = False
        
        if exc_type is not None:
            self.logger.error(f"Exiting due to exception: {exc_type.__name__}: {exc_val}")
        
        return False  # Don't suppress exceptions
    
    def start(self) -> None:
        """
        Start the browser engine.
        
        Creates the appropriate crawler implementation and starts the browser.
        
        Raises:
            BrowserCrawlerError: If browser initialization fails
        """
        # Set up asyncio policy for Python 3.13 on Windows
        if USE_ASYNC_PLAYWRIGHT:
            try:
                current_policy = asyncio.get_event_loop_policy()
                if not isinstance(current_policy, asyncio.WindowsProactorEventLoopPolicy):
                    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
            except Exception:
                asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
        # Create the appropriate crawler
        if USE_ASYNC_PLAYWRIGHT:
            from services.crawler.browser.async_crawler import AsyncBrowserCrawler
            self._crawler = AsyncBrowserCrawler(self.config, self.repo, self.logger)
        else:
            from services.crawler.browser.sync_crawler import SyncBrowserCrawler
            self._crawler = SyncBrowserCrawler(self.config, self.repo, self.logger)
        
        # Start the browser
        self._crawler.start_browser()
        self._is_initialized = True
        self._initialization_error = None
    
    def stop(self) -> None:
        """
        Stop the browser engine and cleanup resources.
        
        Safe to call multiple times.
        """
        if self._crawler:
            try:
                self._crawler.stop_browser()
            except Exception as e:
                self.logger.warning(f"Error stopping browser: {e}")
            finally:
                self._crawler = None
        
        self._is_initialized = False
    
    def is_initialized(self) -> bool:
        """Check if the browser engine is properly initialized."""
        return self._is_initialized and self._crawler is not None and self._crawler.browser is not None
    
    def get_initialization_error(self) -> Optional[str]:
        """Get the initialization error message if initialization failed."""
        return self._initialization_error
    
    def crawl_country(self, country_name: str, seed_urls: List[str], session_id: Optional[str] = None, progress_callback=None) -> Dict:
        """
        Crawl a country's immigration website.
        
        Args:
            country_name: Country to crawl
            seed_urls: Starting URLs
            session_id: Optional UUID of crawl session
            progress_callback: Optional callback(pages_crawled, pages_saved, current_url)
            
        Returns:
            Crawl statistics dictionary with keys:
            - country: Country name
            - pages_crawled: Total pages attempted
            - pages_saved: Successfully saved pages
            - urls_queued: Remaining URLs in queue
            - errors: List of error messages encountered
            - metrics: Performance metrics (if enabled)
            
        Raises:
            BrowserCrawlerError: If browser is not initialized or critical error occurs
        """
        self.logger.info("=" * 60)
        self.logger.info(f"STARTING BROWSER CRAWL: {country_name}")
        self.logger.info("=" * 60)
        self.logger.info(f"Seed URLs: {len(seed_urls)}")
        for i, url in enumerate(seed_urls[:5], 1):
            self.logger.info(f"  {i}. {url}")
        if len(seed_urls) > 5:
            self.logger.info(f"  ... and {len(seed_urls) - 5} more URLs")
        
        # Check initialization
        if not self._crawler:
            error_msg = "Browser not initialized. Use context manager or call start() first."
            self.logger.error(f"❌ {error_msg}")
            raise BrowserCrawlerError(error_msg, error_type=BrowserCrawlerError.TYPE_NOT_INITIALIZED)
        
        if self._initialization_error:
            self.logger.error(f"❌ Previous initialization failed: {self._initialization_error}")
            raise BrowserCrawlerError(
                f"Browser initialization previously failed: {self._initialization_error}",
                error_type=BrowserCrawlerError.TYPE_INITIALIZATION
            )
        
        # Log crawl settings
        self.logger.info("-" * 40)
        self.logger.info(f"Max pages: {self.config.max_pages}")
        self.logger.info(f"Max depth: {self.config.max_depth}")
        self.logger.info(f"Delay between requests: {self.config.delay_between_requests}s")
        
        if self.config.enable_performance_monitoring:
            self.logger.info(f"Performance monitoring enabled. Initial memory: {get_current_memory_mb():.1f} MB")
        
        self.logger.info("-" * 40)
        
        try:
            # Run the crawl
            result = self._crawler.crawl_country(country_name, seed_urls, session_id=session_id, progress_callback=progress_callback)
            
            # Log statistics
            self._log_crawl_statistics(country_name, result)
            
            return result
            
        except BrowserCrawlerError:
            raise
        except Exception as e:
            error_str = str(e).lower()
            if 'thread' in error_str or 'cannot switch' in error_str:
                raise BrowserCrawlerError(
                    f"Threading error during crawl: {e}",
                    original_error=e,
                    error_type=BrowserCrawlerError.TYPE_THREADING
                )
            raise BrowserCrawlerError(
                f"Unexpected error during crawl: {e}",
                original_error=e,
                error_type=BrowserCrawlerError.TYPE_CRAWL
            )
    
    def _log_crawl_statistics(self, country: str, result: Dict) -> None:
        """Log comprehensive crawl statistics."""
        self.logger.info("=" * 60)
        self.logger.info(f"CRAWL COMPLETE: {country}")
        self.logger.info("=" * 60)
        self.logger.info(f"Results:")
        self.logger.info(f"  - Pages crawled: {result.get('pages_crawled', 0)}")
        self.logger.info(f"  - Pages saved: {result.get('pages_saved', 0)}")
        self.logger.info(f"  - URLs remaining: {result.get('urls_queued', 0)}")
        self.logger.info(f"  - Errors: {len(result.get('errors', []))}")
        
        # Log performance metrics if available
        metrics = result.get('metrics')
        if metrics:
            self.logger.info("-" * 40)
            self.logger.info("Performance Metrics:")
            self.logger.info(f"  Timing:")
            self.logger.info(f"    - Total duration: {metrics['timing']['total_duration_sec']}s")
            self.logger.info(f"    - Avg page load: {metrics['timing']['avg_page_load_sec']}s")
            self.logger.info(f"  Memory:")
            self.logger.info(f"    - Initial: {metrics['memory']['initial_mb']} MB")
            self.logger.info(f"    - Peak: {metrics['memory']['peak_mb']} MB")
            self.logger.info(f"    - Increase: {metrics['memory']['increase_mb']} MB")
            self.logger.info(f"  Performance:")
            self.logger.info(f"    - Rate: {metrics['performance']['pages_per_minute']} pages/min")
            self.logger.info(f"    - Success rate: {metrics['performance']['success_rate_percent']}%")
        
        # Log errors if any
        errors = result.get('errors', [])
        if errors:
            self.logger.info("-" * 40)
            self.logger.info(f"Errors ({len(errors)} total):")
            for i, error in enumerate(errors[:5], 1):
                self.logger.warning(f"  {i}. {error[:100]}...")
            if len(errors) > 5:
                self.logger.warning(f"  ... and {len(errors) - 5} more errors")
        
        self.logger.info("=" * 60)
    
    def get_last_metrics(self) -> Optional[Dict]:
        """
        Get the metrics from the last crawl session.
        
        Returns:
            Metrics dictionary or None if no metrics available
        """
        if self._crawler and hasattr(self._crawler, '_metrics') and self._crawler._metrics:
            return self._crawler._metrics.to_dict()
        return None
    
    # Legacy property for backward compatibility
    @property
    def browser(self):
        """Get the underlying browser instance (for backward compatibility)."""
        if self._crawler:
            return self._crawler.browser
        return None
    
    @property
    def visited(self):
        """Get visited URLs set (for backward compatibility)."""
        if self._crawler:
            return self._crawler.visited
        return set()
    
    @property
    def to_visit(self):
        """Get URLs queue (for backward compatibility)."""
        if self._crawler:
            return self._crawler.to_visit
        from collections import deque
        return deque()
