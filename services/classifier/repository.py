"""
Classifier Repository - FUEL TRANSPORT LAYER

Handles data flow for the classifier service.
Gets crawled pages, saves extracted visas and general content.
Supports both legacy tables and new flexible classification system.
"""

from typing import List, Optional, Dict
from shared.database import Database
from shared.models import CrawledPage, Visa, GeneralContent, ClassifiedData, load_pages_from_rows


class ClassifierRepository:
    """
    Data access layer for classifier service.

    Responsibilities:
    - Fetch crawled pages from database
    - Save extracted visas to database
    - Save to unified classified_data table (new flexible system)
    - Check if page already classified
    """

    def __init__(self):
        self.db = Database()
        self._current_bucket_id = None

    def set_bucket_id(self, bucket_id: str):
        """Set the current classification bucket for tracking lineage"""
        self._current_bucket_id = bucket_id

    def get_pages(self, country: Optional[str] = None, only_unclassified: bool = False) -> List[CrawledPage]:
        """
        Get crawled pages to classify.

        Args:
            country: Optional country filter
            only_unclassified: If True, only return pages without visas (default: False for backward compatibility)

        Returns:
            List of CrawledPage objects
        """
        if only_unclassified:
            return self.db.get_unclassified_pages(country=country)
        else:
            return self.db.get_pages(country=country)

    def get_pages_by_ids(self, page_ids: List[int]) -> List[CrawledPage]:
        """
        Get specific pages by their IDs.
        
        Args:
            page_ids: List of page IDs to fetch
            
        Returns:
            List of CrawledPage objects
        """
        from sqlalchemy import text
        
        if not page_ids:
            return []
        
        with self.db.get_connection() as conn:
            placeholders = ','.join([':id_' + str(i) for i in range(len(page_ids))])
            params = {f'id_{i}': pid for i, pid in enumerate(page_ids)}
            
            result = conn.execute(text(f"""
                SELECT * FROM crawled_pages 
                WHERE id IN ({placeholders})
                ORDER BY crawled_at DESC
            """), params)
            
            from shared.models import load_pages_from_rows
            rows = [dict(row._mapping) for row in result.fetchall()]
            return load_pages_from_rows(rows)

    def get_pages_by_session(self, session_id: str) -> List[CrawledPage]:
        """
        Get pages from a specific crawl session.
        
        Args:
            session_id: The crawl session ID
            
        Returns:
            List of CrawledPage objects
        """
        rows = self.db.get_pages_by_session(session_id)
        return load_pages_from_rows(rows)

    def get_pages_by_url_pattern(self, pattern: str, country: Optional[str] = None) -> List[CrawledPage]:
        """
        Get pages matching a URL pattern.
        
        Args:
            pattern: URL pattern to match (case-insensitive)
            country: Optional country filter
            
        Returns:
            List of CrawledPage objects
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            query = """
                SELECT * FROM crawled_pages 
                WHERE is_latest = TRUE AND LOWER(url) LIKE :pattern
            """
            params = {'pattern': f'%{pattern.lower()}%'}
            
            if country:
                query += " AND country = :country"
                params['country'] = country
            
            query += " ORDER BY crawled_at DESC"
            
            result = conn.execute(text(query), params)
            
            from shared.models import load_pages_from_rows
            rows = [dict(row._mapping) for row in result.fetchall()]
            return load_pages_from_rows(rows)

    # ============ LEGACY METHODS (kept for backward compatibility) ============

    def save_visa(self, visa: Visa) -> int:
        """
        Save extracted visa to database (LEGACY).

        Args:
            visa: Visa model object

        Returns:
            Visa ID
        """
        return self.db.save_visa(
            visa_type=visa.visa_type,
            country=visa.country,
            category=visa.category,
            requirements=visa.requirements,
            fees=visa.fees,
            processing_time=visa.processing_time,
            documents_required=visa.documents_required,
            source_urls=visa.source_urls
        )

    def get_visas(self, country: Optional[str] = None) -> List[Visa]:
        """
        Get all extracted visas (LEGACY).

        Args:
            country: Optional country filter

        Returns:
            List of Visa objects
        """
        return self.db.get_visas(country=country)

    def get_visa_count(self) -> int:
        """Get total number of visas (LEGACY)"""
        return len(self.db.get_visas())

    def save_general_content(self, content: GeneralContent) -> int:
        """
        Save extracted general immigration content to database (LEGACY).

        Args:
            content: GeneralContent model object

        Returns:
            Content ID
        """
        return self.db.save_general_content(
            country=content.country,
            title=content.title,
            content_type=content.content_type,
            summary=content.summary,
            key_points=content.key_points,
            content=content.content,
            application_links=content.application_links,
            source_url=content.source_url,
            metadata=content.metadata
        )

    def get_general_content(self, country: Optional[str] = None) -> List[GeneralContent]:
        """
        Get all extracted general content (LEGACY).

        Args:
            country: Optional country filter

        Returns:
            List of GeneralContent objects
        """
        return self.db.get_general_content(country=country)

    # ============ FLEXIBLE CLASSIFICATION METHODS ============

    def save_classified_data(
        self,
        classification_type: str,
        schema_template_id: str,
        data: Dict,
        title: str = "",
        country: str = "",
        source_page_id: int = None,
        validation_status: str = "pending",
        validation_errors: List = None
    ) -> int:
        """
        Save classified data to the unified table.
        
        Args:
            classification_type: Type of classification (visa, general_content, etc.)
            schema_template_id: Template used for extraction
            data: Extracted data as dict
            title: Title for easy searching
            country: Country for filtering
            source_page_id: Source page ID
            validation_status: valid, invalid, or pending
            validation_errors: List of validation errors
            
        Returns:
            ID of saved record
        """
        return self.db.save_classified_data(
            classification_type=classification_type,
            schema_template_id=schema_template_id,
            data=data,
            title=title,
            country=country,
            bucket_id=self._current_bucket_id,
            source_page_id=source_page_id,
            validation_status=validation_status,
            validation_errors=validation_errors
        )

    def save_visa_as_classified(self, visa: Visa, source_page_id: int = None) -> int:
        """
        Save a Visa using the new flexible system.
        
        Args:
            visa: Visa model object
            source_page_id: Source page ID
            
        Returns:
            ID of saved record
        """
        data = {
            'visa_type': visa.visa_type,
            'country': visa.country,
            'category': visa.category,
            'requirements': visa.requirements,
            'fees': visa.fees,
            'processing_time': visa.processing_time,
            'documents_required': visa.documents_required,
            'source_urls': visa.source_urls
        }
        
        return self.save_classified_data(
            classification_type='visa',
            schema_template_id='visa_template_v1',
            data=data,
            title=visa.visa_type,
            country=visa.country,
            source_page_id=source_page_id
        )

    def save_general_content_as_classified(self, content: GeneralContent, source_page_id: int = None) -> int:
        """
        Save GeneralContent using the new flexible system.
        
        Args:
            content: GeneralContent model object
            source_page_id: Source page ID
            
        Returns:
            ID of saved record
        """
        data = {
            'title': content.title,
            'content_type': content.content_type,
            'country': content.country,
            'summary': content.summary,
            'key_points': content.key_points,
            'content': content.content,
            'application_links': content.application_links,
            'source_url': content.source_url,
            'metadata': content.metadata
        }
        
        return self.save_classified_data(
            classification_type='general_content',
            schema_template_id='general_content_template_v1',
            data=data,
            title=content.title,
            country=content.country,
            source_page_id=source_page_id
        )

    def get_classified_data(
        self,
        classification_type: str = None,
        schema_template_id: str = None,
        bucket_id: str = None,
        country: str = None,
        limit: int = None
    ) -> List[ClassifiedData]:
        """
        Get classified data with flexible filtering.
        
        Args:
            classification_type: Filter by type
            schema_template_id: Filter by template
            bucket_id: Filter by bucket
            country: Filter by country
            limit: Max results
            
        Returns:
            List of ClassifiedData objects
        """
        rows = self.db.get_classified_data(
            classification_type=classification_type,
            schema_template_id=schema_template_id,
            bucket_id=bucket_id,
            country=country,
            limit=limit
        )
        return [ClassifiedData.from_db_row(row) for row in rows]

    def get_classified_data_count(self, classification_type: str = None) -> int:
        """Get count of classified data items"""
        rows = self.db.get_classified_data(classification_type=classification_type)
        return len(rows)

    # ============ BUCKET MANAGEMENT ============

    def create_bucket(
        self,
        bucket_name: str,
        classification_type: str = None,
        schema_template_id: str = None,
        description: str = "",
        config: Dict = None
    ) -> str:
        """
        Create a new classification bucket.
        
        Returns:
            bucket_id
        """
        bucket_id = self.db.create_classification_bucket(
            bucket_name=bucket_name,
            classification_type=classification_type,
            schema_template_id=schema_template_id,
            description=description,
            config=config
        )
        self._current_bucket_id = bucket_id
        return bucket_id

    def update_bucket(
        self,
        bucket_id: str,
        status: str = None,
        pages_processed: int = None,
        items_extracted: int = None,
        errors: int = None
    ):
        """Update a classification bucket"""
        self.db.update_classification_bucket(
            bucket_id=bucket_id,
            status=status,
            pages_processed=pages_processed,
            items_extracted=items_extracted,
            errors=errors
        )

    def get_buckets(
        self,
        classification_type: str = None,
        status: str = None,
        limit: int = None
    ) -> List[Dict]:
        """Get classification buckets"""
        return self.db.get_classification_buckets(
            classification_type=classification_type,
            status=status,
            limit=limit
        )
