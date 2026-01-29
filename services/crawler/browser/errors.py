"""
Custom exception classes for browser crawler.

Provides clear, actionable error messages for different failure scenarios.
"""

from typing import Optional


class BrowserCrawlerError(Exception):
    """
    Custom exception for browser crawler errors with clear messaging.
    
    Attributes:
        message: Human-readable error description
        original_error: The underlying exception that caused this error
        error_type: Category of error for handling logic
    """
    
    # Error type constants
    TYPE_GENERAL = "general"
    TYPE_INITIALIZATION = "initialization"
    TYPE_NOT_INITIALIZED = "not_initialized"
    TYPE_THREADING = "threading"
    TYPE_BROWSER_LAUNCH = "browser_launch"
    TYPE_CONTEXT_CREATION = "context_creation"
    TYPE_CONTEXT_CLOSED = "context_closed"
    TYPE_PAGE_CREATION = "page_creation"
    TYPE_NAVIGATION = "navigation"
    TYPE_TIMEOUT = "timeout"
    TYPE_INSTALLATION = "installation"
    TYPE_PYTHON313_COMPAT = "python313_compat"
    TYPE_CRAWL = "crawl"
    TYPE_STARTUP = "startup"
    
    def __init__(
        self, 
        message: str, 
        original_error: Optional[Exception] = None, 
        error_type: str = TYPE_GENERAL
    ):
        self.message = message
        self.original_error = original_error
        self.error_type = error_type
        super().__init__(self.message)
    
    def __str__(self):
        if self.original_error:
            return f"{self.message} (Original: {type(self.original_error).__name__}: {self.original_error})"
        return self.message
    
    @property
    def is_retryable(self) -> bool:
        """Check if this error type is worth retrying."""
        non_retryable = {
            self.TYPE_THREADING,
            self.TYPE_INITIALIZATION,
            self.TYPE_NOT_INITIALIZED,
            self.TYPE_INSTALLATION,
            self.TYPE_PYTHON313_COMPAT,
        }
        return self.error_type not in non_retryable
    
    @property
    def should_stop_crawl(self) -> bool:
        """Check if this error should stop the entire crawl."""
        stop_errors = {
            self.TYPE_THREADING,
            self.TYPE_NOT_INITIALIZED,
            self.TYPE_CONTEXT_CLOSED,
        }
        return self.error_type in stop_errors
