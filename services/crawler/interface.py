"""
Crawler Interface - INTERACTION LAYER

Provides clean APIs for interacting with the crawler.

INTERIOR Interface: Python API for service-to-service communication
EXTERIOR Interface: Used by UI, CLI, and external systems

Supports two crawler engines:
- Simple (HTTP requests) - Fast but may be blocked
- Browser (Playwright) - Slower but bypasses bot detection

IMPORTANT: Browser mode uses single-threaded sequential processing only.
Playwright's sync API is NOT thread-safe and cannot be used with ThreadPoolExecutor.
"""

from typing import List, Dict, Callable, Optional
import traceback

from services.crawler.engine import CrawlerEngine
from services.crawler.browser_engine import BrowserCrawlerEngine, BrowserCrawlerError
from services.crawler.repository import CrawlerRepository
from shared.logger import setup_logger
from shared.service_config import get_service_config


# Valid crawler modes
VALID_MODES = ('simple', 'browser')


def _is_threading_error(error: Exception) -> bool:
    """
    Check if an exception is related to threading issues.
    
    Args:
        error: The exception to check
        
    Returns:
        True if the error is threading-related
    """
    error_str = str(error).lower()
    return 'thread' in error_str or 'cannot switch' in error_str


def _is_playwright_error(error: Exception) -> bool:
    """
    Check if an exception is related to Playwright issues.
    
    Args:
        error: The exception to check
        
    Returns:
        True if the error is Playwright-related
    """
    error_str = str(error).lower()
    return 'playwright' in error_str or 'browser' in error_str or 'chromium' in error_str


def _convert_to_browser_error(error: Exception, context: str = "") -> BrowserCrawlerError:
    """
    Convert a generic exception to a BrowserCrawlerError with appropriate type.
    
    Args:
        error: The original exception
        context: Additional context about where the error occurred
        
    Returns:
        BrowserCrawlerError with appropriate error_type
    """
    error_str = str(error).lower()
    
    if _is_threading_error(error):
        return BrowserCrawlerError(
            f"Threading error{' ' + context if context else ''}: {error}. "
            "The browser crawler uses single-threaded processing to avoid this issue.",
            original_error=error,
            error_type="threading"
        )
    elif 'not installed' in error_str or 'import' in error_str:
        return BrowserCrawlerError(
            f"Playwright installation error{' ' + context if context else ''}: {error}. "
            "Please run: pip install playwright && playwright install chromium",
            original_error=error,
            error_type="installation"
        )
    elif _is_playwright_error(error):
        return BrowserCrawlerError(
            f"Playwright error{' ' + context if context else ''}: {error}",
            original_error=error,
            error_type="browser_launch"
        )
    else:
        return BrowserCrawlerError(
            f"Unexpected error{' ' + context if context else ''}: {type(error).__name__}: {error}",
            original_error=error,
            error_type="unexpected"
        )


