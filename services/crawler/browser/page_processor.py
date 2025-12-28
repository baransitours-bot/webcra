"""
Page content extraction and processing.

Handles HTML parsing, content extraction, link discovery, and relevance filtering.
"""

from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Optional
from urllib.parse import urljoin, urlparse

from shared.models import CrawledPage
from services.crawler.browser.config import BrowserConfig


class PageProcessor:
    """
    Processes crawled page content.
    
    Responsibilities:
    - Parse HTML content
    - Extract text and metadata
    - Discover and filter links
    - Check content relevance
    """
    
    def __init__(self, config: BrowserConfig):
        """
        Initialize page processor.
        
        Args:
            config: Browser configuration
        """
        self.config = config
    
    def process_html(
        self, 
        html_content: str, 
        url: str, 
        country: str, 
        depth: int,
        navigation_time: float = 0.0,
        content_extraction_time: float = 0.0
    ) -> Optional[CrawledPage]:
        """
        Process HTML content and create a CrawledPage.
        
        Args:
            html_content: Raw HTML content
            url: Source URL
            country: Country name
            depth: Crawl depth
            navigation_time: Time taken to navigate (seconds)
            content_extraction_time: Time taken to extract content (seconds)
            
        Returns:
            CrawledPage if content is relevant, None otherwise
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Extract title
        title = self._extract_title(soup, url)
        
        # Extract text content
        text_content = self._extract_text(soup)
        
        # Check relevance
        if not self._is_relevant(text_content, title):
            return None
        
        # Extract links
        links = self._extract_links(soup, url)
        
        # Create CrawledPage
        return CrawledPage(
            url=url,
            country=country,
            title=title,
            content=text_content[:50000],  # Limit to 50k chars
            crawled_at=datetime.now(),
            metadata={
                'method': 'browser',
                'user_agent': 'Chrome/120',
                'navigation_time_sec': round(navigation_time, 3),
                'content_extraction_time_sec': round(content_extraction_time, 3),
                'links': links,
                'status': 'success',
                'depth': depth,
                'html_length': len(html_content),
            }
        )
    
    def _extract_title(self, soup: BeautifulSoup, fallback_url: str) -> str:
        """Extract page title from HTML."""
        title = soup.title.string if soup.title else fallback_url
        return title.strip() if title else fallback_url
    
    def _extract_text(self, soup: BeautifulSoup) -> str:
        """
        Extract clean text content from HTML.
        
        Removes scripts, styles, navigation, and other non-content elements.
        """
        # Remove non-content elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header']):
            element.decompose()
        
        return soup.get_text(separator=' ', strip=True)
    
    def _is_relevant(self, content: str, title: str) -> bool:
        """
        Check if page content is relevant to immigration/visas.
        
        Args:
            content: Page text content
            title: Page title
            
        Returns:
            True if relevant
        """
        keywords = self.config.keywords
        
        # Combine title and first 1000 chars of content
        text_to_check = (title + ' ' + content[:1000]).lower()
        
        # Check if any keyword appears
        return any(keyword.lower() in text_to_check for keyword in keywords)
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """
        Extract and filter relevant links from page.
        
        Args:
            soup: BeautifulSoup object
            base_url: Base URL for resolving relative links
            
        Returns:
            List of absolute URLs (max 50)
        """
        links = []
        base_domain = urlparse(base_url).netloc
        exclude_patterns = self.config.exclude_patterns
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            
            # Convert to absolute URL
            absolute_url = urljoin(base_url, href)
            
            # Parse URL
            parsed = urlparse(absolute_url)
            
            # Filter criteria
            if (
                parsed.scheme in ['http', 'https'] and
                parsed.netloc == base_domain and
                not any(exc in absolute_url for exc in exclude_patterns) and
                absolute_url not in links
            ):
                links.append(absolute_url)
        
        return links[:50]  # Limit to 50 links per page
    
    def get_links_from_page(self, page_data: CrawledPage) -> List[str]:
        """
        Get links from a processed page.
        
        Args:
            page_data: Processed CrawledPage
            
        Returns:
            List of discovered links
        """
        return page_data.metadata.get('links', [])
