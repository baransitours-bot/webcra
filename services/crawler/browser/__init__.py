"""
Browser Crawler Engine - Modular Architecture

This package provides browser-based web crawling using Playwright.
It's organized into separate modules for better maintainability:

- engine.py: Main BrowserCrawlerEngine class (public interface)
- async_crawler.py: Async crawling implementation for Python 3.13+
- sync_crawler.py: Sync crawling implementation for older Python
- page_processor.py: Page content extraction and parsing
- context_manager.py: Browser context lifecycle management
- metrics.py: Performance metrics and monitoring
- errors.py: Custom exception classes
- config.py: Configuration and browser arguments
"""

from services.crawler.browser.engine import BrowserCrawlerEngine
from services.crawler.browser.errors import BrowserCrawlerError
from services.crawler.browser.metrics import CrawlMetrics

__all__ = ['BrowserCrawlerEngine', 'BrowserCrawlerError', 'CrawlMetrics']
