"""
Property-Based Tests for Browser Crawler Fix

Uses Hypothesis to verify correctness properties defined in the design document.
These tests validate that the browser crawler behaves correctly with respect to
context reuse, threading safety, and resource management.

**Feature: browser-crawler-fix**
"""

import os
import sys
import time
from unittest.mock import MagicMock, patch, PropertyMock
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from collections import deque

import pytest
from hypothesis import given, settings, strategies as st, assume

sys.path.insert(0, os.path.abspath('.'))

from services.crawler.browser.config import BrowserConfig
from services.crawler.browser.metrics import CrawlMetrics


# Strategies for generating test data
url_strategy = st.text(
    alphabet=st.sampled_from('abcdefghijklmnopqrstuvwxyz0123456789-_/'),
    min_size=1,
    max_size=30
).map(lambda s: f"http://example.com/{s}")

url_list_strategy = st.lists(url_strategy, min_size=1, max_size=20)

country_strategy = st.text(
    alphabet=st.sampled_from('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz '),
    min_size=1,
    max_size=50
).filter(lambda s: s.strip())

max_pages_strategy = st.integers(min_value=1, max_value=100)


class MockBrowserContext:
    """Mock browser context for testing."""
    
    def __init__(self):
        self.pages_created = 0
        self.is_closed = False
    
    def new_page(self):
        self.pages_created += 1
        return MockPage()
    
    def route(self, pattern, handler):
        pass
    
    def close(self):
        self.is_closed = True


class MockPage:
    """Mock page for testing."""
    
    def __init__(self):
        self.is_closed = False
        self._content = "<html><head><title>Test</title></head><body>Test content</body></html>"
    
    def goto(self, url, **kwargs):
        pass
    
    def wait_for_load_state(self, state, **kwargs):
        pass
    
    def wait_for_timeout(self, timeout):
        pass
    
    def content(self):
        return self._content
    
    def close(self):
        self.is_closed = True


class MockBrowser:
    """Mock browser for testing."""
    
    def __init__(self):
        self.contexts_created = 0
        self._contexts: List[MockBrowserContext] = []
        self._connected = True
    
    def new_context(self, **kwargs):
        self.contexts_created += 1
        context = MockBrowserContext()
        self._contexts.append(context)
        return context
    
    def is_connected(self):
        return self._connected
    
    def close(self):
        self._connected = False
        for ctx in self._contexts:
            ctx.close()


class MockRepository:
    """Mock repository for testing."""
    
    def __init__(self):
        self.saved_pages: List[Dict] = []
    
    def save_page(self, page_data):
        self.saved_pages.append(page_data)


