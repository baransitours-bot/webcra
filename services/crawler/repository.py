"""
Crawler Repository - FUEL TRANSPORT LAYER

Handles data flow between the engine and the database.
The engine doesn't know about the database, only the repository.
"""

from typing import List, Optional
from shared.database import Database
from shared.models import CrawledPage, load_pages_from_rows


class CrawlerRepository:
    """
    Data access layer for crawler service.

    Responsibilities:
    - Fetch data from database
    - Store crawled pages
    - Check if URL already crawled
    """

    def __init__(self):
        """
        Initialize repository with MySQL database connection.
        
        Uses MySQL database from environment variables or defaults.
        """
        self.db = Database()

    def save_page(self, page: CrawledPage, session_id: Optional[str] = None) -> int:
        """
        Store a crawled page.

        Args:
            page: CrawledPage model
            session_id: Optional UUID of crawl session

        Returns:
            Page ID
        """
        return self.db.save_crawled_page(
            url=page.url,
            country=page.country,
            title=page.title,
            content=page.content,
            metadata=page.metadata,
            session_id=session_id
        )

    def save_page_with_session(self, page: CrawledPage, session_id: str) -> int:
        """
        Save page linked to a crawl session.

        Args:
            page: CrawledPage model
            session_id: UUID of crawl session

        Returns:
            Page ID
        """
        return self.save_page(page, session_id=session_id)

    def get_session_stats(self, session_id: str) -> dict:
        """
        Get statistics for a crawl session.

        Returns:
            {
                'session_id': str,
                'session_name': str,
                'pages_crawled': int,
                'countries': list,
                'status': str,
                'started_at': datetime,
                'completed_at': datetime
            }
        """
        sessions = self.db.get_crawl_sessions(limit=100)
        session = next((s for s in sessions if s['session_id'] == session_id), None)
        
        if not session:
            return None

        pages = self.db.get_pages_by_session(session_id)
        countries = list(set(p.country for p in pages))

        return {
            'session_id': session_id,
            'session_name': session['session_name'],
            'pages_crawled': len(pages),
            'countries': countries,
            'status': session['status'],
            'started_at': session['started_at'],
            'completed_at': session.get('completed_at')
        }

    def get_pages_by_country(self, country: str) -> List[CrawledPage]:
        """
        Get all pages for a country.

        Args:
            country: Country name

        Returns:
            List of CrawledPage objects
        """
        return self.db.get_pages(country=country)

    def url_exists(self, url: str) -> bool:
        """
        Check if URL has been crawled.

        Args:
            url: URL to check

        Returns:
            True if URL exists in database
        """
        pages = self.db.get_pages()
        return any(p.url == url for p in pages)

    def get_all_pages(self) -> List[CrawledPage]:
        """Get all crawled pages"""
        return self.db.get_pages()

    def get_sessions(self, limit: int = 50) -> List[dict]:
        """Get recent crawl sessions"""
        return self.db.get_sessions(limit=limit)

    def get_pages_by_session(self, session_id: str) -> List[CrawledPage]:
        """Get pages from a specific session"""
        rows = self.db.get_pages_by_session(session_id)
        return load_pages_from_rows(rows)

    def get_stats(self) -> dict:
        """Get general crawler stats"""
        return self.db.get_stats()
