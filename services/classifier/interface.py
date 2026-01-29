"""
Classifier Interface - INTERACTION LAYER

Provides clean APIs for interacting with the classifier.

INTERIOR Interface: Python API for service-to-service communication
EXTERIOR Interface: Used by UI, CLI, and external systems
"""

from typing import List, Dict, Callable, Optional

from services.classifier.engine import ClassifierEngine
from services.classifier.repository import ClassifierRepository
from shared.logger import setup_logger
from shared.service_config import get_service_config


class ClassifierService:
    """
    INTERIOR Interface: Service-to-Service API

    Clean Python API that other services use.
    Handles setup, configuration, and provides simple methods.
    """

    def __init__(self):
        """Initialize classifier service with centralized configuration"""
        self.logger = setup_logger('classifier_service')

        # Load configuration from centralized system (DB > YAML defaults)
        config_loader = get_service_config()
        self.config = config_loader.get_classifier_config()

        # Initialize layers
        self.repo = ClassifierRepository()  # FUEL TRANSPORT
        self.engine = ClassifierEngine(self.config, self.repo)  # ENGINE

    def classify_country(self, country: str) -> Dict:
        """
        Classify all pages for a country.

        Args:
            country: Country name

        Returns:
            Classification results
        """
        return self.engine.classify_pages(country)

    def classify_all(self) -> Dict:
        """
        Classify all crawled pages.

        Returns:
            Classification results
        """
        return self.engine.classify_pages()

    def get_visas(self, country: Optional[str] = None) -> List:
        """
        Get extracted visas.

        Args:
            country: Optional country filter

        Returns:
            List of Visa objects
        """
        return self.repo.get_visas(country)

    def get_statistics(self) -> Dict:
        """
        Get classification statistics.

        Returns:
            Statistics dictionary
        """
        visas = self.repo.get_visas()
        pages = self.repo.get_pages()

        # Count by country
        by_country = {}
        for visa in visas:
            by_country[visa.country] = by_country.get(visa.country, 0) + 1

        return {
            'total_visas': len(visas),
            'total_pages': len(pages),
            'by_country': by_country,
            'countries': list(by_country.keys())
        }