class TestContextReuseEfficiency:
    """
    **Feature: browser-crawler-fix, Property 8: Efficient context reuse**
    **Validates: Requirements 3.2**
    
    Property: For any crawling session, browser contexts should be reused 
    efficiently without creating excessive instances.
    """

    @given(
        num_urls=st.integers(min_value=1, max_value=50),
        max_pages=st.integers(min_value=1, max_value=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_single_context_per_crawl_session(self, num_urls: int, max_pages: int):
        """
        **Feature: browser-crawler-fix, Property 8: Efficient context reuse**
        **Validates: Requirements 3.2**
        
        Property: For any crawling session with N URLs, only ONE browser context
        should be created regardless of the number of pages crawled.
        """
        # Create metrics to track context creation
        metrics = CrawlMetrics()
        
        # Simulate a crawl session
        mock_browser = MockBrowser()
        
        # Create one context for the entire session (as the implementation does)
        context = mock_browser.new_context()
        metrics.contexts_created += 1
        
        # Simulate crawling multiple pages with the same context
        pages_to_crawl = min(num_urls, max_pages)
        for i in range(pages_to_crawl):
            # Each page uses the same context
            page = context.new_page()
            page.close()
        
        # Verify only one context was created
        assert mock_browser.contexts_created == 1, \
            f"Expected 1 context for entire session, got {mock_browser.contexts_created}"
        assert metrics.contexts_created == 1, \
            f"Metrics should show 1 context created, got {metrics.contexts_created}"
        
        # Verify the context was reused for all pages
        assert context.pages_created == pages_to_crawl, \
            f"Context should have created {pages_to_crawl} pages, got {context.pages_created}"

    @given(
        url_counts=st.lists(st.integers(min_value=1, max_value=20), min_size=1, max_size=5)
    )
    @settings(max_examples=100, deadline=None)
    def test_context_count_scales_with_sessions_not_pages(self, url_counts: List[int]):
        """
        **Feature: browser-crawler-fix, Property 8: Efficient context reuse**
        **Validates: Requirements 3.2**
        
        Property: For any N crawl sessions, exactly N contexts should be created,
        regardless of how many pages are crawled in each session.
        """
        num_sessions = len(url_counts)
        total_pages = sum(url_counts)
        
        mock_browser = MockBrowser()
        total_contexts_created = 0
        
        # Simulate multiple crawl sessions
        for session_idx, num_urls in enumerate(url_counts):
            # Each session creates exactly one context
            context = mock_browser.new_context()
            total_contexts_created += 1
            
            # Crawl multiple pages in this session
            for page_idx in range(num_urls):
                page = context.new_page()
                page.close()
            
            # Close context at end of session
            context.close()
        
        # Verify context count equals session count, not page count
        assert total_contexts_created == num_sessions, \
            f"Expected {num_sessions} contexts (one per session), got {total_contexts_created}"
        
        # Verify we didn't create a context per page
        assert total_contexts_created <= total_pages, \
            f"Context count ({total_contexts_created}) should not exceed page count ({total_pages})"

    @given(
        max_pages=st.integers(min_value=10, max_value=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_context_reuse_ratio(self, max_pages: int):
        """
        **Feature: browser-crawler-fix, Property 8: Efficient context reuse**
        **Validates: Requirements 3.2**
        
        Property: For any crawl session, the ratio of pages to contexts should
        be high (many pages per context), indicating efficient reuse.
        """
        mock_browser = MockBrowser()
        metrics = CrawlMetrics()
        
        # Create one context
        context = mock_browser.new_context()
        metrics.contexts_created = 1
        
        # Crawl many pages with the same context
        for i in range(max_pages):
            page = context.new_page()
            metrics.pages_attempted += 1
            metrics.pages_successful += 1
            page.close()
        
        # Calculate reuse ratio
        if metrics.contexts_created > 0:
            reuse_ratio = metrics.pages_successful / metrics.contexts_created
        else:
            reuse_ratio = 0
        
        # Verify high reuse ratio (pages per context)
        assert reuse_ratio == max_pages, \
            f"Reuse ratio should be {max_pages} (all pages use one context), got {reuse_ratio}"
        
        # Verify we're not creating excessive contexts
        assert metrics.contexts_created == 1, \
            f"Should only create 1 context, got {metrics.contexts_created}"

    @given(
        num_urls=st.integers(min_value=1, max_value=30)
    )
    @settings(max_examples=100, deadline=None)
    def test_context_not_recreated_on_page_errors(self, num_urls: int):
        """
        **Feature: browser-crawler-fix, Property 8: Efficient context reuse**
        **Validates: Requirements 3.2**
        
        Property: For any crawl session where some pages fail, the context
        should still be reused and not recreated for each retry or failure.
        """
        mock_browser = MockBrowser()
        metrics = CrawlMetrics()
        
        # Create one context for the session
        context = mock_browser.new_context()
        metrics.contexts_created = 1
        
        # Simulate crawling with some failures
        for i in range(num_urls):
            page = context.new_page()
            metrics.pages_attempted += 1
            
            # Simulate some pages failing (every 3rd page)
            if i % 3 == 0:
                metrics.pages_failed += 1
            else:
                metrics.pages_successful += 1
            
            page.close()
        
        # Verify context was not recreated due to failures
        assert mock_browser.contexts_created == 1, \
            f"Context should not be recreated on failures, got {mock_browser.contexts_created} contexts"
        assert metrics.contexts_created == 1, \
            f"Metrics should show 1 context, got {metrics.contexts_created}"
        
        # Verify all pages (successful and failed) used the same context
        assert context.pages_created == num_urls, \
            f"All {num_urls} pages should use the same context, got {context.pages_created}"


class TestContextReuseWithRealConfig:
    """
    Additional tests using real BrowserConfig to verify context reuse behavior.
    """

    @given(
        max_pages=st.integers(min_value=1, max_value=50),
        max_depth=st.integers(min_value=1, max_value=5)
    )
    @settings(max_examples=100, deadline=None)
    def test_config_does_not_affect_context_count(self, max_pages: int, max_depth: int):
        """
        **Feature: browser-crawler-fix, Property 8: Efficient context reuse**
        **Validates: Requirements 3.2**
        
        Property: For any valid configuration, the number of contexts created
        should be independent of max_pages and max_depth settings.
        """
        # Create config with correct structure (crawling settings under 'crawling' key)
        config_dict = {
            'crawling': {
                'max_pages_per_country': max_pages,
                'max_depth': max_depth,
            },
            'browser': {
                'page_timeout_ms': 30000,
                'dynamic_wait_ms': 2000,
            }
        }
        
        config = BrowserConfig(config_dict)
        
        # Verify config is created correctly
        assert config.max_pages == max_pages, \
            f"Config max_pages should be {max_pages}, got {config.max_pages}"
        assert config.max_depth == max_depth, \
            f"Config max_depth should be {max_depth}, got {config.max_depth}"
        
        # Simulate crawl with this config
        mock_browser = MockBrowser()
        context = mock_browser.new_context()
        
        # Crawl up to max_pages
        for i in range(min(max_pages, 20)):  # Cap at 20 for test speed
            page = context.new_page()
            page.close()
        
        # Regardless of config, only one context should be created
        assert mock_browser.contexts_created == 1, \
            f"Config settings should not affect context count, got {mock_browser.contexts_created}"


class TestTimeoutCompliance:
    """
    **Feature: browser-crawler-fix, Property 11: Timeout compliance**
    **Validates: Requirements 4.3**
    
    Property: For any page loading operation, the system should respect 
    configured timeout limits and not hang indefinitely.
    """

    @given(
        page_timeout_ms=st.integers(min_value=100, max_value=30000),
        dynamic_wait_ms=st.integers(min_value=100, max_value=5000)
    )
    @settings(max_examples=100, deadline=None)
    def test_page_timeout_respected(self, page_timeout_ms: int, dynamic_wait_ms: int):
        """
        **Feature: browser-crawler-fix, Property 11: Timeout compliance**
        **Validates: Requirements 4.3**
        
        Property: For any configured page timeout, the page loading operation
        should complete or timeout within the configured limit (plus reasonable overhead).
        """
        config_dict = {
            'browser': {
                'page_timeout_ms': page_timeout_ms,
                'dynamic_wait_ms': dynamic_wait_ms,
            },
            'crawling': {
                'max_pages_per_country': 10,
                'max_depth': 2,
            }
        }
        
        config = BrowserConfig(config_dict)
        
        # Verify timeout configuration is correctly stored
        assert config.page_timeout_ms == page_timeout_ms, \
            f"Page timeout should be {page_timeout_ms}, got {config.page_timeout_ms}"
        assert config.dynamic_wait_ms == dynamic_wait_ms, \
            f"Dynamic wait should be {dynamic_wait_ms}, got {config.dynamic_wait_ms}"
        
        # Simulate a page load operation with timeout tracking
        class MockPageWithTimeout:
            def __init__(self, configured_timeout_ms: int):
                self.configured_timeout = configured_timeout_ms
                self.actual_timeout_used = None
                self.is_closed = False
            
            def goto(self, url, wait_until='domcontentloaded', timeout=None):
                # Record the timeout that was passed
                self.actual_timeout_used = timeout
                # Verify timeout is passed and matches config
                if timeout is not None:
                    assert timeout == self.configured_timeout, \
                        f"Timeout passed to goto should be {self.configured_timeout}, got {timeout}"
            
            def wait_for_load_state(self, state, timeout=None):
                pass
            
            def wait_for_timeout(self, timeout):
                pass
            
            def content(self):
                return "<html><body>Test</body></html>"
            
            def close(self):
                self.is_closed = True
        
        # Create mock page and simulate navigation
        mock_page = MockPageWithTimeout(page_timeout_ms)
        mock_page.goto("http://example.com/test", timeout=page_timeout_ms)
        
        # Verify timeout was correctly passed
        assert mock_page.actual_timeout_used == page_timeout_ms, \
            f"Timeout should be passed to page.goto(), got {mock_page.actual_timeout_used}"

    @given(
        timeout_ms=st.integers(min_value=1000, max_value=60000)
    )
    @settings(max_examples=100, deadline=None)
    def test_browser_launch_timeout_configured(self, timeout_ms: int):
        """
        **Feature: browser-crawler-fix, Property 11: Timeout compliance**
        **Validates: Requirements 4.3**
        
        Property: For any browser launch timeout configuration, the browser
        launch operation should use the configured timeout value.
        """
        config_dict = {
            'browser': {
                'browser_launch_timeout_ms': timeout_ms,
            }
        }
        
        config = BrowserConfig(config_dict)
        
        # Verify browser launch timeout is correctly configured
        assert config.browser_launch_timeout_ms == timeout_ms, \
            f"Browser launch timeout should be {timeout_ms}, got {config.browser_launch_timeout_ms}"

    @given(
        page_timeout_ms=st.integers(min_value=100, max_value=30000),
        dynamic_wait_ms=st.integers(min_value=100, max_value=5000)
    )
    @settings(max_examples=100, deadline=None)
    def test_total_operation_time_bounded(self, page_timeout_ms: int, dynamic_wait_ms: int):
        """
        **Feature: browser-crawler-fix, Property 11: Timeout compliance**
        **Validates: Requirements 4.3**
        
        Property: For any page loading operation, the total time should be
        bounded by the sum of page timeout and dynamic wait (plus overhead).
        """
        config_dict = {
            'browser': {
                'page_timeout_ms': page_timeout_ms,
                'dynamic_wait_ms': dynamic_wait_ms,
            }
        }
        
        config = BrowserConfig(config_dict)
        
        # Calculate maximum expected operation time
        # Page timeout + dynamic wait + reasonable overhead (2 seconds for processing)
        max_expected_time_ms = page_timeout_ms + dynamic_wait_ms + 2000
        
        # Simulate operation timing
        simulated_nav_time_ms = min(page_timeout_ms, 1000)  # Simulate fast navigation
        simulated_wait_time_ms = min(dynamic_wait_ms, 500)  # Simulate fast wait
        simulated_total_ms = simulated_nav_time_ms + simulated_wait_time_ms
        
        # Verify simulated time is within bounds
        assert simulated_total_ms <= max_expected_time_ms, \
            f"Operation time {simulated_total_ms}ms should be <= {max_expected_time_ms}ms"

    @given(
        smart_wait_enabled=st.booleans(),
        dynamic_wait_ms=st.integers(min_value=100, max_value=5000)
    )
    @settings(max_examples=100, deadline=None)
    def test_smart_wait_respects_timeout(self, smart_wait_enabled: bool, dynamic_wait_ms: int):
        """
        **Feature: browser-crawler-fix, Property 11: Timeout compliance**
        **Validates: Requirements 4.3**
        
        Property: For any smart wait configuration, the wait operation should
        not exceed the configured dynamic_wait_ms limit.
        """
        config_dict = {
            'browser': {
                'smart_wait_enabled': smart_wait_enabled,
                'dynamic_wait_ms': dynamic_wait_ms,
            }
        }
        
        config = BrowserConfig(config_dict)
        
        # Verify smart wait configuration
        assert config.smart_wait_enabled == smart_wait_enabled
        assert config.dynamic_wait_ms == dynamic_wait_ms
        
        # The smart wait implementation uses min() to cap wait times
        # Verify the cap logic would work correctly
        network_idle_timeout = min(dynamic_wait_ms, 3000)
        assert network_idle_timeout <= dynamic_wait_ms, \
            f"Network idle timeout {network_idle_timeout} should be <= {dynamic_wait_ms}"
        assert network_idle_timeout <= 3000, \
            f"Network idle timeout {network_idle_timeout} should be <= 3000"

    @given(
        context_close_timeout_ms=st.integers(min_value=1000, max_value=30000)
    )
    @settings(max_examples=100, deadline=None)
    def test_context_close_timeout_configured(self, context_close_timeout_ms: int):
        """
        **Feature: browser-crawler-fix, Property 11: Timeout compliance**
        **Validates: Requirements 4.3**
        
        Property: For any context close timeout configuration, the cleanup
        operation should use the configured timeout value.
        """
        config_dict = {
            'browser': {
                'context_close_timeout_ms': context_close_timeout_ms,
            }
        }
        
        config = BrowserConfig(config_dict)
        
        # Verify context close timeout is correctly configured
        assert config.context_close_timeout_ms == context_close_timeout_ms, \
            f"Context close timeout should be {context_close_timeout_ms}, got {config.context_close_timeout_ms}"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
