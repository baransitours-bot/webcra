"""
Sync browser crawling implementation for Python < 3.13 or non-Windows.

Uses Playwright's sync API for straightforward sequential crawling.
"""

import time
import traceback
from collections import deque
from typing import Dict, List, Optional, Set

from shared.logger import setup_logger
from services.crawler.browser.config import BrowserConfig, get_browser_launch_args, get_stealth_headers
from services.crawler.browser.errors import BrowserCrawlerError
from services.crawler.browser.metrics import CrawlMetrics, get_current_memory_mb
from services.crawler.browser.page_processor import PageProcessor
from services.crawler.browser.retry import RetryHandler

# Import sync Playwright API
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from playwright.sync_api import Error as PlaywrightError


class SyncBrowserCrawler:
    """
    Sync browser crawler for Python < 3.13 or non-Windows platforms.
    
    Uses Playwright's sync API for straightforward sequential crawling.
    """
    
    def __init__(self, config: BrowserConfig, repository, logger=None):
        """
        Initialize sync crawler.
        
        Args:
            config: Browser configuration
            repository: Data access layer
            logger: Optional logger instance
        """
        self.config = config
        self.repo = repository
        self.logger = logger or setup_logger('sync_browser_crawler')
        self.page_processor = PageProcessor(config)
        self.retry_handler = RetryHandler(config, self.logger)
        
        # Browser instances
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._active_contexts: List[BrowserContext] = []
        
        # Crawl state
        self.visited: Set[str] = set()
        self.to_visit: deque = deque()
        
        # Metrics
        self._metrics: Optional[CrawlMetrics] = None
    
    def start_browser(self) -> None:
        """Start the browser using sync API."""
        init_start = time.time()
        
        try:
            self.logger.info("-" * 40)
            self.logger.info("STEP 1: Starting Playwright runtime...")
            playwright_start = time.time()
            self._playwright = sync_playwright().start()
            self.logger.info(f"✅ Playwright started ({time.time() - playwright_start:.2f}s)")
            
            self.logger.info("-" * 40)
            browser_type = self.config.browser_type
            self.logger.info(f"STEP 2: Launching {browser_type.capitalize()} browser...")
            self.logger.info(f"  - Headless mode: {self.config.headless}")

            browser_start = time.time()

            # Select browser engine based on config
            if browser_type == 'firefox':
                # Firefox is harder to detect as a bot
                self._browser = self._playwright.firefox.launch(
                    headless=self.config.headless,
                    timeout=self.config.browser_launch_timeout_ms,
                    # Firefox doesn't support all chromium args
                    firefox_user_prefs={
                        'dom.webdriver.enabled': False,
                        'useAutomationExtension': False,
                    }
                )
            elif browser_type == 'webkit':
                self._browser = self._playwright.webkit.launch(
                    headless=self.config.headless,
                    timeout=self.config.browser_launch_timeout_ms,
                )
            else:
                # Default: Chromium
                self._browser = self._playwright.chromium.launch(
                    headless=self.config.headless,
                    timeout=self.config.browser_launch_timeout_ms,
                    args=get_browser_launch_args()
                )
            self.logger.info(f"✅ {browser_type.capitalize()} browser launched ({time.time() - browser_start:.2f}s)")
            
            if self.config.enable_performance_monitoring:
                memory_mb = get_current_memory_mb()
                self.logger.info(f"  - Memory usage after launch: {memory_mb:.1f} MB")
            
            total_time = time.time() - init_start
            self.logger.info("-" * 40)
            self.logger.info(f"✅ BROWSER INITIALIZATION COMPLETE ({total_time:.2f}s)")
            self.logger.info("-" * 40)
            
        except PlaywrightError as e:
            error_str = str(e).lower()
            if 'thread' in error_str or 'cannot switch' in error_str:
                raise BrowserCrawlerError(
                    "Threading error during browser launch. Use single-threaded mode.",
                    original_error=e,
                    error_type=BrowserCrawlerError.TYPE_THREADING
                )
            raise BrowserCrawlerError(
                f"Playwright browser launch failed: {e}",
                original_error=e,
                error_type=BrowserCrawlerError.TYPE_BROWSER_LAUNCH
            )
        except ImportError as e:
            raise BrowserCrawlerError(
                "Playwright not installed. Run: pip install playwright && playwright install chromium",
                original_error=e,
                error_type=BrowserCrawlerError.TYPE_INSTALLATION
            )
        except Exception as e:
            raise BrowserCrawlerError(
                f"Failed to start browser: {e}",
                original_error=e,
                error_type=BrowserCrawlerError.TYPE_STARTUP
            )
    
    def stop_browser(self) -> None:
        """Stop the browser and cleanup resources."""
        errors = []
        
        # Close active contexts (only if browser is still connected)
        if self._browser and self._browser.is_connected():
            for context in self._active_contexts[:]:
                try:
                    context.close()
                    self._active_contexts.remove(context)
                except Exception as e:
                    errors.append(f"Context close: {e}")
        else:
            self._active_contexts.clear()
        
        # Close browser
        if self._browser:
            try:
                if self._browser.is_connected():
                    self._browser.close()
                    self.logger.info("Browser closed")
                else:
                    self.logger.debug("Browser already disconnected")
            except Exception as e:
                errors.append(f"Browser close: {e}")
            finally:
                self._browser = None
        
        # Stop Playwright
        if self._playwright:
            try:
                self._playwright.stop()
                self.logger.info("Playwright stopped")
            except Exception as e:
                errors.append(f"Playwright stop: {e}")
            finally:
                self._playwright = None
        
        if errors:
            self.logger.debug(f"Browser stop completed with {len(errors)} minor issues")
    
    @property
    def browser(self) -> Optional[Browser]:
        """Get the browser instance."""
        return self._browser
    
    def crawl_country(self, country_name: str, seed_urls: List[str], session_id: Optional[str] = None, progress_callback=None) -> Dict:
        """
        Crawl a country's website.
        
        Args:
            country_name: Country to crawl
            seed_urls: Starting URLs
            session_id: Optional UUID of crawl session
            progress_callback: Optional callback(pages_crawled, pages_saved, current_url)
            
        Returns:
            Crawl statistics dictionary
        """
        # Initialize state
        self.visited.clear()
        self.to_visit.clear()
        
        for url in seed_urls:
            self.to_visit.append((url, 0))
        
        # Initialize metrics
        if self.config.enable_performance_monitoring:
            self._metrics = CrawlMetrics()
            self._metrics.start_time = time.time()
            self._metrics.initial_memory_mb = get_current_memory_mb()
            self._metrics.peak_memory_mb = self._metrics.initial_memory_mb
        
        # Run the crawl
        result = self._crawl_all_pages(country_name, session_id, progress_callback)
        
        # Finalize metrics
        if self._metrics:
            self._metrics.end_time = time.time()
            self._metrics.final_memory_mb = get_current_memory_mb()
            result['metrics'] = self._metrics.to_dict()
        
        return result
    
    def _crawl_all_pages(self, country_name: str, session_id: Optional[str] = None, progress_callback=None) -> Dict:
        """
        Crawl all pages in the queue.

        Args:
            country_name: Country being crawled
            session_id: Optional UUID of crawl session
            progress_callback: Optional progress callback

        Returns:
            Crawl statistics dictionary
        """
        pages_crawled = 0
        pages_saved = 0
        pages_skipped = 0
        errors = []
        
        consecutive_failures = 0
        MAX_CONSECUTIVE_FAILURES = 5
        
        context = None
        try:
            # Create browser context
            context = self._create_context()
            self._active_contexts.append(context)
            
            self.logger.info("-" * 40)
            self.logger.info(f"Starting page processing for {country_name}")
            self.logger.info(f"Initial queue size: {len(self.to_visit)} URLs")
            self.logger.info("-" * 40)
            
            while self.to_visit and pages_crawled < self.config.max_pages:
                # Update memory tracking
                if self._metrics and pages_crawled % 10 == 0:
                    current_mem = get_current_memory_mb()
                    if current_mem > self._metrics.peak_memory_mb:
                        self._metrics.peak_memory_mb = current_mem
                
                # Check consecutive failures
                if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                    error_msg = f"Too many consecutive failures ({consecutive_failures}). Stopping."
                    self.logger.error(f"❌ {error_msg}")
                    errors.append(error_msg)
                    break
                
                url, depth = self.to_visit.popleft()
                
                # Skip if visited or too deep
                if url in self.visited:
                    continue
                if depth > self.config.max_depth:
                    continue
                
                try:
                    if progress_callback:
                        progress_callback(pages_crawled, pages_saved, url)

                    page_start = time.time()
                    
                    # Crawl with retry - capture variables explicitly
                    _context = context
                    _url = url
                    _country = country_name
                    _depth = depth
                    
                    page_data = self.retry_handler.execute_with_retry(
                        operation=lambda ctx=_context, u=_url, c=_country, d=_depth: self._crawl_page(ctx, u, c, d),
                        url=url
                    )
                    
                    page_duration = time.time() - page_start
                    
                    if page_data:
                        # Save page
                        try:
                            save_start = time.time()
                            self.repo.save_page(page_data, session_id=session_id)
                            save_duration = time.time() - save_start
                            
                            pages_saved += 1
                            consecutive_failures = 0
                            
                            # Add new links
                            new_links = 0
                            for link in page_data.metadata.get('links', []):
                                if link not in self.visited:
                                    self.to_visit.append((link, depth + 1))
                                    new_links += 1
                            
                            self.logger.info(
                                f"✓ [{pages_saved}] Saved: {page_data.title[:50]}... "
                                f"(load: {page_duration:.2f}s, save: {save_duration:.3f}s, "
                                f"+{new_links} links)"
                            )
                            
                            if self._metrics:
                                self._metrics.pages_successful += 1
                                self._metrics.page_load_times.append(page_duration)
                                self._metrics.total_page_load_time += page_duration
                                
                        except Exception as e:
                            error_msg = f"Failed to save {url}: {e}"
                            self.logger.error(f"❌ {error_msg}")
                            errors.append(error_msg)
                            consecutive_failures += 1
                            if self._metrics:
                                self._metrics.pages_failed += 1
                    else:
                        pages_skipped += 1
                        if self._metrics:
                            self._metrics.pages_skipped += 1
                
                except BrowserCrawlerError as e:
                    error_msg = f"Browser error on {url}: {e.message}"
                    self.logger.error(f"❌ {error_msg}")
                    errors.append(error_msg)
                    consecutive_failures += 1
                    
                    if self._metrics:
                        self._metrics.pages_failed += 1
                    
                    if e.should_stop_crawl:
                        self.logger.error("❌ Critical error. Stopping crawl.")
                        break
                
                except Exception as e:
                    error_msg = f"Error crawling {url}: {type(e).__name__}: {e}"
                    self.logger.warning(f"⚠️ {error_msg}")
                    errors.append(error_msg)
                    consecutive_failures += 1
                    
                    if self._metrics:
                        self._metrics.pages_failed += 1
                
                self.visited.add(url)
                pages_crawled += 1
                
                if self._metrics:
                    self._metrics.pages_attempted += 1
                
                # Rate limiting
                time.sleep(self.config.delay_between_requests)
        
        except Exception as e:
            error_msg = f"Critical error: {type(e).__name__}: {e}"
            self.logger.error(f"❌ {error_msg}")
            self.logger.error(traceback.format_exc())
            errors.append(error_msg)
        
        finally:
            if context:
                try:
                    if context in self._active_contexts:
                        self._active_contexts.remove(context)
                    # Only close if browser is still open
                    if self._browser and self._browser.is_connected():
                        context.close()
                        self.logger.info("Browser context closed successfully")
                    else:
                        self.logger.debug("Browser already closed, skipping context close")
                except Exception as e:
                    self.logger.debug(f"Context close skipped: {e}")
        
        self.logger.info("-" * 40)
        self.logger.info(f"Page processing complete:")
        self.logger.info(f"  - Crawled: {pages_crawled}")
        self.logger.info(f"  - Saved: {pages_saved}")
        self.logger.info(f"  - Skipped: {pages_skipped}")
        self.logger.info(f"  - Errors: {len(errors)}")
        self.logger.info(f"  - Remaining: {len(self.to_visit)}")
        
        return {
            'country': country_name,
            'pages_crawled': pages_crawled,
            'pages_saved': pages_saved,
            'urls_queued': len(self.to_visit),
            'errors': errors
        }
    
    def _create_context(self) -> BrowserContext:
        """Create a browser context with optimal settings."""
        context_start = time.time()
        self.logger.info("Creating browser context...")

        try:
            # Get stealth headers if stealth mode is enabled
            extra_headers = get_stealth_headers() if self.config.stealth_mode else {}

            # Build context options
            context_options = {
                'viewport': {'width': 1920, 'height': 1080},
                'user_agent': self.config.user_agent,
                'ignore_https_errors': True,
                'java_script_enabled': True,
                'bypass_csp': True,
                'extra_http_headers': extra_headers,
                'device_scale_factor': 1,
                'is_mobile': False,
                'has_touch': False,
                'locale': 'en-US',
                'timezone_id': 'America/New_York',
            }

            # Add proxy if configured
            proxy_config = self.config.proxy_config
            if proxy_config:
                context_options['proxy'] = proxy_config
                self.logger.info(f"  - Proxy: {proxy_config['server']}")

            context = self._browser.new_context(**context_options)

            if self.config.stealth_mode:
                self.logger.info("  - Stealth mode: ON (headers, locale, timezone)")

            # Set up resource blocking (disabled when stealth mode requires it)
            should_block = self.config.block_resources and not self.config.disable_resource_blocking_for_stealth
            if should_block:
                blocked_types = ['image', 'font', 'media']
                if self.config.block_stylesheets:
                    blocked_types.append('stylesheet')
                
                self.logger.debug(f"  - Setting up resource blocking for: {blocked_types}")
                
                def route_handler(route):
                    try:
                        if route.request.resource_type in blocked_types:
                            route.abort()
                        else:
                            route.continue_()
                    except Exception as e:
                        self.logger.warning(f"Route handler error: {e}")
                        try:
                            route.continue_()
                        except:
                            pass
                
                context.route("**/*", route_handler)
            
            self.logger.info(f"✅ Context created ({time.time() - context_start:.2f}s)")
            
            if self._metrics:
                self._metrics.context_creation_time += time.time() - context_start
                self._metrics.contexts_created += 1
            
            return context
            
        except PlaywrightError as e:
            error_str = str(e).lower()
            if 'thread' in error_str:
                raise BrowserCrawlerError(
                    "Threading error during context creation.",
                    original_error=e,
                    error_type=BrowserCrawlerError.TYPE_THREADING
                )
            raise BrowserCrawlerError(
                f"Failed to create browser context: {e}",
                original_error=e,
                error_type=BrowserCrawlerError.TYPE_CONTEXT_CREATION
            )
    
    def _crawl_page(
        self, 
        context: BrowserContext, 
        url: str, 
        country: str, 
        depth: int
    ) -> Optional:
        """
        Crawl a single page.
        
        Args:
            context: Browser context
            url: URL to crawl
            country: Country name
            depth: Crawl depth
            
        Returns:
            CrawledPage or None
        """
        page = None
        page_start = time.time()
        
        try:
            self.logger.debug(f"[Page] Starting crawl (depth {depth}): {url[:80]}...")
            
            # Create page
            try:
                page = context.new_page()
            except PlaywrightError as e:
                error_str = str(e).lower()
                if 'thread' in error_str:
                    raise BrowserCrawlerError(
                        f"Threading error creating page for {url}",
                        original_error=e,
                        error_type=BrowserCrawlerError.TYPE_THREADING
                    )
                raise
            
            # Navigate
            try:
                nav_start = time.time()
                page.goto(url, wait_until='domcontentloaded', timeout=self.config.page_timeout_ms)
                navigation_time = time.time() - nav_start
                self.logger.debug(f"  - Navigation complete ({navigation_time:.2f}s)")
            except PlaywrightError as e:
                error_str = str(e).lower()
                if 'timeout' in error_str:
                    self.logger.warning(f"⚠️ Timeout loading {url}")
                    return None
                elif 'thread' in error_str:
                    raise BrowserCrawlerError(
                        f"Threading error navigating to {url}",
                        original_error=e,
                        error_type=BrowserCrawlerError.TYPE_THREADING
                    )
                elif 'target page, context or browser has been closed' in error_str:
                    raise BrowserCrawlerError(
                        "Browser context closed during navigation",
                        original_error=e,
                        error_type=BrowserCrawlerError.TYPE_CONTEXT_CLOSED
                    )
                elif 'net::' in error_str or 'err_' in error_str:
                    self.logger.warning(f"⚠️ Network error for {url}: {e}")
                    return None
                else:
                    self.logger.warning(f"⚠️ Navigation error for {url}: {e}")
                    return None
            
            # Smart wait
            self._smart_wait(page, url)
            
            # Get content
            content_start = time.time()
            try:
                html_content = page.content()
            except PlaywrightError as e:
                error_str = str(e).lower()
                if 'thread' in error_str:
                    raise BrowserCrawlerError(
                        f"Threading error getting content from {url}",
                        original_error=e,
                        error_type=BrowserCrawlerError.TYPE_THREADING
                    )
                self.logger.warning(f"⚠️ Failed to get content from {url}: {e}")
                return None
            
            content_extraction_time = time.time() - content_start
            
            # Process page
            page_data = self.page_processor.process_html(
                html_content=html_content,
                url=url,
                country=country,
                depth=depth,
                navigation_time=navigation_time,
                content_extraction_time=content_extraction_time
            )
            
            if page_data:
                self.logger.debug(f"  - Page complete ({time.time() - page_start:.2f}s)")
            
            return page_data
            
        except BrowserCrawlerError:
            raise
        except Exception as e:
            error_str = str(e).lower()
            if 'thread' in error_str:
                raise BrowserCrawlerError(
                    f"Threading error while crawling {url}",
                    original_error=e,
                    error_type=BrowserCrawlerError.TYPE_THREADING
                )
            self.logger.error(f"❌ Failed to crawl {url}: {type(e).__name__}: {e}")
            return None
        finally:
            if page:
                try:
                    page.close()
                except Exception as e:
                    self.logger.warning(f"Error closing page: {e}")
    
    def _smart_wait(self, page: Page, url: str) -> None:
        """Smart waiting strategy for dynamic content."""
        if not self.config.smart_wait_enabled:
            try:
                page.wait_for_timeout(self.config.dynamic_wait_ms)
            except PlaywrightError:
                pass
            return

        wait_start = time.time()

        # Try network idle first
        try:
            page.wait_for_load_state(
                'networkidle',
                timeout=min(self.config.dynamic_wait_ms, 3000)
            )
            self.logger.debug(f"  - Network idle ({time.time() - wait_start:.2f}s)")
        except PlaywrightError:
            pass

        # Detect bot challenges (Cloudflare, CAPTCHA, etc.)
        try:
            challenge_detected = page.evaluate('''() => {
                const body = document.body?.innerText.toLowerCase() || '';
                return ['checking your browser', 'please wait', 'security check',
                        'just a moment', 'verifying', 'ddos protection'].some(s => body.includes(s));
            }''')

            if challenge_detected:
                self.logger.info("Bot challenge detected, waiting for resolution...")
                page.wait_for_timeout(self.config.extended_wait_for_challenges)
                self.logger.debug(f"  - Extended wait for challenge ({self.config.extended_wait_for_challenges}ms)")
                return
        except PlaywrightError:
            pass

        # Fall back to DOM content loaded
        try:
            page.wait_for_load_state('domcontentloaded', timeout=1000)
        except PlaywrightError:
            pass

        # Brief additional wait
        remaining = max(0, self.config.dynamic_wait_ms - int((time.time() - wait_start) * 1000))
        if remaining > 100:
            try:
                page.wait_for_timeout(min(remaining, 500))
            except PlaywrightError:
                pass

        self.logger.debug(f"  - Smart wait complete ({time.time() - wait_start:.2f}s)")