class ClassifierController:
    """
    EXTERIOR Interface: UI/CLI Controller

    This is what the UI (Streamlit) and CLI interact with.
    Provides callback support for progress tracking.
    """

    def __init__(self):
        """Initialize controller with service"""
        self.service = ClassifierService()
        self.logger = setup_logger('classifier_controller')

    def classify_with_progress(
        self,
        country: Optional[str] = None,
        session_id: Optional[str] = None, # NEW: Filter by crawl session
        skip_classified: bool = True,
        on_start: Optional[Callable] = None,
        on_page: Optional[Callable] = None,
        on_visa_found: Optional[Callable] = None,
        on_general_found: Optional[Callable] = None,
        on_complete: Optional[Callable] = None,
        on_error: Optional[Callable] = None,
        create_bucket: bool = True
    ) -> Dict:
        """
        Classify with progress callbacks for UI using dual extraction.
        Extracts both visa-specific and general immigration content.

        Args:
            country: Optional country to classify
            session_id: Optional filter for a specific crawl session
            skip_classified: If True, skip pages that already have visas (default: True)
            on_start: Called when starting (total_pages)
            on_page: Called after each page (page_num, total, page_title)
            on_visa_found: Called when visa extracted (visa_dict)
            on_general_found: Called when general content extracted (content_dict)
            on_complete: Called when complete (results)
            on_error: Called on error (error_message)
            create_bucket: If True, create a classification bucket for tracking (default: True)

        Returns:
            Classification results with visas_extracted and general_content_extracted
        """
        try:
            # Get pages (filter by session if provided, skip already classified if requested)
            self.logger.info(f"Getting pages with country={country}, session_id={session_id}, only_unclassified={skip_classified}")
            
            if session_id:
                # Get pages for a specific session
                pages = self.service.repo.get_pages_by_session(session_id)
                # If country filter also provided, apply it manually or through repository if supported
                if country:
                    pages = [p for p in pages if p.country.lower() == country.lower()]
                # If skipping classified, filter them out
                if skip_classified:
                    # This is slightly inefficient but works without adding more DB methods
                    # In a real system, we'd add get_unclassified_pages_by_session
                    visited_urls = set()
                    visas = self.service.repo.get_visas(country)
                    for v in visas:
                        if v.source_urls:
                            visited_urls.update(v.source_urls)
                    pages = [p for p in pages if p.url not in visited_urls]
            else:
                pages = self.service.repo.get_pages(country, only_unclassified=skip_classified)
                
            self.logger.info(f"Found {len(pages)} pages")

            if not pages:
                if on_error:
                    msg = f"No pages found to classify"
                    if session_id: msg += f" for session {session_id}"
                    if country: msg += f" in country {country}"
                    on_error(msg)
                return {
                    'pages_processed': 0,
                    'visas_extracted': 0,
                    'general_content_extracted': 0,
                    'errors': 0,
                    'bucket_id': None
                }

            # Create bucket for tracking this classification run
            bucket_id = None
            if create_bucket:
                from datetime import datetime
                bucket_name = f"legacy_dual_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                try:
                    bucket_id = self.service.repo.create_bucket(
                        bucket_name=bucket_name,
                        classification_type='legacy_dual',
                        description=f"Legacy dual extraction: {len(pages)} pages" + 
                                   (f", session={session_id}" if session_id else "") +
                                   (f", country={country}" if country else ""),
                        config={
                            'skip_classified': skip_classified,
                            'country': country,
                            'session_id': session_id
                        }
                    )
                    self.logger.info(f"Created classification bucket: {bucket_id}")
                except Exception as e:
                    self.logger.warning(f"Could not create bucket: {e}")

            # Notify start
            if on_start:
                on_start(len(pages))

            # Process each page with dual extraction
            visas_extracted = 0
            general_content_extracted = 0
            errors = 0

            for i, page in enumerate(pages, 1):
                try:
                    # Notify progress
                    if on_page:
                        on_page(i, len(pages), page.title)

                    # Extract BOTH visa and general content
                    visa, general_content = self.service.engine.extract_from_page(page)

                    if visa:
                        # Save visa (legacy)
                        self.service.repo.save_visa(visa)
                        visas_extracted += 1

                        # Also save to flexible system for unified tracking
                        try:
                            self.service.repo.save_visa_as_classified(visa, source_page_id=getattr(page, 'id', None))
                        except Exception as e:
                            self.logger.debug(f"Could not save visa to classified_data: {e}")

                        # Notify
                        if on_visa_found:
                            on_visa_found(visa.to_dict())

                    if general_content:
                        # Save general content (legacy)
                        self.service.repo.save_general_content(general_content)
                        general_content_extracted += 1

                        # Also save to flexible system for unified tracking
                        try:
                            self.service.repo.save_general_content_as_classified(general_content, source_page_id=getattr(page, 'id', None))
                        except Exception as e:
                            self.logger.debug(f"Could not save general content to classified_data: {e}")

                        # Notify
                        if on_general_found:
                            on_general_found(general_content.to_dict())

                except Exception as e:
                    self.logger.error(f"Error processing page: {e}")
                    errors += 1
                    if on_error:
                        on_error(str(e))

            # Update bucket with final stats
            if bucket_id:
                try:
                    self.service.repo.update_bucket(
                        bucket_id=bucket_id,
                        status='completed',
                        pages_processed=len(pages),
                        items_extracted=visas_extracted + general_content_extracted,
                        errors=errors
                    )
                except Exception as e:
                    self.logger.warning(f"Could not update bucket: {e}")

            # Results
            results = {
                'pages_processed': len(pages),
                'visas_extracted': visas_extracted,
                'general_content_extracted': general_content_extracted,
                'errors': errors,
                'bucket_id': bucket_id
            }

            # Notify complete
            if on_complete:
                on_complete(results)

            return results

        except Exception as e:
            self.logger.error(f"Classification failed: {e}")
            if on_error:
                on_error(str(e))
            raise

    def validate_pages(self, country: Optional[str] = None) -> Dict:
        """
        Validate that pages exist for classification.

        Args:
            country: Optional country filter

        Returns:
            Validation results
        """
        pages = self.service.repo.get_pages(country)

        return {
            'has_pages': len(pages) > 0,
            'page_count': len(pages),
            'countries': list(set(p.country for p in pages))
        }

    def get_config(self) -> Dict:
        """Get current configuration"""
        return self.service.config

    def get_statistics(self) -> Dict:
        """Get classification statistics"""
        return self.service.get_statistics()


# Convenience functions for quick access

def classify_country(country: str) -> Dict:
    """
    Quick function to classify a single country.

    Args:
        country: Country name

    Returns:
        Classification results
    """
    service = ClassifierService()
    return service.classify_country(country)


def classify_all() -> Dict:
    """
    Quick function to classify all pages.

    Returns:
        Classification results
    """
    service = ClassifierService()
    return service.classify_all()