class CrawlerService:
    """
    INTERIOR Interface: Service-to-Service API

    This is the clean Python API that other services use.
    Handles setup, configuration, and provides simple methods.
    
    IMPORTANT: Browser mode uses single-threaded sequential processing only.
    Playwright's sync API is NOT thread-safe.
    """

    def __init__(self, mode: Optional[str] = None):
        """
        Initialize crawler service with centralized configuration.

        Args:
            mode: Crawler mode - "simple" or "browser" (overrides config)
            
        Raises:
            ValueError: If mode is not valid
        """
        self.logger = setup_logger('crawler_service')

        # Load configuration from centralized system (DB > YAML defaults)
        config_loader = get_service_config()
        self.config = config_loader.get_crawler_config()

        # Validate and set mode
        if mode:
            if mode not in VALID_MODES:
                raise ValueError(f"Invalid crawler mode: {mode}. Must be one of: {VALID_MODES}")
            self.config['mode'] = mode

        # Initialize layers
        self.repo = CrawlerRepository()  # FUEL TRANSPORT

        # Choose engine based on mode
        self.mode = self._validate_mode(self.config.get('mode', 'simple'))
        
        if self.mode == 'browser':
            self.logger.info("🌐 Using Browser Crawler Engine (Playwright)")
            self.logger.info("   - Single-threaded sequential processing (thread-safe)")
            self.logger.info("   - Browser instance reuse for performance")
            self.engine = None  # Will be created in context manager
            self.engine_class = BrowserCrawlerEngine
        else:
            self.logger.info("⚡ Using Simple Crawler Engine (HTTP)")
            self.engine = CrawlerEngine(self.config, self.repo)  # ENGINE
            self.engine_class = None
    
    def _validate_mode(self, mode: str) -> str:
        """
        Validate and normalize crawler mode.
        
        Args:
            mode: Crawler mode string
            
        Returns:
            Validated mode string (lowercase)
        """
        if not mode:
            return 'simple'
        
        mode_lower = mode.lower().strip()
        
        if mode_lower not in VALID_MODES:
            self.logger.warning(f"Invalid mode '{mode}', defaulting to 'simple'")
            return 'simple'
        
        return mode_lower

    def crawl_country(self, country_name: str, seed_urls: List[str], session_id: Optional[str] = None) -> Dict:
        """
        Crawl a single country.

        Args:
            country_name: Country to crawl
            seed_urls: Starting URLs
            session_id: Optional session ID to associate with saved pages

        Returns:
            Crawl statistics dictionary with keys:
            - country: Country name
            - pages_crawled: Total pages attempted
            - pages_saved: Successfully saved pages
            - urls_queued: Remaining URLs in queue
            - errors: List of error messages (browser mode only)
            
        Raises:
            BrowserCrawlerError: If browser mode fails with clear error message
        """
        if self.mode == 'browser':
            # Use browser engine with context manager for proper resource management
            try:
                with BrowserCrawlerEngine(self.config, self.repo) as browser_engine:
                    return browser_engine.crawl_country(country_name, seed_urls, session_id=session_id)
            except BrowserCrawlerError:
                # Re-raise BrowserCrawlerError as-is (already has clear message)
                raise
            except Exception as e:
                # Convert unexpected errors to BrowserCrawlerError with appropriate type
                self.logger.error(f"Error in browser crawler: {e}")
                self.logger.debug(f"Traceback: {traceback.format_exc()}")
                raise _convert_to_browser_error(e, f"while crawling {country_name}")
        else:
            # Use simple HTTP engine
            return self.engine.crawl_country(country_name, seed_urls, session_id=session_id)

    def get_statistics(self) -> Dict:
        """Get overall crawling statistics"""
        return self.repo.get_stats()

    def get_session_stats(self, session_id: str) -> Dict:
        """Get statistics for a specific session"""
        return self.repo.get_session_stats(session_id)

    def get_sessions(self, limit: int = 50) -> List[Dict]:
        """Get list of recent crawl sessions"""
        return self.repo.get_sessions(limit=limit)

    def crawl_all_countries(self) -> List[Dict]:
        """
        Crawl all configured countries.

        Returns:
            List of crawl results for each country
            
        Note:
            For browser mode, each country is crawled in a separate browser session
            to ensure proper resource cleanup between countries.
        """
        results = []

        for country in self.config['countries']:
            try:
                result = self.crawl_country(
                    country['name'],
                    country['seed_urls']
                )
                results.append(result)

                # Reset engine for next country (only for simple mode)
                if self.mode == 'simple' and self.engine:
                    self.engine.reset()
                    
            except BrowserCrawlerError as e:
                # Log error but continue with other countries
                self.logger.error(f"Failed to crawl {country['name']}: {e.message}")
                results.append({
                    'country': country['name'],
                    'pages_crawled': 0,
                    'pages_saved': 0,
                    'urls_queued': 0,
                    'errors': [e.message],
                    'error_type': e.error_type
                })
            except Exception as e:
                # Convert to BrowserCrawlerError for consistent handling
                browser_error = _convert_to_browser_error(e, f"while crawling {country['name']}")
                self.logger.error(f"Unexpected error crawling {country['name']}: {browser_error.message}")
                results.append({
                    'country': country['name'],
                    'pages_crawled': 0,
                    'pages_saved': 0,
                    'urls_queued': 0,
                    'errors': [browser_error.message],
                    'error_type': browser_error.error_type
                })

        return results

    def get_crawled_pages(self, country: Optional[str] = None) -> List:
        """
        Get crawled pages.

        Args:
            country: Optional country filter

        Returns:
            List of CrawledPage objects
        """
        if country:
            return self.repo.get_pages_by_country(country)
        return self.repo.get_all_pages()

    def get_statistics(self) -> Dict:
        """
        Get crawling statistics.

        Returns:
            Statistics dictionary
        """
        pages = self.repo.get_all_pages()

        # Count by country
        by_country = {}
        for page in pages:
            by_country[page.country] = by_country.get(page.country, 0) + 1

        return {
            'total_pages': len(pages),
            'by_country': by_country,
            'countries': list(by_country.keys())
        }


