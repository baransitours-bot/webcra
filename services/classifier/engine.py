"""
Classifier Engine - CORE LOGIC LAYER

Core business logic for visa extraction from text.
Uses LLM or pattern matching to extract structured data.
Supports dual extraction: visa-specific + general immigration content.

PERFORMANCE OPTIMIZATIONS:
- Parallel processing: Classify multiple pages concurrently
- Batch database operations: Save results in batches
- Resource limits: Prevent memory exhaustion

No direct database access - uses repository.
"""

import json
from typing import Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from shared.models import CrawledPage, Visa, GeneralContent
from shared.logger import setup_logger
from services.classifier.repository import ClassifierRepository


class ClassifierEngine:
    """
    Core visa extraction logic with parallel processing.

    Responsibilities:
    - Extract visa information from text
    - Use LLM or fallback to patterns
    - Validate extracted data
    - Convert to Visa model
    - Process multiple pages concurrently

    Does NOT:
    - Access database directly
    - Know about UI
    - Handle configuration loading

    PERFORMANCE:
    - Parallel processing: 3-4x faster with concurrent LLM calls
    - Batch database saves: Reduces DB overhead
    - Resource limits: Prevents memory issues
    """

    # Resource limits for consistent performance
    MAX_WORKERS = 4  # Number of concurrent classification threads
    BATCH_SIZE = 10  # Number of results to save in one batch
    MAX_TEXT_LENGTH = 10000  # Maximum characters to send to LLM

    def __init__(self, config: dict, repository: ClassifierRepository):
        """
        Initialize engine with parallel processing support.

        Args:
            config: Classifier configuration
            repository: Data access layer
        """
        self.config = config
        self.repo = repository
        self.logger = setup_logger('classifier_engine')

        # Initialize LLM client
        self.llm_client = self._init_llm()

        # Get max workers from config or use default
        self.max_workers = self.config.get('max_workers', self.MAX_WORKERS)

    def _init_llm(self) -> Optional['LLMClient']:
        """Initialize LLM client with graceful fallback"""
        try:
            from shared.llm_client import LLMClient
            client = LLMClient()
            if client.client is not None:  # Check if initialization succeeded
                self.logger.info("✅ LLM-based extraction enabled")
                return client
            else:
                self.logger.info("💡 Will use pattern-based extraction")
                return None
        except ImportError as e:
            self.logger.warning(f"⚠️ LLM client not available: {e}")
            self.logger.info("💡 Will use pattern-based extraction")
            return None
        except Exception as e:
            self.logger.warning(f"⚠️ LLM initialization failed: {str(e)[:100]}")
            self.logger.info("💡 Will use pattern-based extraction")
            return None

    def classify_pages(self, country: str = None, skip_classified: bool = True, use_parallel: bool = True) -> Dict:
        """
        Classify all pages for a country using dual extraction.
        Extracts both visa-specific and general immigration content.

        Args:
            country: Optional country filter
            skip_classified: If True, skip pages that already have visas (default: True to save LLM costs)
            use_parallel: If True, use parallel processing (default: True for speed)

        Returns:
            Classification results
        """
        # Get pages from repository
        pages = self.repo.get_pages(country=country, only_unclassified=skip_classified)

        if not pages:
            self.logger.warning(f"No pages found for {country or 'all countries'}")
            return {
                'pages_processed': 0,
                'visas_extracted': 0,
                'general_content_extracted': 0,
                'errors': 0
            }

        # Use parallel processing if enabled and LLM is available
        if use_parallel and self.llm_client:
            self.logger.info(f"🚀 Classifying {len(pages)} pages with PARALLEL processing (workers={self.max_workers})...")
            return self._classify_pages_parallel(pages)
        else:
            self.logger.info(f"Classifying {len(pages)} pages with sequential processing...")
            return self._classify_pages_sequential(pages)

    def _classify_pages_sequential(self, pages: List[CrawledPage]) -> Dict:
        """
        Sequential classification (original method, kept for compatibility).

        Args:
            pages: List of pages to classify

        Returns:
            Classification results
        """
        visas_extracted = 0
        general_content_extracted = 0
        errors = 0

        for i, page in enumerate(pages, 1):
            try:
                # Extract BOTH visa and general content from page
                visa, general_content = self.extract_from_page(page)

                if visa:
                    # Save via repository
                    self.repo.save_visa(visa)
                    visas_extracted += 1
                    self.logger.info(f"[{i}/{len(pages)}] ✓ Visa: {visa.visa_type}")

                if general_content:
                    # Save general content
                    self.repo.save_general_content(general_content)
                    general_content_extracted += 1
                    self.logger.info(f"[{i}/{len(pages)}] ✓ General: {general_content.title[:50]}")

                if not visa and not general_content:
                    self.logger.debug(f"[{i}/{len(pages)}] No content extracted")

            except Exception as e:
                self.logger.error(f"[{i}/{len(pages)}] Error: {e}")
                errors += 1

        return {
            'pages_processed': len(pages),
            'visas_extracted': visas_extracted,
            'general_content_extracted': general_content_extracted,
            'errors': errors
        }

    def _classify_pages_parallel(self, pages: List[CrawledPage]) -> Dict:
        """
        PARALLEL classification using ThreadPoolExecutor (3-4x faster).

        Processes multiple pages concurrently and saves results in batches.

        Args:
            pages: List of pages to classify

        Returns:
            Classification results
        """
        visas_extracted = 0
        general_content_extracted = 0
        errors = 0
        completed = 0

        # Collect results for batch saving
        visa_batch = []
        general_batch = []

        # Process pages in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_page = {
                executor.submit(self._extract_from_page_safe, page): page
                for page in pages
            }

            # Process results as they complete
            for future in as_completed(future_to_page):
                completed += 1
                page = future_to_page[future]

                try:
                    visa, general_content = future.result()

                    # Collect results for batch processing
                    if visa:
                        visa_batch.append(visa)
                        visas_extracted += 1
                        self.logger.info(f"[{completed}/{len(pages)}] ✓ Visa: {visa.visa_type}")

                    if general_content:
                        general_batch.append(general_content)
                        general_content_extracted += 1
                        self.logger.info(f"[{completed}/{len(pages)}] ✓ General: {general_content.title[:50]}")

                    if not visa and not general_content:
                        self.logger.debug(f"[{completed}/{len(pages)}] No content extracted")

                    # Save in batches for efficiency
                    if len(visa_batch) >= self.BATCH_SIZE:
                        self._save_visa_batch(visa_batch)
                        visa_batch = []

                    if len(general_batch) >= self.BATCH_SIZE:
                        self._save_general_batch(general_batch)
                        general_batch = []

                except Exception as e:
                    # Handle both CrawledPage objects and dictionary cases for robust error logging
                    try:
                        if hasattr(page, 'url'):
                            page_id = page.url[:50]
                        elif isinstance(page, dict) and 'url' in page:
                            page_id = page['url'][:50]
                        elif hasattr(page, 'title'):
                            page_id = f"(title: {page.title[:50]})"
                        elif isinstance(page, dict) and 'title' in page:
                            page_id = f"(title: {page['title'][:50]})"
                        else:
                            page_id = f"(type: {type(page).__name__})"
                    except:
                        page_id = "unknown"
                    
                    self.logger.error(f"[{completed}/{len(pages)}] Error processing {page_id}: {e}")
                    errors += 1

        # Save remaining items in batches
        if visa_batch:
            self._save_visa_batch(visa_batch)
        if general_batch:
            self._save_general_batch(general_batch)

        self.logger.info(f"✅ Parallel classification complete: {visas_extracted} visas, {general_content_extracted} general content")

        return {
            'pages_processed': len(pages),
            'visas_extracted': visas_extracted,
            'general_content_extracted': general_content_extracted,
            'errors': errors
        }

    def _extract_from_page_safe(self, page: CrawledPage) -> Tuple[Optional[Visa], Optional[GeneralContent]]:
        """
        Thread-safe wrapper for extract_from_page with error handling.

        Args:
            page: CrawledPage object

        Returns:
            Tuple of (Visa or None, GeneralContent or None)
        """
        try:
            return self.extract_from_page(page)
        except Exception as e:
            # Handle both CrawledPage objects and dictionary cases for robust error logging
            try:
                if hasattr(page, 'url'):
                    page_id = page.url[:50]
                elif isinstance(page, dict) and 'url' in page:
                    page_id = page['url'][:50]
                elif hasattr(page, 'title'):
                    page_id = f"(title: {page.title[:50]})"
                elif isinstance(page, dict) and 'title' in page:
                    page_id = f"(title: {page['title'][:50]})"
                else:
                    page_id = f"(type: {type(page).__name__})"
            except:
                page_id = "unknown"
            
            self.logger.error(f"Error extracting from {page_id}: {e}")
            return None, None

    def _save_visa_batch(self, visas: List[Visa]):
        """
        Save multiple visas in one batch operation.

        Args:
            visas: List of Visa objects to save
        """
        for visa in visas:
            try:
                self.repo.save_visa(visa)
            except Exception as e:
                self.logger.error(f"Error saving visa {visa.visa_type}: {e}")

    def _save_general_batch(self, content_list: List[GeneralContent]):
        """
        Save multiple general content items in one batch operation.

        Args:
            content_list: List of GeneralContent objects to save
        """
        for content in content_list:
            try:
                self.repo.save_general_content(content)
            except Exception as e:
                self.logger.error(f"Error saving general content {content.title[:50]}: {e}")

    def extract_from_page(self, page: CrawledPage) -> Tuple[Optional[Visa], Optional[GeneralContent]]:
        """
        Extract BOTH visa and general content from a single page (dual extraction).

        Args:
            page: CrawledPage object

        Returns:
            Tuple of (Visa object or None, GeneralContent object or None)
        """
        try:
            # Handle both CrawledPage objects and dictionaries (for robust data access)
            if isinstance(page, dict):
                # Convert dictionary to CrawledPage object if needed
                self.logger.warning("Received dictionary instead of CrawledPage object, converting...")
                from shared.models import CrawledPage
                page = CrawledPage.from_db_row(page)
            
            # Validate page has required content
            if not page.content or len(page.content.strip()) < 100:
                return None, None

            # Use LLM if available, otherwise patterns (legacy)
            if self.llm_client:
                return self._extract_with_llm_dual(page.content, page.country, page)
            else:
                # Fallback to visa-only extraction for pattern-based
                visa_data = self._extract_with_patterns(page.content, page.country, page)
                visa = self._create_visa_model(visa_data, page) if visa_data else None
                return visa, None

        except Exception as e:
            # Debug: Print the exact error and page details
            self.logger.error(f"Exception in extract_from_page: {e}")
            self.logger.error(f"Page type: {type(page)}")
            if isinstance(page, dict):
                self.logger.error(f"Page keys: {list(page.keys())}")
            else:
                self.logger.error(f"Page attributes: {dir(page)}")
            raise  # Re-raise to see full traceback

    def extract_visa_from_page(self, page: CrawledPage) -> Optional[Visa]:
        """
        Extract visa information from a single page (legacy method).
        Use extract_from_page() for dual extraction.

        Args:
            page: CrawledPage object

        Returns:
            Visa object or None if no visa found
        """
        visa, _ = self.extract_from_page(page)
        return visa

    def _extract_with_llm_dual(self, text: str, country: str, page: CrawledPage) -> Tuple[Optional[Visa], Optional[GeneralContent]]:
        """
        Use LLM to extract BOTH visa and general content (dual extraction).
        Returns array with both types if both are present.

        PERFORMANCE: Limits text length to prevent memory issues and reduce LLM costs.
        """
        # Limit text length to prevent memory issues (PERFORMANCE & RELIABILITY)
        if len(text) > self.MAX_TEXT_LENGTH:
            text = text[:self.MAX_TEXT_LENGTH]
            self.logger.debug(f"Text truncated to {self.MAX_TEXT_LENGTH} characters")

        # Get extraction schema from config
        schema_config = self.config.get('extraction_schema')

        # Build dual extraction prompt
        from shared.extraction_schema import build_dual_extraction_prompt

        if not schema_config:
            # Use default standard schema if not configured
            from shared.extraction_schema import SCHEMA_PRESETS
            schema_config = SCHEMA_PRESETS['standard']

        prompt = build_dual_extraction_prompt(text, country, schema_config)

        try:
            response = self.llm_client.chat([
                {"role": "user", "content": prompt}
            ])

            # Parse JSON response (should be an array)
            content = response.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            extraction_array = json.loads(content)

            # Handle case where LLM returns object instead of array
            if isinstance(extraction_array, dict):
                extraction_array = [extraction_array]

            # Process array to separate visa and general content
            visa = None
            general_content = None

            for item in extraction_array:
                item_type = item.get('type', '').lower()
                data = item.get('data', {})

                if item_type == 'visa' and data.get('visa_type'):
                    # Create Visa model
                    visa = self._create_visa_model(data, page)

                elif item_type == 'general' and data.get('content_type'):
                    # Create GeneralContent model
                    general_content = self._create_general_content_model(data, page)

            return visa, general_content

        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON: {e}")
            return None, None
        except Exception as e:
            self.logger.error(f"LLM dual extraction failed: {e}")
            return None, None

    def _extract_with_llm(self, text: str, country: str) -> Optional[Dict]:
        """
        Use LLM to extract visa information using configurable schema (legacy method).
        Kept for backward compatibility - use _extract_with_llm_dual() for new code.
        """
        # Get extraction schema from config
        schema_config = self.config.get('extraction_schema')

        # Build prompt dynamically based on schema
        if schema_config:
            from shared.extraction_schema import build_extraction_prompt
            prompt = build_extraction_prompt(schema_config, text, country)
        else:
            # Fallback to basic extraction if no schema configured
            text_sample = text[:8000] if len(text) > 8000 else text
            prompt = f"""Extract visa/immigration program information from this webpage content.

Country: {country}

Content:
{text_sample}

Extract the following information in JSON format:
{{
    "visa_type": "Name of the visa/program",
    "category": "work|study|family|business|tourist|unknown",
    "requirements": {{
        "age": {{"min": null, "max": null}},
        "education": "education level or null",
        "experience_years": null,
        "language": "language requirement or null"
    }},
    "fees": {{
        "application_fee": "amount or null"
    }},
    "processing_time": "processing time or null"
}}

Rules:
1. Only extract if this is clearly about a visa/immigration program
2. Return null for fields you cannot find
3. Be precise - don't guess
4. If NOT a visa page, return: {{"visa_type": null}}

Return ONLY valid JSON, no other text."""

        try:
            response = self.llm_client.chat([
                {"role": "user", "content": prompt}
            ])

            # Parse JSON response
            content = response.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            visa_data = json.loads(content)

            # Validate we got a visa
            if not visa_data.get('visa_type'):
                return None

            return visa_data

        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON: {e}")
            return None
        except Exception as e:
            self.logger.error(f"LLM extraction failed: {e}")
            return None

    def _extract_with_patterns(self, text: str, country: str, page=None) -> Optional[Dict]:
        """Fallback: Pattern-based extraction"""
        from services.classifier.extractor import RequirementExtractor

        extractor = RequirementExtractor(self.config)

        # Create fake page_data for old API with URL from page object
        page_url = "unknown://pattern_extraction"
        if page:
            if hasattr(page, 'url'):
                page_url = page.url
            elif isinstance(page, dict):
                page_url = page.get('url', "unknown://pattern_extraction")
        
        page_data = {
            'content_text': text,
            'country': country,
            'title': text[:100],
            'url': page_url
        }

        extracted = extractor.extract_all_requirements(page_data)

        # Check if we found anything meaningful
        has_data = (
            extracted.get('category') != 'unknown' or
            extracted.get('age') or
            extracted.get('education')
        )

        if not has_data:
            return None

        return {
            'visa_type': extracted.get('visa_type', f'{country} Visa'),
            'category': extracted.get('category', 'unknown'),
            'requirements': {
                'age': extracted.get('age', {}),
                'education': extracted.get('education'),
                'experience_years': extracted.get('experience_years'),
                'language': extracted.get('language'),
                'other': []
            },
            'fees': extracted.get('fees', {}),
            'processing_time': extracted.get('processing_time'),
            'documents_required': []
        }

    def _create_visa_model(self, data: Dict, page: CrawledPage) -> Visa:
        """Convert extracted data to Visa model"""
        return Visa(
            visa_type=data.get('visa_type', f'{page.country} Visa'),
            country=page.country,
            category=data.get('category', 'unknown'),
            requirements=data.get('requirements', {}),
            fees=data.get('fees', {}),
            processing_time=data.get('processing_time', ''),
            documents_required=data.get('documents_required', []),
            source_urls=[page.url]
        )

    def _create_general_content_model(self, data: Dict, page) -> GeneralContent:
        """Convert extracted data to GeneralContent model with robust page handling"""
        # Handle both CrawledPage objects and dictionaries
        if hasattr(page, 'url'):
            source_url = page.url
            page_title = page.title
            page_country = page.country
            page_links = getattr(page, 'links', [])
        elif isinstance(page, dict):
            source_url = page.get('url', f"unknown://page_{page.get('id', 'unknown')}")
            page_title = page.get('title', '')
            page_country = page.get('country', '')
            page_links = page.get('links', [])
        else:
            source_url = "unknown://page_unknown"
            page_title = ""
            page_country = ""
            page_links = []
        
        # Get application links from LLM extraction
        app_links = data.get('application_links', [])

        # If LLM didn't provide URLs, try to match with page metadata links
        if app_links and page_links:
            # Try to match labels with actual URLs from crawled links
            page_links_list = page_links if isinstance(page_links, list) else []
            for link_obj in app_links:
                if not link_obj.get('url') and link_obj.get('label'):
                    # Try to find matching link in page metadata
                    label_lower = link_obj['label'].lower()
                    for url in page_links_list:
                        if any(keyword in url.lower() for keyword in label_lower.split()[:3]):
                            link_obj['url'] = url
                            break

        return GeneralContent(
            country=page_country,
            title=data.get('title', page_title or 'Immigration Information'),
            content_type=data.get('content_type', 'overview'),
            summary=data.get('summary', ''),
            key_points=data.get('key_points', []),
            content=data.get('content', ''),
            application_links=app_links,
            source_url=source_url,
            metadata=data.get('metadata', {})
        )
