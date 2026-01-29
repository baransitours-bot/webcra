"""
Async browser crawling implementation for Python 3.13+ on Windows.

Uses Playwright's async API with a dedicated thread that maintains
a persistent event loop for the entire browser lifecycle.
"""

import asyncio
import sys
import time
import traceback
import threading
import queue
from collections import deque
from typing import Dict, List, Optional, Set, Any, Callable

from shared.logger import setup_logger
from services.crawler.browser.config import BrowserConfig, get_browser_launch_args, get_stealth_headers
from services.crawler.browser.errors import BrowserCrawlerError
from services.crawler.browser.metrics import CrawlMetrics, get_current_memory_mb
from services.crawler.browser.page_processor import PageProcessor

# Import async Playwright API
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from playwright.async_api import Error as PlaywrightError


class PersistentEventLoopThread(threading.Thread):
    """
    Thread with a persistent event loop for Playwright operations.
    
    The event loop stays alive for the entire lifetime of the thread,
    ensuring all Playwright objects remain valid.
    """
    
    def __init__(self, logger):
        super().__init__(daemon=True, name="PlaywrightThread")
        self.logger = logger
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._started = threading.Event()
        self._stop_requested = threading.Event()
        
    def run(self):
        """Thread main - creates and runs the event loop."""
        # Create ProactorEventLoop for Windows
        if sys.platform == 'win32':
            self._loop = asyncio.ProactorEventLoop()
        else:
            self._loop = asyncio.new_event_loop()
        
        asyncio.set_event_loop(self._loop)
        
        # Signal that we're ready
        self._started.set()
        
        # Run until stop is requested
        try:
            self._loop.run_forever()
        finally:
            try:
                self._loop.close()
            except Exception:
                pass
            self._loop = None
    
    def run_coroutine(self, coro) -> Any:
        """
        Run a coroutine in the persistent event loop.
        
        Args:
            coro: Coroutine to run
            
        Returns:
            Result of the coroutine
        """
        if not self._started.is_set():
            raise RuntimeError("Thread not started")
        
        if self._loop is None:
            raise RuntimeError("Event loop is None")
        
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result(timeout=120)  # 2 minute timeout
    
    def stop(self):
        """Signal the thread to stop."""
        self._stop_requested.set()
        if self._loop and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)
    
    def wait_started(self, timeout=10):
        """Wait for the thread to start and loop to be ready."""
        if not self._started.wait(timeout):
            return False
        
        # Wait a bit for the loop to actually start running
        import time
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self._loop is not None and self._loop.is_running():
                return True
            time.sleep(0.01)
        
        return self._loop is not None and self._loop.is_running()


