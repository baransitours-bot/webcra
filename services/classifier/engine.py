"""
Classifier Engine - CORE LOGIC LAYER

Core business logic for data extraction from text.
Uses LLM or pattern matching to extract structured data.
Supports dual extraction: visa-specific + general immigration content.

ALL DATA SAVED TO classified_data TABLE:
- No legacy visas/general_content tables
- Dynamic prompts from schema templates
- Tracks classification runs in buckets

PERFORMANCE OPTIMIZATIONS:
- Parallel processing: Classify multiple pages concurrently
- Batch database operations: Save results in batches
- Resource limits: Prevent memory exhaustion

No direct database access - uses repository.
"""

import json
from typing import Dict, List, Optional, Tuple, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from shared.models import CrawledPage, ClassifiedData
from shared.logger import setup_logger
from services.classifier.repository import ClassifierRepository


class ClassifierEngine:
    """
    Core extraction logic with parallel processing.

    Responsibilities:
    - Extract visa and content information from text
    - Use LLM or fallback to patterns
    - Validate extracted data
    - Save to unified classified_data table
    - Process multiple pages concurrently
    - Support flexible classification with dynamic templates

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

        # Setup logger with file output
        from datetime import datetime
        log_filename = f"classifier_{datetime.now().strftime('%Y%m%d')}.log"
        self.logger = setup_logger('classifier_engine', log_file=log_filename)

        # Initialize LLM client
        self.llm_client = self._init_llm()

        # Get max workers from config or use default
        self.max_workers = self.config.get('max_workers', self.MAX_WORKERS)
        
        # Template manager for flexible classification
        self._template_manager = None

    def _init_llm(self) -> Optional['LLMClient']:
        """Initialize LLM client with graceful fallback"""
        self.logger.info("=" * 60)
        self.logger.info("Initializing LLM client...")
        try:
            from shared.llm_client import LLMClient
            self.logger.info("✓ LLMClient imported successfully")

            client = LLMClient()
            self.logger.info(f"✓ LLMClient instantiated")

            if client.client is not None:  # Check if initialization succeeded
                self.logger.info(f"✅ LLM client initialized successfully!")
                self.logger.info(f"   Provider: {client.provider}")
                self.logger.info(f"   LLM-based extraction ENABLED")
                self.logger.info("=" * 60)
                return client
            else:
                self.logger.warning("❌ LLM client.client is None (initialization failed)")
                self.logger.warning("   Reason: Check API key in .env file")
                self.logger.info("💡 Falling back to pattern-based extraction")
                self.logger.info("=" * 60)
                return None
        except ImportError as e:
            self.logger.error(f"❌ ImportError: Could not import LLMClient")
            self.logger.error(f"   Error: {e}")
            self.logger.info("💡 Falling back to pattern-based extraction")
            self.logger.info("=" * 60)
            return None
        except Exception as e:
            self.logger.error(f"❌ Exception during LLM initialization")
            self.logger.error(f"   Error type: {type(e).__name__}")
            self.logger.error(f"   Error message: {str(e)}")
            import traceback
            self.logger.error(f"   Traceback:\n{traceback.format_exc()}")
            self.logger.info("💡 Falling back to pattern-based extraction")
            self.logger.info("=" * 60)
            return None

    @property
    def template_manager(self):
        """Lazy-load template manager"""
        if self._template_manager is None:
            from services.schema_templates.manager import SchemaTemplateManager
            self._template_manager = SchemaTemplateManager()
        return self._template_manager

    # ============ FLEXIBLE CLASSIFICATION METHODS ============

    def classify_pages_flexible(
        self,
        pages: List[CrawledPage],
        classification_type: str,
        schema_template_id: str,
        bucket_name: str = None,
        on_progress: Callable[[int, int, str], None] = None,
        on_item_extracted: Callable[[Dict], None] = None,
        use_parallel: bool = True
    ) -> Dict:
        """
        Classify pages using flexible schema templates.
        
        This is the new preferred method for classification.
        Uses dynamic prompts from templates and saves to unified classified_data table.
        
        Args:
            pages: List of CrawledPage objects to classify
            classification_type: Type of classification (e.g., 'visa', 'general_content')
            schema_template_id: Template to use for extraction
            bucket_name: Optional name for the classification bucket
            on_progress: Callback for progress updates (current, total, page_title)
            on_item_extracted: Callback when an item is extracted (data)
            use_parallel: Whether to use parallel processing
            
        Returns:
            Dict with classification results
        """
        if not pages:
            self.logger.warning("No pages to classify")
            return {
                'pages_processed': 0,
                'items_extracted': 0,
                'errors': 0,
                'bucket_id': None
            }

        # Get template
        template = self.template_manager.get_template(schema_template_id)
        if not template:
            raise ValueError(f"Template '{schema_template_id}' not found")

        # Create bucket for tracking
        bucket_id = None
        if bucket_name:
            bucket_id = self.repo.create_bucket(
                bucket_name=bucket_name,
                classification_type=classification_type,
                schema_template_id=schema_template_id,
                description=f"Classification run with {len(pages)} pages",
                config={
                    'parallel': use_parallel,
                    'template': schema_template_id
                }
            )
            self.logger.info(f"Created classification bucket: {bucket_id}")

        # Run classification
        if use_parallel and self.llm_client:
            result = self._classify_pages_flexible_parallel(
                pages=pages,
                classification_type=classification_type,
                template=template,
                on_progress=on_progress,
                on_item_extracted=on_item_extracted
            )
        else:
            result = self._classify_pages_flexible_sequential(
                pages=pages,
                classification_type=classification_type,
                template=template,
                on_progress=on_progress,
                on_item_extracted=on_item_extracted
            )

        # Update bucket with final stats
        if bucket_id:
            self.repo.update_bucket(
                bucket_id=bucket_id,
                status='completed',
                pages_processed=result['pages_processed'],
                items_extracted=result['items_extracted'],
                errors=result['errors']
            )

        result['bucket_id'] = bucket_id
        return result

    def _classify_pages_flexible_sequential(
        self,
        pages: List[CrawledPage],
        classification_type: str,
        template,
        on_progress: Callable = None,
        on_item_extracted: Callable = None
    ) -> Dict:
        """Sequential flexible classification"""
        items_extracted = 0
        errors = 0

        for i, page in enumerate(pages, 1):
            try:
                page_title = getattr(page, 'title', 'Unknown')[:60]
                if on_progress:
                    on_progress(i, len(pages), page_title)

                data = self._extract_with_template(page, template)

                if data:
                    # Validate data against template
                    is_valid, validation_errors = template.validate_data(data)
                    
                    # Save to database
                    self.repo.save_classified_data(
                        classification_type=classification_type,
                        schema_template_id=template.template_id,
                        data=data,
                        title=data.get('title', data.get('visa_type', page_title)),
                        country=getattr(page, 'country', ''),
                        source_page_id=getattr(page, 'id', None),
                        validation_status='valid' if is_valid else 'invalid',
                        validation_errors=validation_errors if validation_errors else None
                    )
                    
                    items_extracted += 1
                    self.logger.info(f"[{i}/{len(pages)}] ✅ Extracted: {data.get('title', data.get('visa_type', 'item'))[:50]}")
                    
                    if on_item_extracted:
                        on_item_extracted(data)
                else:
                    self.logger.debug(f"[{i}/{len(pages)}] No content extracted")

            except Exception as e:
                self.logger.error(f"[{i}/{len(pages)}] Error: {e}")
                errors += 1

        return {
            'pages_processed': len(pages),
            'items_extracted': items_extracted,
            'errors': errors
        }

    def _classify_pages_flexible_parallel(
        self,
        pages: List[CrawledPage],
        classification_type: str,
        template,
        on_progress: Callable = None,
        on_item_extracted: Callable = None
    ) -> Dict:
        """Parallel flexible classification"""
        items_extracted = 0
        errors = 0
        completed = 0
        results_batch = []

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_page = {
                executor.submit(self._extract_with_template_safe, page, template): page
                for page in pages
            }

            for future in as_completed(future_to_page):
                completed += 1
                page = future_to_page[future]
                page_title = getattr(page, 'title', 'Unknown')[:60]

                try:
                    if on_progress:
                        on_progress(completed, len(pages), page_title)

                    data = future.result()

                    if data:
                        # Validate data
                        is_valid, validation_errors = template.validate_data(data)
                        
                        # Collect for batch save
                        results_batch.append({
                            'classification_type': classification_type,
                            'schema_template_id': template.template_id,
                            'data': data,
                            'title': data.get('title', data.get('visa_type', page_title)),
                            'country': getattr(page, 'country', ''),
                            'source_page_id': getattr(page, 'id', None),
                            'validation_status': 'valid' if is_valid else 'invalid',
                            'validation_errors': validation_errors if validation_errors else None
                        })
                        
                        items_extracted += 1
                        self.logger.info(f"[{completed}/{len(pages)}] ✅ Extracted: {data.get('title', data.get('visa_type', 'item'))[:50]}")
                        
                        if on_item_extracted:
                            on_item_extracted(data)

                        # Batch save
                        if len(results_batch) >= self.BATCH_SIZE:
                            self._save_classified_batch(results_batch)
                            results_batch = []
                    else:
                        self.logger.debug(f"[{completed}/{len(pages)}] No content extracted")

                except Exception as e:
                    self.logger.error(f"[{completed}/{len(pages)}] Error: {e}")
                    errors += 1

        # Save remaining batch
        if results_batch:
            self._save_classified_batch(results_batch)

        return {
            'pages_processed': len(pages),
            'items_extracted': items_extracted,
            'errors': errors
        }

    def _save_classified_batch(self, batch: List[Dict]):
        """Save a batch of classified data items"""
        for item in batch:
            try:
                self.repo.save_classified_data(**item)
            except Exception as e:
                self.logger.error(f"Error saving classified data: {e}")

    def _extract_with_template(self, page: CrawledPage, template) -> Optional[Dict]:
        """
        Extract data from a page using a schema template.
        
        Args:
            page: CrawledPage object
            template: SchemaTemplate object
            
        Returns:
            Extracted data as dict, or None if extraction failed
        """
        if not self.llm_client:
            self.logger.warning("LLM client not available for template extraction")
            return None

        # Get page content
        content = getattr(page, 'content', '')
        if not content or len(content.strip()) < 100:
            return None

        # Limit text length
        if len(content) > self.MAX_TEXT_LENGTH:
            content = content[:self.MAX_TEXT_LENGTH]

        # Build prompt from template
        country = getattr(page, 'country', '')
        prompt = self.template_manager.build_extraction_prompt(
            template_id=template.template_id,
            content=content,
            country=country
        )

        try:
            # Call LLM
            response = self._call_llm_with_retry(prompt)
            
            if not response:
                return None

            # Parse JSON response
            data = self._parse_llm_json_response(response)
            
            if not data:
                return None

            # Add source URL if available
            if hasattr(page, 'url'):
                data['source_url'] = page.url

            return data

        except Exception as e:
            self.logger.error(f"Template extraction failed: {e}")
            return None

    def _extract_with_template_safe(self, page: CrawledPage, template) -> Optional[Dict]:
        """Thread-safe wrapper for template extraction"""
        try:
            return self._extract_with_template(page, template)
        except Exception as e:
            self.logger.error(f"Template extraction error: {e}")
            return None

    def _call_llm_with_retry(self, prompt: str, max_retries: int = 2) -> Optional[str]:
        """Call LLM with retry logic"""
        for attempt in range(max_retries + 1):
            try:
                # Get LLM configuration
                if self.llm_client.config_manager:
                    llm_config = self.llm_client.config_manager.get_llm_config()
                    model = llm_config.get('model')
                    
                    # Preference: classifier-specific settings > global LLM settings > default
                    temperature = self.llm_client.config_manager.get('classifier.temperature')
                    if temperature is None:
                        temperature = llm_config.get('temperature', 0.3)
                    
                    max_tokens = self.llm_client.config_manager.get('classifier.max_tokens')
                    if max_tokens is None:
                        max_tokens = llm_config.get('max_tokens', 4000)
                else:
                    model = "google/gemini-2.0-flash-001:free"
                    temperature = 0.3
                    max_tokens = 4000

                response = self.llm_client.client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=float(temperature),
                    max_tokens=int(max_tokens)
                )
                return response.choices[0].message.content
            except Exception as e:
                if attempt < max_retries:
                    self.logger.warning(f"LLM call failed (attempt {attempt + 1}), retrying: {e}")
                    import time
                    time.sleep(1)
                else:
                    self.logger.error(f"LLM call failed after {max_retries + 1} attempts: {e}")
                    return None
        return None

    def _parse_llm_json_response(self, response: str) -> Optional[Dict]:
        """Parse JSON from LLM response with error handling"""
        if not response:
            return None

        content = response.strip()

        # Check for empty or non-JSON response
        if not content or (not content.startswith('[') and not content.startswith('{')):
            # Try to extract JSON from markdown code blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            if not content.startswith('[') and not content.startswith('{'):
                self.logger.warning("LLM returned non-JSON response")
                return None

        try:
            # Find the JSON portion
            start_idx = min(
                content.find('[') if '[' in content else len(content),
                content.find('{') if '{' in content else len(content)
            )
            
            if start_idx >= len(content):
                return None

            # Find matching end bracket
            open_char = content[start_idx]
            close_char = ']' if open_char == '[' else '}'
            depth = 0
            end_idx = start_idx
            
            for i in range(start_idx, len(content)):
                if content[i] == open_char:
                    depth += 1
                elif content[i] == close_char:
                    depth -= 1
                    if depth == 0:
                        end_idx = i + 1
                        break

            json_str = content[start_idx:end_idx]
            data = json.loads(json_str)

            # If it's an array, return the first item (or dict if single object)
            if isinstance(data, list):
                return data[0] if data else None
            return data

        except json.JSONDecodeError as e:
            self.logger.error(f"JSON parsing failed: {e}")
            return None

    # ============ LEGACY CLASSIFICATION METHODS ============

    def classify_pages(self, country: str = None, skip_classified: bool = True, use_parallel: bool = True) -> Dict:
        """
        Classify all pages for a country using dual extraction (LEGACY METHOD).
        Extracts both visa-specific and general immigration content.
        
        For new code, prefer classify_pages_flexible() which uses dynamic templates.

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
                    # Save via repository to classified_data
                    page_id = getattr(page, 'id', None)
                    self.repo.save_visa_as_classified(visa, source_page_id=page_id)
                    visas_extracted += 1
                    self.logger.info(f"[{i}/{len(pages)}] ✓ Visa: {visa['visa_type']}")

                if general_content:
                    # Save general content to classified_data
                    page_id = getattr(page, 'id', None)
                    self.repo.save_general_content_as_classified(general_content, source_page_id=page_id)
                    general_content_extracted += 1
                    self.logger.info(f"[{i}/{len(pages)}] ✓ General: {general_content['title'][:50]}")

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
                        visa_batch.append((visa, page))
                        visas_extracted += 1
                        self.logger.info(f"[{completed}/{len(pages)}] ✓ Visa: {visa['visa_type']}")

                    if general_content:
                        general_batch.append((general_content, page))
                        general_content_extracted += 1
                        self.logger.info(f"[{completed}/{len(pages)}] ✓ General: {general_content['title'][:50]}")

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

    def _extract_from_page_safe(self, page: CrawledPage) -> Tuple[Optional[Dict], Optional[Dict]]:
        """
        Thread-safe wrapper for extract_from_page with error handling.

        Args:
            page: CrawledPage object

        Returns:
            Tuple of (visa_data dict or None, general_content_data dict or None)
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

    def _save_visa_batch(self, visas: list):
        """
        Save multiple visas in one batch operation.

        Args:
            visas: List of (visa_data, page) tuples to save
        """
        for visa_data, page in visas:
            try:
                page_id = getattr(page, 'id', None)
                self.repo.save_visa_as_classified(visa_data, source_page_id=page_id)
            except Exception as e:
                self.logger.error(f"Error saving visa {visa_data.get('visa_type', 'unknown')}: {e}")

    def _save_general_batch(self, content_list: list):
        """
        Save multiple general content items in one batch operation.

        Args:
            content_list: List of (content_data, page) tuples to save
        """
        for content_data, page in content_list:
            try:
                page_id = getattr(page, 'id', None)
                self.repo.save_general_content_as_classified(content_data, source_page_id=page_id)
            except Exception as e:
                self.logger.error(f"Error saving general content {content_data.get('title', 'unknown')[:50]}: {e}")

    def extract_from_page(self, page: CrawledPage) -> Tuple[Optional[Dict], Optional[Dict]]:
        """
        Extract BOTH visa and general content from a single page (dual extraction).

        Args:
            page: CrawledPage object

        Returns:
            Tuple of (visa_data dict or None, general_content_data dict or None)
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
                self.logger.debug(f"Using LLM extraction for: {page.title[:50]}")
                return self._extract_with_llm_dual(page.content, page.country, page)
            else:
                self.logger.info(f"⚠️ Using PATTERN extraction (LLM not available) for: {page.title[:50]}")
                # Fallback to visa-only extraction for pattern-based
                visa_data = self._extract_with_patterns(page.content, page.country, page)
                visa = self._create_visa_data(visa_data, page) if visa_data else None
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

    def extract_visa_from_page(self, page: CrawledPage) -> Optional[Dict]:
        """
        Extract visa information from a single page.
        Use extract_from_page() for dual extraction.

        Args:
            page: CrawledPage object

        Returns:
            visa_data dict or None if no visa found
        """
        visa, _ = self.extract_from_page(page)
        return visa

    def _extract_with_llm_dual(self, text: str, country: str, page: CrawledPage) -> Tuple[Optional[Dict], Optional[Dict]]:
        """
        Use LLM to extract BOTH visa and general content (dual extraction).
        Returns dicts for both types if both are present.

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
            self.logger.debug(f"Calling LLM API...")
            # Override max_tokens for extraction - need more for detailed JSON
            original_chat = self.llm_client.chat

            # Temporarily increase max_tokens for this call
            def chat_with_more_tokens(messages):
                if self.llm_client.config_manager:
                    llm_config = self.llm_client.config_manager.get_llm_config()
                    model = llm_config.get('model')
                    
                    # Preference: classifier-specific settings > global LLM settings > default
                    temperature = self.llm_client.config_manager.get('classifier.temperature')
                    if temperature is None:
                        temperature = llm_config.get('temperature', 0.3)
                    
                    max_tokens = self.llm_client.config_manager.get('classifier.max_tokens')
                    if max_tokens is None:
                        max_tokens = llm_config.get('max_tokens', 4000)
                else:
                    model = "google/gemini-2.0-flash-001:free"
                    temperature = 0.3
                    max_tokens = 4000

                response = self.llm_client.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=float(temperature),
                    max_tokens=int(max_tokens)
                )
                return response.choices[0].message.content

            response = chat_with_more_tokens([{"role": "user", "content": prompt}])
            self.logger.debug(f"LLM response received: {len(response)} chars")

            # Parse JSON response (should be an array)
            content = response.strip()

            # Check if LLM refused or returned non-JSON text
            if not content:
                self.logger.warning(f"⚠️ LLM returned empty response")
                return None, None

            # Handle markdown code blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            # Check if it starts with [ or { (valid JSON)
            if not content.startswith('[') and not content.startswith('{'):
                self.logger.warning(f"⚠️ LLM returned non-JSON text: {content[:100]}...")
                return None, None

            # Try to extract just the JSON part if there's extra text
            # Find the first [ or { and last ] or }
            start_idx = min(
                content.find('[') if '[' in content else len(content),
                content.find('{') if '{' in content else len(content)
            )

            if start_idx < len(content):
                # Find matching closing bracket/brace
                if content[start_idx] == '[':
                    # Count brackets to find the end
                    bracket_count = 0
                    end_idx = start_idx
                    for i in range(start_idx, len(content)):
                        if content[i] == '[':
                            bracket_count += 1
                        elif content[i] == ']':
                            bracket_count -= 1
                            if bracket_count == 0:
                                end_idx = i + 1
                                break
                    content = content[start_idx:end_idx]
                elif content[start_idx] == '{':
                    bracket_count = 0
                    end_idx = start_idx
                    for i in range(start_idx, len(content)):
                        if content[i] == '{':
                            bracket_count += 1
                        elif content[i] == '}':
                            bracket_count -= 1
                            if bracket_count == 0:
                                end_idx = i + 1
                                break
                    content = content[start_idx:end_idx]

            extraction_array = json.loads(content)
            self.logger.debug(f"JSON parsed successfully: {type(extraction_array)}")

            # Handle case where LLM returns object instead of array
            if isinstance(extraction_array, dict):
                extraction_array = [extraction_array]

            # Process array to separate visa and general content
            visa = None
            general_content = None

            for item in extraction_array:
                item_type = item.get('type', '').lower()
                data = item.get('data', {})

                # Normalize data to fix common LLM mistakes
                data = self._normalize_llm_data(data, item_type)

                if item_type == 'visa' and data.get('visa_type'):
                    # Create visa dict
                    visa = self._create_visa_data(data, page)
                    self.logger.info(f"✅ LLM extracted VISA: {visa['visa_type']}")

                elif item_type == 'general' and data.get('content_type'):
                    # Create general content dict
                    general_content = self._create_general_content_data(data, page)
                    self.logger.info(f"✅ LLM extracted GENERAL: {general_content['title'][:50]}")

            if not visa and not general_content:
                self.logger.warning(f"⚠️ LLM returned no extractable content")

            return visa, general_content

        except json.JSONDecodeError as e:
            self.logger.error(f"❌ JSON parsing failed: {e}")
            self.logger.error(f"Response was: {response[:400]}...")

            # Check if it looks like truncated JSON
            if "Unterminated string" in str(e) or "Expecting" in str(e):
                self.logger.warning(f"⚠️ Looks like truncated JSON (hit token limit)")
                self.logger.warning(f"   Try shortening the input text or increasing max_tokens")

            # Try to salvage partial JSON for general content
            # Sometimes we can extract the first object even if the rest is broken
            try:
                # Try to find and extract just the first complete object
                if '"type": "general"' in content or '"type": "visa"' in content:
                    # Find first { and try to parse up to matching }
                    start = content.find('{')
                    if start >= 0:
                        depth = 0
                        for i in range(start, len(content)):
                            if content[i] == '{':
                                depth += 1
                            elif content[i] == '}':
                                depth -= 1
                                if depth == 0:
                                    # Try to parse just this one object
                                    partial = '[' + content[start:i+1] + ']'
                                    try:
                                        extraction_array = json.loads(partial)
                                        self.logger.warning(f"⚠️ Salvaged partial data from truncated response")

                                        # Continue with normalization
                                        for item in extraction_array:
                                            item_type = item.get('type', '').lower()
                                            data = item.get('data', {})
                                            data = self._normalize_llm_data(data, item_type)

                                            if item_type == 'visa' and data.get('visa_type'):
                                                visa = self._create_visa_data(data, page)
                                                self.logger.info(f"✅ LLM extracted VISA (partial): {visa['visa_type']}")
                                                return visa, None
                                            elif item_type == 'general' and data.get('content_type'):
                                                general_content = self._create_general_content_data(data, page)
                                                self.logger.info(f"✅ LLM extracted GENERAL (partial): {general_content['title'][:50]}")
                                                return None, general_content
                                    except:
                                        pass
                                    break
            except Exception:
                pass

            return None, None
        except Exception as e:
            self.logger.error(f"❌ LLM extraction exception: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            return None, None

    def _normalize_llm_data(self, data: Dict, item_type: str) -> Dict:
        """
        Normalize LLM response data to fix common formatting mistakes.

        Args:
            data: Raw data from LLM
            item_type: 'visa' or 'general'

        Returns:
            Normalized data dict
        """
        if item_type == 'visa':
            # Fix requirements if returned as array instead of dict
            if 'requirements' in data and isinstance(data['requirements'], list):
                self.logger.warning(f"⚠️ LLM returned requirements as array, converting to dict")
                # Convert array to other field
                data['requirements'] = {
                    'other': data['requirements']
                }

            # Ensure requirements is a dict with proper structure
            if 'requirements' in data and isinstance(data['requirements'], dict):
                reqs = data['requirements']
                # Ensure age is dict if it exists and is not already
                if 'age' in reqs and not isinstance(reqs['age'], dict):
                    if reqs['age']:
                        data['requirements']['age'] = {'min': None, 'max': None, 'note': str(reqs['age'])}
                    else:
                        data['requirements']['age'] = {}

            # Fix fees if returned as array instead of dict
            if 'fees' in data:
                if isinstance(data['fees'], list):
                    self.logger.warning(f"⚠️ LLM returned fees as array, converting to dict")
                    # Try to extract meaningful fee info
                    fee_list = data['fees']
                    if fee_list:
                        # If first item looks like a number, treat as application fee
                        if isinstance(fee_list[0], (int, float)):
                            data['fees'] = {'application_fee': str(fee_list[0])}
                        else:
                            data['fees'] = {'other': ', '.join(str(f) for f in fee_list)}
                    else:
                        data['fees'] = {}
                elif not isinstance(data['fees'], dict):
                    # Single value - convert to dict
                    data['fees'] = {'application_fee': str(data['fees'])}

        elif item_type == 'general':
            # Fix application_links if returned as strings instead of objects
            if 'application_links' in data and isinstance(data['application_links'], list):
                fixed_links = []
                for link in data['application_links']:
                    if isinstance(link, str):
                        # Convert string to proper object
                        self.logger.warning(f"⚠️ LLM returned link as string, converting to object")
                        # If it looks like a URL, use it as URL with generic label
                        if link.startswith('http'):
                            fixed_links.append({'label': 'Application Link', 'url': link})
                        else:
                            # It's probably a label without URL
                            fixed_links.append({'label': link, 'url': None})
                    elif isinstance(link, dict):
                        # Ensure it has both keys
                        if 'label' not in link:
                            link['label'] = 'Link'
                        if 'url' not in link:
                            link['url'] = None
                        fixed_links.append(link)
                data['application_links'] = fixed_links

        return data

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

    def _create_visa_data(self, data: Dict, page: CrawledPage) -> Dict:
        """Convert extracted data to visa dict for classified_data storage"""
        return {
            'visa_type': data.get('visa_type', f'{page.country} Visa'),
            'country': page.country,
            'category': data.get('category', 'unknown'),
            'requirements': data.get('requirements', {}),
            'fees': data.get('fees', {}),
            'processing_time': data.get('processing_time', ''),
            'documents_required': data.get('documents_required', []),
            'source_urls': [page.url]
        }

    def _create_general_content_data(self, data: Dict, page) -> Dict:
        """Convert extracted data to general content dict for classified_data storage"""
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

        return {
            'country': page_country,
            'title': data.get('title', page_title or 'Immigration Information'),
            'content_type': data.get('content_type', 'overview'),
            'summary': data.get('summary', ''),
            'key_points': data.get('key_points', []),
            'content': data.get('content', ''),
            'application_links': app_links,
            'source_url': source_url,
            'metadata': data.get('metadata', {})
        }