class CrawlerController:
    """
    EXTERIOR Interface: UI/CLI Controller

    This is what the UI (Streamlit) and CLI interact with.
    Provides callback support for progress tracking.
    
    IMPORTANT: Browser mode uses single-threaded sequential processing only.
    Playwright's sync API is NOT thread-safe.
    
    Error Handling:
    - Threading errors are caught and converted to user-friendly messages
    - Playwright initialization failures provide clear installation instructions
    - All errors are logged with appropriate detail for debugging
    """

    def __init__(self, mode: Optional[str] = None):
        """
        Initialize controller with service.

        Args:
            mode: Crawler mode - "simple" or "browser"
            
        Raises:
            ValueError: If mode is not valid
            BrowserCrawlerError: If browser mode initialization fails
        """
        self.logger = setup_logger('crawler_controller')
        
        try:
            self.service = CrawlerService(mode=mode)
            self.mode = self.service.mode
        except BrowserCrawlerError:
            # Re-raise browser errors as-is
            raise
        except Exception as e:
            # Convert unexpected initialization errors
            self.logger.error(f"Failed to initialize crawler controller: {e}")
            self.logger.debug(f"Traceback: {traceback.format_exc()}")
            if mode == 'browser':
                raise _convert_to_browser_error(e, "during controller initialization")
            raise

    def crawl_with_progress(
        self,
        countries: List[Dict],
        session_id: Optional[str] = None,
        on_start: Optional[Callable] = None,
        on_page: Optional[Callable] = None,
        on_complete: Optional[Callable] = None,
        on_error: Optional[Callable] = None
    ) -> List[Dict]:
        """
        Crawl with progress callbacks for UI.

        Args:
            countries: List of {name, seed_urls}
            session_id: Optional session ID to associate with saved pages
            on_start: Called when starting a country
            on_page: Called after each page (page_num, total, title)
            on_complete: Called when country complete
            on_error: Called on error with (country_name, error_message)

        Returns:
            List of results
            
        Note:
            Error callbacks receive user-friendly error messages.
            Threading errors are automatically converted to clear messages.
        """
        results = []

        for country in countries:
            try:
                # Notify start
                if on_start:
                    on_start(country['name'])

                # Crawl
                result = self.service.crawl_country(
                    country['name'],
                    country['seed_urls'],
                    session_id=session_id
                )

                # Notify complete
                if on_complete:
                    on_complete(country['name'], result)

                results.append(result)

                # Reset for next country (only for simple mode)
                if self.service.mode == 'simple' and self.service.engine:
                    self.service.engine.reset()

            except BrowserCrawlerError as e:
                # Handle browser-specific errors with clear messages
                error_msg = e.message
                self.logger.error(f"Browser crawler error for {country['name']}: {error_msg}")
                self.logger.debug(f"Error type: {e.error_type}")
                if e.original_error:
                    self.logger.debug(f"Original error: {e.original_error}")
                
                if on_error:
                    on_error(country['name'], error_msg)
                    
                # Add failed result with error type for UI handling
                results.append({
                    'country': country['name'],
                    'pages_crawled': 0,
                    'pages_saved': 0,
                    'urls_queued': 0,
                    'errors': [error_msg],
                    'error_type': e.error_type
                })
                    
            except Exception as e:
                # Convert unexpected errors to user-friendly messages
                browser_error = _convert_to_browser_error(e, f"while crawling {country['name']}")
                error_msg = browser_error.message
                
                self.logger.error(f"Error crawling {country['name']}: {error_msg}")
                self.logger.debug(f"Traceback: {traceback.format_exc()}")
                
                if on_error:
                    on_error(country['name'], error_msg)
                    
                # Add failed result
                results.append({
                    'country': country['name'],
                    'pages_crawled': 0,
                    'pages_saved': 0,
                    'urls_queued': 0,
                    'errors': [error_msg],
                    'error_type': browser_error.error_type
                })

        return results

    def get_config(self) -> Dict:
        """Get current configuration"""
        return self.service.config

    def update_config(self, updates: Dict):
        """
        Update configuration.

        Args:
            updates: Configuration updates
        """
        self.service.config.update(updates)

    def validate_urls(self, urls: List[str]) -> Dict[str, bool]:
        """
        Validate URLs are accessible.

        Args:
            urls: List of URLs to check

        Returns:
            Dict of {url: is_valid}
        """
        results = {}
        import requests

        for url in urls:
            try:
                response = requests.head(url, timeout=5)
                results[url] = response.status_code < 400
            except:
                results[url] = False

        return results

    def get_statistics(self) -> Dict:
        """Get crawling statistics"""
        return self.service.get_statistics()


# Convenience functions for quick access

def crawl_country(country_name: str, seed_urls: List[str]) -> Dict:
    """
    Quick function to crawl a single country.

    Args:
        country_name: Country name
        seed_urls: Starting URLs

    Returns:
        Crawl result
    """
    service = CrawlerService()
    return service.crawl_country(country_name, seed_urls)


def crawl_all() -> List[Dict]:
    """
    Quick function to crawl all configured countries.

    Returns:
        List of crawl results
    """
    service = CrawlerService()
    return service.crawl_all_countries()
