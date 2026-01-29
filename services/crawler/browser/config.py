"""
Browser configuration and launch arguments.

Centralizes all browser-related configuration including:
- Timeout settings
- Retry configuration
- Browser launch arguments for performance optimization
"""

import sys
from typing import List


# Python 3.13 + Windows compatibility flag
# For now, always use sync API as it's more reliable
# The async API has issues with context management across threads
USE_ASYNC_PLAYWRIGHT = False  # Disabled due to context closure issues


class BrowserConfig:
    """
    Browser configuration with sensible defaults.
    
    All timeout values are in milliseconds unless otherwise noted.
    """
    
    # Default timeout values (milliseconds)
    DEFAULT_DYNAMIC_WAIT_MS = 1000
    DEFAULT_PAGE_TIMEOUT_MS = 20000
    DEFAULT_BROWSER_LAUNCH_TIMEOUT_MS = 30000
    DEFAULT_CONTEXT_CLOSE_TIMEOUT_MS = 5000
    
    # Retry configuration defaults
    DEFAULT_MAX_RETRIES = 3
    DEFAULT_RETRY_BASE_DELAY_MS = 1000
    DEFAULT_RETRY_MAX_DELAY_MS = 30000
    
    def __init__(self, config: dict):
        """
        Initialize browser configuration from config dictionary.
        
        Args:
            config: Full crawler configuration dictionary
        """
        browser_config = config.get('browser', {})
        
        # Timeout settings
        self.dynamic_wait_ms = browser_config.get('dynamic_wait_ms', self.DEFAULT_DYNAMIC_WAIT_MS)
        self.page_timeout_ms = browser_config.get('page_timeout_ms', self.DEFAULT_PAGE_TIMEOUT_MS)
        self.browser_launch_timeout_ms = browser_config.get('browser_launch_timeout_ms', self.DEFAULT_BROWSER_LAUNCH_TIMEOUT_MS)
        self.context_close_timeout_ms = browser_config.get('context_close_timeout_ms', self.DEFAULT_CONTEXT_CLOSE_TIMEOUT_MS)
        
        # Retry settings
        self.max_retries = browser_config.get('max_retries', self.DEFAULT_MAX_RETRIES)
        self.retry_base_delay_ms = browser_config.get('retry_base_delay_ms', self.DEFAULT_RETRY_BASE_DELAY_MS)
        self.retry_max_delay_ms = browser_config.get('retry_max_delay_ms', self.DEFAULT_RETRY_MAX_DELAY_MS)
        
        # Browser settings
        self.headless = browser_config.get('headless', True)
        self.block_resources = browser_config.get('block_resources', True)
        self.block_stylesheets = browser_config.get('block_stylesheets', True)
        self.smart_wait_enabled = browser_config.get('smart_wait_enabled', True)
        self.enable_performance_monitoring = browser_config.get('enable_performance_monitoring', True)
        
        # User agent
        self.user_agent = browser_config.get(
            'user_agent',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )

        # Browser type: chromium, firefox, or webkit
        self.browser_type = browser_config.get('browser_type', 'chromium')

        # Store full config for access to crawling settings
        self._full_config = config
    
    @property
    def crawling_config(self) -> dict:
        """Get crawling-specific configuration."""
        return self._full_config.get('crawling', {})
    
    @property
    def max_pages(self) -> int:
        """Maximum pages to crawl per country."""
        return self.crawling_config.get('max_pages_per_country', 100)
    
    @property
    def max_depth(self) -> int:
        """Maximum crawl depth."""
        return self.crawling_config.get('max_depth', 3)
    
    @property
    def delay_between_requests(self) -> float:
        """Delay between requests in seconds."""
        return self.crawling_config.get('delay_between_requests', 2.0)
    
    @property
    def keywords(self) -> List[str]:
        """Keywords for relevance filtering."""
        return self._full_config.get('keywords', [
            'visa', 'immigration', 'permit', 'residence',
            'eligibility', 'requirements', 'application',
            'skilled', 'worker', 'student'
        ])
    
    @property
    def exclude_patterns(self) -> List[str]:
        """URL patterns to exclude."""
        return self._full_config.get('exclude_patterns', [])

    @property
    def stealth_mode(self) -> bool:
        """Enable stealth mode for anti-bot bypass."""
        return self._full_config.get('browser', {}).get('stealth_mode', True)

    @property
    def disable_resource_blocking_for_stealth(self) -> bool:
        """Disable resource blocking when stealth mode is active."""
        return self._full_config.get('browser', {}).get('disable_resource_blocking_for_stealth', False)

    @property
    def extended_wait_for_challenges(self) -> int:
        """Extra wait time in ms when bot challenge is detected."""
        return self._full_config.get('browser', {}).get('extended_wait_for_challenges', 5000)

    @property
    def proxy_enabled(self) -> bool:
        """Whether proxy is enabled."""
        proxy_config = self._full_config.get('browser', {}).get('proxy', {})
        return proxy_config.get('enabled', False)

    @property
    def proxy_config(self) -> dict:
        """
        Get proxy configuration for Playwright.

        Returns dict with: server, username (optional), password (optional)
        """
        proxy = self._full_config.get('browser', {}).get('proxy', {})
        if not proxy.get('enabled', False):
            return None

        server = proxy.get('server', '')
        if not server:
            return None

        config = {'server': server}

        # Add auth if provided
        username = proxy.get('username', '')
        password = proxy.get('password', '')
        if username:
            config['username'] = username
        if password:
            config['password'] = password

        return config


# Stealth HTTP headers to mimic real browser requests
STEALTH_HEADERS = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br',
    'Upgrade-Insecure-Requests': '1',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'none',
    'Sec-Fetch-User': '?1',
}


def get_stealth_headers(referer: str = None) -> dict:
    """
    Get stealth HTTP headers to mimic real browser requests.

    Args:
        referer: Optional referer URL to include

    Returns:
        Dictionary of HTTP headers
    """
    headers = STEALTH_HEADERS.copy()
    if referer:
        headers['Referer'] = referer
    return headers


def get_browser_launch_args() -> List[str]:
    """
    Get performance-optimized browser launch arguments.
    
    Returns:
        List of command-line arguments for Chromium browser
    """
    return [
        # Anti-detection
        '--disable-blink-features=AutomationControlled',
        
        # Memory and resource optimization
        '--disable-dev-shm-usage',
        '--no-sandbox',
        '--disable-gpu',
        '--disable-extensions',
        '--disable-background-networking',
        '--disable-background-timer-throttling',
        '--disable-backgrounding-occluded-windows',
        '--disable-breakpad',
        '--disable-component-extensions-with-background-pages',
        '--disable-component-update',
        '--disable-default-apps',
        '--disable-hang-monitor',
        '--disable-ipc-flooding-protection',
        '--disable-popup-blocking',
        '--disable-prompt-on-repost',
        '--disable-renderer-backgrounding',
        '--disable-sync',
        '--disable-translate',
        '--metrics-recording-only',
        '--no-first-run',
        '--safebrowsing-disable-auto-update',
        
        # Performance tuning
        '--memory-pressure-off',
        # Note: --single-process removed - causes browser crashes on some sites
        '--disable-features=TranslateUI',
        '--disable-features=site-per-process',

        # Stealth args for anti-bot bypass
        '--disable-webgl',
        '--disable-webgl2',
        '--disable-webrtc',
        '--disable-automation',
        '--disable-infobars',
        '--window-size=1920,1080',
        '--start-maximized',
    ]
