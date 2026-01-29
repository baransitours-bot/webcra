"""
Performance metrics collection for browser crawling.

Tracks timing, memory usage, and operation counts for analysis and optimization.
"""

import os
import psutil
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class CrawlMetrics:
    """
    Metrics collected during a crawl session for performance monitoring.
    
    Tracks timing, memory usage, and operation counts for analysis.
    """
    # Timing metrics (in seconds)
    start_time: float = 0.0
    end_time: float = 0.0
    browser_init_time: float = 0.0
    context_creation_time: float = 0.0
    total_page_load_time: float = 0.0
    total_content_extraction_time: float = 0.0
    
    # Memory metrics (in MB)
    initial_memory_mb: float = 0.0
    peak_memory_mb: float = 0.0
    final_memory_mb: float = 0.0
    
    # Operation counts
    pages_attempted: int = 0
    pages_successful: int = 0
    pages_failed: int = 0
    pages_skipped: int = 0
    contexts_created: int = 0
    
    # Per-page timing (for averages)
    page_load_times: List[float] = field(default_factory=list)
    
    @property
    def total_duration(self) -> float:
        """Total crawl duration in seconds."""
        if self.end_time > 0 and self.start_time > 0:
            return self.end_time - self.start_time
        return 0.0
    
    @property
    def avg_page_load_time(self) -> float:
        """Average page load time in seconds."""
        if self.page_load_times:
            return sum(self.page_load_times) / len(self.page_load_times)
        return 0.0
    
    @property
    def pages_per_minute(self) -> float:
        """Crawling rate in pages per minute."""
        if self.total_duration > 0:
            return (self.pages_successful / self.total_duration) * 60
        return 0.0
    
    @property
    def success_rate(self) -> float:
        """Success rate as percentage."""
        if self.pages_attempted > 0:
            return (self.pages_successful / self.pages_attempted) * 100
        return 0.0
    
    @property
    def memory_increase_mb(self) -> float:
        """Memory increase during crawl in MB."""
        return self.peak_memory_mb - self.initial_memory_mb
    
    def to_dict(self) -> Dict:
        """Convert metrics to dictionary for logging/reporting."""
        return {
            'timing': {
                'total_duration_sec': round(self.total_duration, 2),
                'browser_init_sec': round(self.browser_init_time, 2),
                'context_creation_sec': round(self.context_creation_time, 2),
                'avg_page_load_sec': round(self.avg_page_load_time, 2),
                'total_page_load_sec': round(self.total_page_load_time, 2),
                'total_content_extraction_sec': round(self.total_content_extraction_time, 2),
            },
            'memory': {
                'initial_mb': round(self.initial_memory_mb, 2),
                'peak_mb': round(self.peak_memory_mb, 2),
                'final_mb': round(self.final_memory_mb, 2),
                'increase_mb': round(self.memory_increase_mb, 2),
            },
            'operations': {
                'pages_attempted': self.pages_attempted,
                'pages_successful': self.pages_successful,
                'pages_failed': self.pages_failed,
                'pages_skipped': self.pages_skipped,
                'contexts_created': self.contexts_created,
            },
            'performance': {
                'pages_per_minute': round(self.pages_per_minute, 2),
                'success_rate_percent': round(self.success_rate, 2),
            }
        }


def get_current_memory_mb() -> float:
    """
    Get current process memory usage in MB.
    
    Returns:
        float: Memory usage in megabytes, or 0.0 if unable to determine
    """
    try:
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / (1024 * 1024)
    except Exception:
        return 0.0
