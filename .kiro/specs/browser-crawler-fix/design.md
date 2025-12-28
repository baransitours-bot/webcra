# Design Document

## Overview

This design addresses the threading issue in the browser crawler service where Playwright's sync API is incorrectly used with ThreadPoolExecutor, causing "Cannot switch to a different thread" errors. The solution involves refactoring the browser crawler to use proper single-threaded sequential processing while maintaining performance through browser instance reuse and optimized context management.

## Architecture

The browser crawler will maintain the existing layered architecture but with corrected threading behavior:

```
┌─────────────────────────────────────┐
│        CrawlerController            │
│  (UI/CLI Interface)                 │
├─────────────────────────────────────┤
│       CrawlerService                │
│  (Service Coordination)             │
├─────────────────────────────────────┤
│    BrowserCrawlerEngine             │
│  (Fixed Threading Model)            │
│  ┌─────────────────────────────────┐ │
│  │  Single Thread Processing       │ │
│  │  - Browser Instance Reuse       │ │
│  │  - Context Management           │ │
│  │  - Sequential Page Processing   │ │
│  └─────────────────────────────────┘ │
├─────────────────────────────────────┤
│      CrawlerRepository              │
│  (Data Access Layer)                │
└─────────────────────────────────────┘
```

## Components and Interfaces

### BrowserCrawlerEngine (Modified)

**Current Issues:**
- `_crawl_country_parallel()` uses ThreadPoolExecutor incorrectly
- Browser contexts created across multiple threads
- Threading errors when Playwright tries to switch threads

**New Design:**
- Remove parallel processing method entirely
- Enhance sequential processing with optimizations
- Implement proper browser lifecycle management
- Add context reuse patterns

**Key Methods:**
```python
class BrowserCrawlerEngine:
    def crawl_country(self, country_name: str, seed_urls: List[str]) -> Dict:
        """Main crawl method - always sequential"""
        
    def _crawl_country_sequential_optimized(self, country_name: str) -> Dict:
        """Enhanced sequential crawling with performance optimizations"""
        
    def _create_reusable_context(self) -> BrowserContext:
        """Create context with optimal settings for reuse"""
        
    def _crawl_page_optimized(self, context, url: str, country: str, depth: int) -> Optional[CrawledPage]:
        """Optimized page crawling with better error handling"""
```

### Context Manager Pattern

Implement proper resource management:
```python
class BrowserCrawlerEngine:
    def __enter__(self):
        """Initialize browser once"""
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Clean up browser resources"""
```

## Data Models

No changes to existing data models. The `CrawledPage` model remains the same:

```python
@dataclass
class CrawledPage:
    url: str
    country: str
    title: str = ""
    content: str = ""
    metadata: Dict = field(default_factory=dict)
    # ... existing fields
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property Reflection

After reviewing the prework analysis, I identified several redundant properties that can be consolidated:
- Properties 1.4 and 3.5 both deal with error message quality - can be combined
- Properties 1.5 and 2.4 both deal with resource cleanup - can be combined  
- Properties 5.1, 5.2, 5.3, and 5.4 all deal with logging behavior - can be combined into comprehensive logging property

Property 1: Browser initialization without threading errors
*For any* valid browser crawler configuration, initializing the browser crawler should complete successfully without throwing threading-related exceptions
**Validates: Requirements 1.1**

Property 2: Multi-URL processing without threading errors  
*For any* list of URLs, processing them through the browser crawler should complete without "Cannot switch to a different thread" errors
**Validates: Requirements 1.2**

Property 3: Successful page persistence
*For any* successfully crawled page, the page data should be saved to the database and be retrievable
**Validates: Requirements 1.3**

Property 4: Proper error handling and reporting
*For any* error that occurs during browser crawling, the system should provide clear, specific error messages and log appropriate debugging information without throwing threading exceptions
**Validates: Requirements 1.4, 3.5**

Property 5: Complete resource cleanup
*For any* browser crawler operation (successful or interrupted), all browser processes and resources should be properly cleaned up with no zombie processes remaining
**Validates: Requirements 1.5, 2.4**

Property 6: Data consistency during processing
*For any* set of pages processed by the browser crawler, the resulting data should be consistent and free from race condition corruption
**Validates: Requirements 2.2**

Property 7: Consistent initialization across restarts
*For any* system restart, the browser crawler should initialize consistently without interference from previous sessions
**Validates: Requirements 2.5**

Property 8: Efficient context reuse
*For any* crawling session, browser contexts should be reused efficiently without creating excessive instances
**Validates: Requirements 3.2**

Property 9: Proper lifecycle management
*For any* browser crawler operation, initialization and cleanup should occur in the correct sequence
**Validates: Requirements 3.4**

Property 10: Acceptable performance timing
*For any* reasonable set of pages to crawl, the browser crawler should complete within acceptable time limits
**Validates: Requirements 4.1**

Property 11: Timeout compliance
*For any* page loading operation, the system should respect configured timeout limits and not hang indefinitely
**Validates: Requirements 4.3**

Property 12: Comprehensive logging behavior
*For any* browser crawler operation, the system should provide appropriate logging at initialization, during progress, on errors, and at completion with sufficient detail for debugging
**Validates: Requirements 5.1, 5.2, 5.3, 5.4**

## Error Handling

### Threading Error Prevention
- Remove all ThreadPoolExecutor usage from browser crawler
- Ensure all Playwright operations occur in the same thread
- Implement proper error boundaries around browser operations

### Browser Lifecycle Management
- Implement context manager pattern for browser resources
- Add timeout handling for browser operations
- Provide graceful degradation when browser fails to start

### Error Recovery Strategies
- Retry failed page loads with exponential backoff
- Fall back to simple HTTP crawler if browser fails
- Maintain partial results when crawling is interrupted

## Testing Strategy

### Dual Testing Approach
The testing strategy combines unit testing and property-based testing to ensure comprehensive coverage:

**Unit Tests:**
- Test specific browser initialization scenarios
- Test error handling for known failure cases
- Test resource cleanup in various scenarios
- Test configuration validation

**Property-Based Tests:**
- Use Hypothesis for Python property-based testing library
- Configure each property-based test to run a minimum of 100 iterations
- Each property-based test will be tagged with comments referencing the design document properties

**Property-Based Testing Requirements:**
- Each correctness property must be implemented by a single property-based test
- Tests must be tagged using the format: '**Feature: browser-crawler-fix, Property {number}: {property_text}**'
- Property tests will generate random inputs (URLs, configurations, error conditions) to verify universal properties
- Unit tests will cover specific examples and integration points

**Testing Framework:**
- Primary testing library: pytest
- Property-based testing: Hypothesis
- Browser testing: Playwright test utilities
- Mock framework: unittest.mock for isolating external dependencies

### Test Categories

**Threading Safety Tests:**
- Verify no threading exceptions occur during normal operation
- Test browser context creation and management
- Validate resource cleanup under various conditions

**Performance Tests:**
- Measure crawling speed compared to baseline
- Test memory usage during extended crawling sessions
- Validate timeout behavior

**Integration Tests:**
- Test full crawling workflow from UI to database
- Verify compatibility with existing crawler service interface
- Test error propagation through service layers