class AsyncBrowserCrawler:
    """
    Async browser crawler for Python 3.13+ on Windows.
    
    Uses a dedicated thread with a persistent event loop to ensure
    all Playwright operations happen in the same context.
    """
    
    def __init__(self, config: BrowserConfig, repository, logger=None):
        self.config = config
        self.repo = repository
        self.logger = logger or setup_logger('async_browser_crawler')
        self.page_processor = PageProcessor(config)
        
        # Browser instances (managed in dedicated thread)
        self._playwright = None
        self._browser: Optional[Browser] = None
        
        # Dedicated thread for async operations
        self._thread: Optional[PersistentEventLoopThread] = None
        
        # Crawl state
        self.visited: Set[str] = set()
        self.to_visit: deque = deque()
        
        # Metrics
        self._metrics: Optional[CrawlMetrics] = None
    
    def start_browser(self) -> None:
        """Start the browser using async API in a dedicated thread."""
        self.logger.info("-" * 40)
        self.logger.info("STEP 1: Starting Playwright runtime (async mode for Python 3.13)...")
        
        # Start the dedicated thread
        self._thread = PersistentEventLoopThread(self.logger)
        self._thread.start()
        
        if not self._thread.wait_started(timeout=10):
            raise BrowserCrawlerError(
                "Failed to start Playwright thread",
                error_type=BrowserCrawlerError.TYPE_STARTUP
            )
        
        async def _async_start():
            playwright_start = time.time()
            playwright = await async_playwright().start()
            self.logger.info(f"✅ Playwright started ({time.time() - playwright_start:.2f}s)")

            self.logger.info("-" * 40)
            browser_type = self.config.browser_type
            self.logger.info(f"STEP 2: Launching {browser_type.capitalize()} browser...")
            self.logger.info(f"  - Headless mode: {self.config.headless}")

            browser_start = time.time()

            # Select browser engine based on config
            if browser_type == 'firefox':
                browser = await playwright.firefox.launch(
                    headless=self.config.headless,
                    timeout=self.config.browser_launch_timeout_ms,
                    firefox_user_prefs={
                        'dom.webdriver.enabled': False,
                        'useAutomationExtension': False,
                    }
                )
            elif browser_type == 'webkit':
                browser = await playwright.webkit.launch(
                    headless=self.config.headless,
                    timeout=self.config.browser_launch_timeout_ms,
                )
            else:
                browser = await playwright.chromium.launch(
                    headless=self.config.headless,
                    timeout=self.config.browser_launch_timeout_ms,
                    args=get_browser_launch_args()
                )
            self.logger.info(f"✅ {browser_type.capitalize()} browser launched ({time.time() - browser_start:.2f}s)")

            return playwright, browser
        
        try:
            self._playwright, self._browser = self._thread.run_coroutine(_async_start())
            
            if self.config.enable_performance_monitoring:
                memory_mb = get_current_memory_mb()
                self.logger.info(f"  - Memory usage after launch: {memory_mb:.1f} MB")
                
        except Exception as e:
            self._cleanup_thread()
            error_str = str(e).lower()
            if 'notimplementederror' in error_str or 'subprocess' in error_str:
                raise BrowserCrawlerError(
                    "Failed to start browser due to Python 3.13 asyncio compatibility issue.",
                    original_error=e,
                    error_type=BrowserCrawlerError.TYPE_PYTHON313_COMPAT
                )
            raise BrowserCrawlerError(
                f"Failed to start browser: {e}",
                original_error=e,
                error_type=BrowserCrawlerError.TYPE_STARTUP
            )
    
    def _cleanup_thread(self):
        """Clean up the dedicated thread."""
        if self._thread:
            self._thread.stop()
            self._thread.join(timeout=5)
            self._thread = None
    
    def stop_browser(self) -> None:
        """Stop the browser and cleanup resources."""
        if not self._thread:
            return
        
        async def _async_stop():
            if self._browser:
                try:
                    await self._browser.close()
                    self.logger.info("Browser closed")
                except Exception as e:
                    self.logger.warning(f"Error closing browser: {e}")
            
            if self._playwright:
                try:
                    await self._playwright.stop()
                    self.logger.info("Playwright stopped")
                except Exception as e:
                    self.logger.warning(f"Error stopping Playwright: {e}")
        
        try:
            self._thread.run_coroutine(_async_stop())
        except Exception as e:
            self.logger.warning(f"Error during async cleanup: {e}")
        finally:
            self._browser = None
            self._playwright = None
            self._cleanup_thread()
    
    @property
    def browser(self) -> Optional[Browser]:
        """Get the browser instance."""
        return self._browser
    
    def crawl_country(self, country_name: str, seed_urls: List[str], session_id: Optional[str] = None, progress_callback=None) -> Dict:
        """Crawl a country's website."""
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
        
        # Run the crawl in the dedicated thread
        result = self._thread.run_coroutine(
            self._crawl_all_pages(country_name, session_id, progress_callback)
        )
        
        # Finalize metrics
        if self._metrics:
            self._metrics.end_time = time.time()
            self._metrics.final_memory_mb = get_current_memory_mb()
            result['metrics'] = self._metrics.to_dict()
        
        return result
    
    async def _crawl_all_pages(self, country_name: str, session_id: Optional[str] = None, progress_callback=None) -> Dict:
        """Async method to crawl all pages."""
        pages_crawled = 0
        pages_saved = 0
        pages_skipped = 0
        errors = []
        
        consecutive_failures = 0
        MAX_CONSECUTIVE_FAILURES = 5
        
        context = None
        try:
            # Create browser context
            context = await self._create_context()
            
            self.logger.info("-" * 40)
            self.logger.info(f"Starting page processing for {country_name}")
            self.logger.info(f"Initial queue size: {len(self.to_visit)} URLs")
            self.logger.info("-" * 40)
            
            while self.to_visit and pages_crawled < self.config.max_pages:
                if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                    error_msg = f"Too many consecutive failures ({consecutive_failures}). Stopping."
                    self.logger.error(f"❌ {error_msg}")
                    errors.append(error_msg)
                    break
                
                url, depth = self.to_visit.popleft()
                
                if url in self.visited:
                    continue
                if depth > self.config.max_depth:
                    continue
                
                try:
                    if progress_callback:
                        progress_callback(pages_crawled, pages_saved, url)

                    page_start = time.time()
                    page_data = await self._crawl_page(context, url, country_name, depth)
                    page_duration = time.time() - page_start
                    
                    if page_data:
                        try:
                            save_start = time.time()
                            self.repo.save_page(page_data, session_id=session_id)
                            save_duration = time.time() - save_start
                            
                            pages_saved += 1
                            consecutive_failures = 0
                            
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
                await asyncio.sleep(self.config.delay_between_requests)
        
        except Exception as e:
            error_msg = f"Critical error: {type(e).__name__}: {e}"
            self.logger.error(f"❌ {error_msg}")
            self.logger.error(traceback.format_exc())
            errors.append(error_msg)
        
        finally:
            if context:
                try:
                    await context.close()
                    self.logger.info("Browser context closed successfully")
                except Exception as e:
                    self.logger.warning(f"Error closing context: {e}")
        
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
    
    async def _create_context(self) -> BrowserContext:
        """Create a browser context with optimal settings."""
        context_start = time.time()
        self.logger.info("Creating browser context (async mode)...")

        if not self._browser:
            raise BrowserCrawlerError(
                "Browser is None when creating context",
                error_type=BrowserCrawlerError.TYPE_NOT_INITIALIZED
            )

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

        context = await self._browser.new_context(**context_options)

        if self.config.stealth_mode:
            self.logger.info("  - Stealth mode: ON (headers, locale, timezone)")

        # Set up resource blocking (disabled when stealth mode requires it)
        should_block = self.config.block_resources and not self.config.disable_resource_blocking_for_stealth
        if should_block:
            blocked_types = ['image', 'font', 'media']
            if self.config.block_stylesheets:
                blocked_types.append('stylesheet')
            
            async def route_handler(route):
                if route.request.resource_type in blocked_types:
                    await route.abort()
                else:
                    await route.continue_()
            
            await context.route("**/*", route_handler)
        
        self.logger.info(f"✅ Context created ({time.time() - context_start:.2f}s)")
        
        if self._metrics:
            self._metrics.context_creation_time += time.time() - context_start
            self._metrics.contexts_created += 1
        
        return context
    
    async def _crawl_page(self, context: BrowserContext, url: str, country: str, depth: int) -> Optional:
        """Crawl a single page."""
        page = None
        page_start = time.time()
        
        try:
            self.logger.debug(f"[Page] Starting crawl (depth {depth}): {url[:80]}...")
            
            page = await context.new_page()
            
            try:
                nav_start = time.time()
                await page.goto(url, wait_until='domcontentloaded', timeout=self.config.page_timeout_ms)
                navigation_time = time.time() - nav_start
                self.logger.debug(f"  - Navigation complete ({navigation_time:.2f}s)")
            except Exception as e:
                error_str = str(e).lower()
                if 'timeout' in error_str:
                    self.logger.warning(f"⚠️ Timeout loading {url}")
                    return None
                else:
                    self.logger.warning(f"⚠️ Navigation error for {url}: {e}")
                    return None
            
            # Smart wait
            await self._smart_wait(page)
            
            # Get content
            content_start = time.time()
            html_content = await page.content()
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
            self.logger.error(f"❌ Failed to crawl {url}: {type(e).__name__}: {e}")
            return None
        finally:
            if page:
                try:
                    await page.close()
                except Exception as e:
                    self.logger.warning(f"Error closing page: {e}")
    
    async def _smart_wait(self, page: Page) -> None:
        """Smart waiting strategy for dynamic content."""
        if not self.config.smart_wait_enabled:
            await page.wait_for_timeout(self.config.dynamic_wait_ms)
            return

        wait_start = time.time()

        try:
            await page.wait_for_load_state('networkidle', timeout=min(self.config.dynamic_wait_ms, 3000))
            self.logger.debug(f"  - Network idle ({time.time() - wait_start:.2f}s)")
        except Exception:
            pass

        # Detect bot challenges (Cloudflare, CAPTCHA, etc.)
        try:
            challenge_detected = await page.evaluate('''() => {
                const body = document.body?.innerText.toLowerCase() || '';
                return ['checking your browser', 'please wait', 'security check',
                        'just a moment', 'verifying', 'ddos protection'].some(s => body.includes(s));
            }''')

            if challenge_detected:
                self.logger.info("Bot challenge detected, waiting for resolution...")
                await page.wait_for_timeout(self.config.extended_wait_for_challenges)
                self.logger.debug(f"  - Extended wait for challenge ({self.config.extended_wait_for_challenges}ms)")
                return
        except Exception:
            pass

        try:
            await page.wait_for_load_state('domcontentloaded', timeout=1000)
        except Exception:
            pass

        remaining = max(0, self.config.dynamic_wait_ms - int((time.time() - wait_start) * 1000))
        if remaining > 100:
            await page.wait_for_timeout(min(remaining, 500))

        self.logger.debug(f"  - Smart wait complete ({time.time() - wait_start:.2f}s)")
