"""
Retry logic with exponential backoff.

Provides configurable retry behavior for transient failures.
"""

import random
import time
from typing import Callable, TypeVar, Optional

from services.crawler.browser.config import BrowserConfig
from services.crawler.browser.errors import BrowserCrawlerError

T = TypeVar('T')


class RetryHandler:
    """
    Handles retry logic with exponential backoff.
    
    Uses exponential backoff with jitter to avoid thundering herd problems.
    """
    
    def __init__(self, config: BrowserConfig, logger):
        """
        Initialize retry handler.
        
        Args:
            config: Browser configuration
            logger: Logger instance
        """
        self.config = config
        self.logger = logger
    
    def calculate_delay(self, attempt: int) -> float:
        """
        Calculate exponential backoff delay for retry attempts.
        
        Args:
            attempt: Current retry attempt number (0-indexed)
            
        Returns:
            Delay in seconds before the next retry
        """
        base_delay_sec = self.config.retry_base_delay_ms / 1000.0
        max_delay_sec = self.config.retry_max_delay_ms / 1000.0
        
        # Exponential delay: base_delay * 2^attempt
        exponential_delay = base_delay_sec * (2 ** attempt)
        
        # Cap at maximum delay
        capped_delay = min(exponential_delay, max_delay_sec)
        
        # Add jitter (±25% randomization)
        jitter = capped_delay * 0.25 * (random.random() * 2 - 1)
        final_delay = max(0.1, capped_delay + jitter)  # Minimum 100ms
        
        return final_delay
    
    def execute_with_retry(
        self, 
        operation: Callable[[], T],
        url: str,
        on_retry: Optional[Callable[[int, float], None]] = None
    ) -> Optional[T]:
        """
        Execute an operation with retry logic.
        
        Args:
            operation: Callable that performs the operation
            url: URL being processed (for logging)
            on_retry: Optional callback called before each retry (attempt, delay)
            
        Returns:
            Result of operation or None if all retries failed
            
        Raises:
            BrowserCrawlerError: If non-retryable error occurs
        """
        last_error = None
        max_retries = self.config.max_retries
        
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    delay = self.calculate_delay(attempt - 1)
                    self.logger.info(
                        f"  ↻ Retry {attempt}/{max_retries} for {url[:60]}... "
                        f"(waiting {delay:.2f}s)"
                    )
                    if on_retry:
                        on_retry(attempt, delay)
                    time.sleep(delay)
                
                result = operation()
                return result
                
            except BrowserCrawlerError as e:
                last_error = e
                
                # Don't retry non-retryable errors
                if not e.is_retryable:
                    self.logger.error(f"❌ Non-retryable error: {e.message}")
                    raise
                
                if attempt < max_retries:
                    self.logger.warning(
                        f"⚠️ Attempt {attempt + 1} failed for {url[:60]}...: {e.message}"
                    )
                else:
                    self.logger.error(
                        f"❌ All {max_retries + 1} attempts failed for {url[:60]}..."
                    )
                    
            except Exception as e:
                last_error = e
                error_str = str(e).lower()
                
                # Check for threading errors
                if 'thread' in error_str or 'cannot switch' in error_str:
                    raise BrowserCrawlerError(
                        f"Threading error during operation: {e}",
                        original_error=e,
                        error_type=BrowserCrawlerError.TYPE_THREADING
                    )
                
                if attempt < max_retries:
                    self.logger.warning(
                        f"⚠️ Attempt {attempt + 1} failed for {url[:60]}...: "
                        f"{type(e).__name__}: {e}"
                    )
        
        # All retries exhausted
        if last_error:
            self.logger.error(
                f"❌ Failed after {max_retries + 1} attempts. Last error: {last_error}"
            )
        
        return None
