"""
Browser Crawler Engine - Backward Compatibility Module

This module provides backward compatibility by re-exporting from the new
modular browser package structure.

The actual implementation is now in:
- services/crawler/browser/engine.py - Main engine class
- services/crawler/browser/async_crawler.py - Async implementation
- services/crawler/browser/sync_crawler.py - Sync implementation
- services/crawler/browser/page_processor.py - Content extraction
- services/crawler/browser/metrics.py - Performance metrics
- services/crawler/browser/errors.py - Custom exceptions
- services/crawler/browser/config.py - Configuration
- services/crawler/browser/retry.py - Retry logic

Usage (unchanged):
    from services.crawler.browser_engine import BrowserCrawlerEngine
    
    with BrowserCrawlerEngine(config, repository) as engine:
        result = engine.crawl_country("Germany", ["https://example.com"])
"""

# Re-export everything from the new modular structure
from services.crawler.browser import (
    BrowserCrawlerEngine,
    BrowserCrawlerError,
    CrawlMetrics,
)

# For any code that imports these directly
__all__ = [
    'BrowserCrawlerEngine',
    'BrowserCrawlerError', 
    'CrawlMetrics',
]
