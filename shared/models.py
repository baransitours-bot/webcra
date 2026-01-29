"""
Data Models - Clear structures for all data in the system

These classes make it easy to understand what data exists and how it's structured.
Use these instead of raw dictionaries for better code clarity.

IMPORTANT: The primary data model is now ClassifiedData which stores all
extracted data in a unified table. The Visa and GeneralContent classes
are kept for backward compatibility but new code should use ClassifiedData.

Usage:
    from shared.models import ClassifiedData, CrawledPage

    # Load classified data from database
    data = ClassifiedData.from_db_row(row)

    # Access data fields
    print(data.country)
    print(data.data.get('visa_type'))
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional
from datetime import datetime
import json


# ============ VISA DATA (DEPRECATED) ============

@dataclass
class Visa:
    """
    A visa type with all its information.

    DEPRECATED: Use ClassifiedData with classification_type='visa' instead.
    This class is kept for backward compatibility with legacy code.
    New code should use ClassifiedData.from_db_row() and access data via data dict.
    """
    # Required fields
    visa_type: str
    country: str

    # Optional fields
    category: str = ""  # work, study, family, tourist, business
    requirements: Dict = field(default_factory=dict)
    fees: Dict = field(default_factory=dict)
    processing_time: str = ""
    documents_required: List[str] = field(default_factory=list)
    source_urls: List[str] = field(default_factory=list)
    language: str = ""

    # Database fields
    id: Optional[int] = None
    version: int = 1
    created_at: Optional[str] = None

    @classmethod
    def from_db_row(cls, row: dict) -> 'Visa':
        """
        Create Visa from database row.

        Automatically parses JSON fields.

        Args:
            row: Dictionary from database query

        Returns:
            Visa object with all fields populated
        """
        def parse_json(value, default):
            """Parse JSON string or return as-is if already parsed"""
            if isinstance(value, str):
                try:
                    return json.loads(value) if value else default
                except json.JSONDecodeError:
                    return default
            return value if value else default

        return cls(
            id=row.get('id'),
            visa_type=row.get('visa_type', ''),
            country=row.get('country', ''),
            category=row.get('category', ''),
            requirements=parse_json(row.get('requirements'), {}),
            fees=parse_json(row.get('fees'), {}),
            processing_time=row.get('processing_time', ''),
            documents_required=parse_json(row.get('documents_required'), []),
            source_urls=parse_json(row.get('source_urls'), []),
            language=row.get('language', ''),
            version=row.get('version', 1),
            created_at=row.get('created_at')
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'visa_type': self.visa_type,
            'country': self.country,
            'category': self.category,
            'requirements': self.requirements,
            'fees': self.fees,
            'processing_time': self.processing_time,
            'documents_required': self.documents_required,
            'source_urls': self.source_urls,
            'language': self.language,
            'version': self.version,
            'created_at': _serialize_datetime(self.created_at)
        }

    def validate(self) -> List[str]:
        """
        Validate visa data for correctness.

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        # Required fields
        if not self.visa_type or not self.visa_type.strip():
            errors.append("visa_type is required and cannot be empty")

        if not self.country or not self.country.strip():
            errors.append("country is required and cannot be empty")

        # Category validation (if provided)
        valid_categories = ['work', 'study', 'family', 'tourist', 'business', 'residence', 'skilled', '']
        if self.category and self.category.lower() not in valid_categories:
            errors.append(f"category must be one of {valid_categories}, got '{self.category}'")

        # Requirements validation
        if self.requirements:
            if not isinstance(self.requirements, dict):
                errors.append("requirements must be a dictionary")
            else:
                # Validate age range if provided
                age = self.requirements.get('age', {})
                if age and isinstance(age, dict):
                    min_age = age.get('min')
                    max_age = age.get('max')
                    if min_age is not None and max_age is not None:
                        if not (0 <= min_age < max_age <= 150):
                            errors.append(f"invalid age range: min={min_age}, max={max_age}")

        # Fees validation
        if self.fees and not isinstance(self.fees, dict):
            errors.append("fees must be a dictionary")

        # Documents validation
        if self.documents_required and not isinstance(self.documents_required, list):
            errors.append("documents_required must be a list")

        # Source URLs validation
        if self.source_urls:
            if not isinstance(self.source_urls, list):
                errors.append("source_urls must be a list")
            elif not all(isinstance(url, str) for url in self.source_urls):
                errors.append("all source_urls must be strings")

        # Version validation
        if self.version < 1:
            errors.append(f"version must be >= 1, got {self.version}")

        return errors

    def is_valid(self) -> bool:
        """Check if visa data is valid"""
        return len(self.validate()) == 0

    # Helper properties for easy access
    @property
    def age_range(self) -> str:
        """Get formatted age requirement"""
        age = self.requirements.get('age', {})
        if not age:
            return "No age requirement"

        min_age = age.get('min')
        max_age = age.get('max')

        if min_age and max_age:
            return f"{min_age}-{max_age} years"
        elif min_age:
            return f"{min_age}+ years"
        elif max_age:
            return f"Under {max_age} years"
        return "No age requirement"

    @property
    def education_required(self) -> str:
        """Get education requirement"""
        return self.requirements.get('education', 'Not specified')

    @property
    def experience_required(self) -> int:
        """Get years of experience required"""
        return self.requirements.get('experience_years', 0)

    @property
    def application_fee(self) -> str:
        """Get application fee"""
        if not self.fees:
            return "Not specified"

        # Try common fee field names
        fee = (self.fees.get('application_fee') or
               self.fees.get('application') or
               self.fees.get('total_estimated') or
               self.fees.get('fee'))

        if fee:
            return str(fee)

        # If no specific fee found, show first available fee
        if self.fees:
            first_fee = next((v for v in self.fees.values() if v), None)
            if first_fee:
                return str(first_fee)

        return "Not specified"

    def matches_query(self, query: str) -> bool:
        """Check if visa matches a search query"""
        query_lower = query.lower()
        return (
            self.country.lower() in query_lower or
            self.category.lower() in query_lower or
            any(word in query_lower for word in self.visa_type.lower().split() if len(word) > 3)
        )


# ============ GENERAL CONTENT (DEPRECATED) ============

@dataclass
class GeneralContent:
    """
    General immigration information (not visa-specific).

    DEPRECATED: Use ClassifiedData with classification_type='general_content' instead.
    This class is kept for backward compatibility with legacy code.
    New code should use ClassifiedData.from_db_row() and access data via data dict.
    """
    # Required fields
    country: str
    title: str
    content_type: str  # guide, faq, process, requirements, timeline, overview

    # Content fields
    summary: str = ""
    key_points: List[str] = field(default_factory=list)
    content: str = ""

    # Links and sources
    application_links: List[Dict[str, str]] = field(default_factory=list)  # [{"title": "Apply here", "url": "..."}]
    source_url: str = ""

    # Metadata
    metadata: Dict = field(default_factory=dict)  # audience, difficulty, topics, etc.

    # Database fields
    id: Optional[int] = None
    version: int = 1
    created_at: Optional[str] = None

    @classmethod
    def from_db_row(cls, row: dict) -> 'GeneralContent':
        """
        Create GeneralContent from database row.

        Automatically parses JSON fields.

        Args:
            row: Dictionary from database query

        Returns:
            GeneralContent object with all fields populated
        """
        def parse_json(value, default):
            """Parse JSON string or return as-is if already parsed"""
            if isinstance(value, str):
                try:
                    return json.loads(value) if value else default
                except json.JSONDecodeError:
                    return default
            return value if value else default

        return cls(
            id=row.get('id'),
            country=row.get('country', ''),
            title=row.get('title', ''),
            content_type=row.get('content_type', ''),
            summary=row.get('summary', ''),
            key_points=parse_json(row.get('key_points'), []),
            content=row.get('content', ''),
            application_links=parse_json(row.get('application_links'), []),
            source_url=row.get('source_url', ''),
            metadata=parse_json(row.get('metadata'), {}),
            version=row.get('version', 1),
            created_at=row.get('created_at')
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'country': self.country,
            'title': self.title,
            'content_type': self.content_type,
            'summary': self.summary,
            'key_points': self.key_points,
            'content': self.content,
            'application_links': self.application_links,
            'source_url': self.source_url,
            'metadata': self.metadata,
            'version': self.version,
            'created_at': _serialize_datetime(self.created_at)
        }

    def validate(self) -> List[str]:
        """
        Validate general content data for correctness.

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        # Required fields
        if not self.country or not self.country.strip():
            errors.append("country is required and cannot be empty")

        if not self.title or not self.title.strip():
            errors.append("title is required and cannot be empty")

        if not self.content_type or not self.content_type.strip():
            errors.append("content_type is required and cannot be empty")

        # Content type validation
        valid_types = ['guide', 'faq', 'process', 'requirements', 'timeline', 'overview',
                       'employment', 'healthcare', 'benefits', 'education']
        if self.content_type and self.content_type.lower() not in valid_types:
            errors.append(f"content_type must be one of {valid_types}, got '{self.content_type}'")

        # Key points validation
        if self.key_points and not isinstance(self.key_points, list):
            errors.append("key_points must be a list")

        # Application links validation
        if self.application_links:
            if not isinstance(self.application_links, list):
                errors.append("application_links must be a list")
            else:
                for i, link in enumerate(self.application_links):
                    if not isinstance(link, dict):
                        errors.append(f"application_links[{i}] must be a dict with 'title' and 'url'")
                    elif 'title' not in link or 'url' not in link:
                        errors.append(f"application_links[{i}] missing 'title' or 'url'")

        # Metadata validation
        if self.metadata and not isinstance(self.metadata, dict):
            errors.append("metadata must be a dictionary")

        # Version validation
        if self.version < 1:
            errors.append(f"version must be >= 1, got {self.version}")

        return errors

    def is_valid(self) -> bool:
        """Check if general content data is valid"""
        return len(self.validate()) == 0

    @property
    def audience(self) -> str:
        """Get target audience"""
        return self.metadata.get('audience', 'general')

    @property
    def difficulty(self) -> str:
        """Get difficulty level"""
        return self.metadata.get('difficulty', 'beginner')

    @property
    def topics(self) -> List[str]:
        """Get related topics/tags"""
        return self.metadata.get('topics', [])

    def matches_query(self, query: str) -> bool:
        """Check if general content matches a search query"""
        query_lower = query.lower()
        return (
            query_lower in self.title.lower() or
            query_lower in self.summary.lower() or
            query_lower in self.content_type.lower() or
            any(query_lower in point.lower() for point in self.key_points)
        )


# ============ CRAWLED PAGE ============

@dataclass
class CrawledPage:
    """
    A page crawled from a website.

    Contains the raw content and metadata from crawling.
    """
    url: str
    country: str
    title: str = ""
    content: str = ""
    metadata: Dict = field(default_factory=dict)
    session_id: Optional[str] = None

    # Database fields
    id: Optional[int] = None
    crawled_at: Optional[str] = None
    version: int = 1

    @classmethod
    def from_db_row(cls, row: dict) -> 'CrawledPage':
        """Create from database row with robust field handling"""
        # Handle metadata parsing
        metadata = row.get('metadata', {})
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata) if metadata else {}
            except json.JSONDecodeError:
                metadata = {}
        
        # Handle missing or NULL url field
        url = row.get('url')
        if not url:
            # Generate a placeholder URL if missing
            page_id = row.get('id', 'unknown')
            url = f"unknown://page_{page_id}"
        
        # Handle missing or NULL title
        title = row.get('title', '')
        if not title:
            # Use filename from url if available
            if 'manual_upload://' in url:
                title = url.replace('manual_upload://', '')
            else:
                title = f"Page {row.get('id', 'unknown')}"

        return cls(
            id=row.get('id'),
            url=url,
            country=row.get('country', ''),
            title=title,
            content=row.get('content', ''),
            metadata=metadata,
            session_id=row.get('session_id'),
            crawled_at=row.get('crawled_at'),
            version=row.get('version', 1)
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'url': self.url,
            'country': self.country,
            'title': self.title,
            'content': self.content,
            'metadata': self.metadata,
            'crawled_at': _serialize_datetime(self.crawled_at),
            'version': self.version
        }

    def validate(self) -> List[str]:
        """
        Validate crawled page data for correctness.

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        # Required fields
        if not self.url or not self.url.strip():
            errors.append("url is required and cannot be empty")

        if not self.country or not self.country.strip():
            errors.append("country is required and cannot be empty")

        # URL format validation (basic)
        if self.url and not (self.url.startswith('http://') or
                              self.url.startswith('https://') or
                              self.url.startswith('manual_upload://')):
            errors.append(f"url must start with http://, https://, or manual_upload://, got '{self.url}'")

        # Metadata validation
        if self.metadata and not isinstance(self.metadata, dict):
            errors.append("metadata must be a dictionary")

        # Version validation
        if self.version < 1:
            errors.append(f"version must be >= 1, got {self.version}")

        return errors

    def is_valid(self) -> bool:
        """Check if crawled page data is valid"""
        return len(self.validate()) == 0

    @property
    def breadcrumbs(self) -> List[str]:
        """Get page breadcrumbs"""
        return self.metadata.get('breadcrumbs', [])

    @property
    def links(self) -> List[str]:
        """Get links found on page"""
        return self.metadata.get('links', [])

    @property
    def attachments(self) -> List[Dict]:
        """Get attachments (PDFs, etc.)"""
        return self.metadata.get('attachments', [])


# ============ USER PROFILE ============

@dataclass
class UserProfile:
    """
    A user's profile for visa matching.

    Used by the Matcher service to find suitable visas.
    """
    age: int = 0
    nationality: str = ""
    education: str = ""  # secondary, diploma, bachelors, masters, phd
    profession: str = ""
    experience_years: int = 0
    target_countries: List[str] = field(default_factory=list)
    language_scores: Dict[str, float] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict) -> 'UserProfile':
        """Create from dictionary"""
        return cls(
            age=data.get('age', 0),
            nationality=data.get('nationality', ''),
            education=data.get('education', ''),
            profession=data.get('profession', ''),
            experience_years=data.get('experience_years', 0),
            target_countries=data.get('target_countries', []),
            language_scores=data.get('language_scores', {})
        )

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return asdict(self)

    def validate(self) -> List[str]:
        """
        Validate user profile data for correctness.

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        # Age validation
        if self.age < 0 or self.age > 150:
            errors.append(f"age must be between 0 and 150, got {self.age}")

        # Education validation
        valid_education = ['', 'secondary', 'diploma', 'bachelors', 'masters', 'phd']
        if self.education and self.education.lower() not in valid_education:
            errors.append(f"education must be one of {valid_education}, got '{self.education}'")

        # Experience validation
        if self.experience_years < 0 or self.experience_years > 100:
            errors.append(f"experience_years must be between 0 and 100, got {self.experience_years}")

        # Language scores validation
        if self.language_scores:
            if not isinstance(self.language_scores, dict):
                errors.append("language_scores must be a dictionary")
            else:
                for lang, score in self.language_scores.items():
                    if not isinstance(score, (int, float)):
                        errors.append(f"language_scores['{lang}'] must be a number, got {type(score).__name__}")
                    elif score < 0 or score > 100:
                        errors.append(f"language_scores['{lang}'] must be between 0 and 100, got {score}")

        # Target countries validation
        if self.target_countries and not isinstance(self.target_countries, list):
            errors.append("target_countries must be a list")

        return errors

    def is_valid(self) -> bool:
        """Check if user profile data is valid"""
        return len(self.validate()) == 0


# ============ MATCH RESULT ============

@dataclass
class MatchResult:
    """
    Result of matching a user to a visa.

    Contains the score, eligibility status, and analysis.
    """
    visa: Visa
    score: float  # 0-100
    eligible: bool
    match_level: str  # 'high', 'medium', 'low'
    gaps: List[str] = field(default_factory=list)
    strengths: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for display"""
        return {
            'visa_type': self.visa.visa_type,
            'country': self.visa.country,
            'category': self.visa.category,
            'eligibility_score': self.score,
            'eligible': self.eligible,
            'match_level': self.match_level,
            'gaps': self.gaps,
            'strengths': self.strengths,
            'fees': self.visa.fees,
            'processing_time': self.visa.processing_time,
            'source_urls': self.visa.source_urls,
            'language': self.visa.language
        }


# ============ HELPER FUNCTIONS ============

def _serialize_datetime(value):
    """
    Convert datetime to ISO format string for JSON serialization.

    Args:
        value: Any value (datetime, str, or None)

    Returns:
        ISO format string or None
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, str):
        return value
    return str(value)


def load_visas_from_rows(rows: List[dict]) -> List[Visa]:
    """
    Convert database rows to Visa objects.

    DEPRECATED: Use ClassifiedData.from_db_row() for new code.
    This function is kept for backward compatibility.

    Args:
        rows: List of dictionaries from database

    Returns:
        List of Visa objects
    """
    return [Visa.from_db_row(row) for row in rows]


def load_pages_from_rows(rows: List[dict]) -> List[CrawledPage]:
    """
    Convert database rows to CrawledPage objects with error handling.

    Args:
        rows: List of dictionaries from database

    Returns:
        List of CrawledPage objects
    """
    pages = []
    for i, row in enumerate(rows):
        try:
            # Debug: Check for missing critical fields
            if 'url' not in row:
                print(f"Warning: Row {i} missing 'url' field. Available keys: {list(row.keys())}")
            
            page = CrawledPage.from_db_row(row)
            pages.append(page)
        except Exception as e:
            print(f"Error creating CrawledPage from row {i}: {e}")
            print(f"Row keys: {list(row.keys()) if isinstance(row, dict) else 'Not a dict'}")
            # Skip this row and continue
            continue
    
    return pages


# ============ FLEXIBLE CLASSIFICATION MODELS ============

@dataclass
class SchemaTemplate:
    """
    A reusable schema template for data extraction.
    
    Defines the structure of data to be extracted from pages.
    Multiple templates can exist for the same classification type,
    allowing for different levels of detail (basic, standard, comprehensive).
    """
    template_id: str
    template_name: str
    version: str
    classification_type: str
    schema_definition: Dict  # JSON schema defining fields
    
    description: str = ""
    fields_description: Dict = field(default_factory=dict)
    is_active: bool = True
    created_by: str = ""
    
    # Database fields
    id: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    @classmethod
    def from_db_row(cls, row: dict) -> 'SchemaTemplate':
        """Create from database row"""
        def parse_json(value, default):
            if isinstance(value, str):
                try:
                    return json.loads(value) if value else default
                except json.JSONDecodeError:
                    return default
            return value if value else default
        
        return cls(
            id=row.get('id'),
            template_id=row.get('template_id', ''),
            template_name=row.get('template_name', ''),
            version=row.get('version', '1.0'),
            classification_type=row.get('classification_type', ''),
            schema_definition=parse_json(row.get('schema_definition'), {}),
            description=row.get('description', ''),
            fields_description=parse_json(row.get('fields_description'), {}),
            is_active=row.get('is_active', True),
            created_by=row.get('created_by', ''),
            created_at=row.get('created_at'),
            updated_at=row.get('updated_at')
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'template_id': self.template_id,
            'template_name': self.template_name,
            'version': self.version,
            'classification_type': self.classification_type,
            'schema_definition': self.schema_definition,
            'description': self.description,
            'fields_description': self.fields_description,
            'is_active': self.is_active,
            'created_by': self.created_by,
            'created_at': _serialize_datetime(self.created_at),
            'updated_at': _serialize_datetime(self.updated_at)
        }
    
    def get_required_fields(self) -> List[str]:
        """Get list of required field names"""
        required = []
        for field_name, field_def in self.schema_definition.items():
            if isinstance(field_def, dict) and field_def.get('required', False):
                required.append(field_name)
        return required
    
    def get_field_type(self, field_name: str) -> str:
        """Get the type of a field"""
        field_def = self.schema_definition.get(field_name, {})
        if isinstance(field_def, dict):
            return field_def.get('type', 'string')
        return 'string'
    
    def validate_data(self, data: Dict) -> tuple:
        """
        Validate data against this schema template.
        
        Returns:
            (is_valid: bool, errors: List[str])
        """
        errors = []
        
        # Check required fields
        for field_name in self.get_required_fields():
            if field_name not in data or not data[field_name]:
                errors.append(f"Required field '{field_name}' is missing or empty")
        
        # Check field types
        for field_name, value in data.items():
            if field_name not in self.schema_definition:
                continue  # Allow extra fields
            
            expected_type = self.get_field_type(field_name)
            
            if value is None:
                continue  # Allow null values for non-required fields
            
            # Type validation
            if expected_type == 'string' and not isinstance(value, str):
                errors.append(f"Field '{field_name}' should be string, got {type(value).__name__}")
            elif expected_type == 'integer' and not isinstance(value, int):
                errors.append(f"Field '{field_name}' should be integer, got {type(value).__name__}")
            elif expected_type == 'number' and not isinstance(value, (int, float)):
                errors.append(f"Field '{field_name}' should be number, got {type(value).__name__}")
            elif expected_type == 'array' and not isinstance(value, list):
                errors.append(f"Field '{field_name}' should be array, got {type(value).__name__}")
            elif expected_type == 'object' and not isinstance(value, dict):
                errors.append(f"Field '{field_name}' should be object, got {type(value).__name__}")
            elif expected_type == 'boolean' and not isinstance(value, bool):
                errors.append(f"Field '{field_name}' should be boolean, got {type(value).__name__}")
        
        return len(errors) == 0, errors


@dataclass
class ClassificationType:
    """
    A classification type (e.g., visa, general_content, job_posting).
    
    Users can define custom types without code changes.
    """
    type_id: str
    type_name: str
    
    default_template_id: str = ""
    description: str = ""
    icon: str = "📄"
    color: str = "#808080"
    is_active: bool = True
    is_system: bool = False  # System types can't be deleted
    metadata: Dict = field(default_factory=dict)
    
    # Database fields
    id: Optional[int] = None
    created_at: Optional[str] = None
    
    @classmethod
    def from_db_row(cls, row: dict) -> 'ClassificationType':
        """Create from database row"""
        def parse_json(value, default):
            if isinstance(value, str):
                try:
                    return json.loads(value) if value else default
                except json.JSONDecodeError:
                    return default
            return value if value else default
        
        return cls(
            id=row.get('id'),
            type_id=row.get('type_id', ''),
            type_name=row.get('type_name', ''),
            default_template_id=row.get('default_template_id', ''),
            description=row.get('description', ''),
            icon=row.get('icon', '📄'),
            color=row.get('color', '#808080'),
            is_active=row.get('is_active', True),
            is_system=row.get('is_system', False),
            metadata=parse_json(row.get('metadata'), {}),
            created_at=row.get('created_at')
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'type_id': self.type_id,
            'type_name': self.type_name,
            'default_template_id': self.default_template_id,
            'description': self.description,
            'icon': self.icon,
            'color': self.color,
            'is_active': self.is_active,
            'is_system': self.is_system,
            'metadata': self.metadata,
            'created_at': _serialize_datetime(self.created_at)
        }


@dataclass
class ClassifiedData:
    """
    Unified storage for all classified data.
    
    Replaces separate visas and general_content tables with
    a single flexible structure that stores data as JSON
    conforming to a schema template.
    """
    classification_type: str
    schema_template_id: str
    data: Dict  # The actual extracted data
    
    # Lineage
    bucket_id: str = ""
    source_page_id: Optional[int] = None
    
    # Denormalized fields for filtering
    title: str = ""
    country: str = ""
    
    # Versioning
    version: int = 1
    is_latest: bool = True
    
    # Validation
    validation_status: str = "pending"  # valid, invalid, pending
    validation_errors: List[str] = field(default_factory=list)
    
    # Database fields
    id: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    @classmethod
    def from_db_row(cls, row: dict) -> 'ClassifiedData':
        """Create from database row"""
        def parse_json(value, default):
            if isinstance(value, str):
                try:
                    return json.loads(value) if value else default
                except json.JSONDecodeError:
                    return default
            return value if value else default
        
        return cls(
            id=row.get('id'),
            classification_type=row.get('classification_type', ''),
            schema_template_id=row.get('schema_template_id', ''),
            data=parse_json(row.get('data'), {}),
            bucket_id=row.get('bucket_id', ''),
            source_page_id=row.get('source_page_id'),
            title=row.get('title', ''),
            country=row.get('country', ''),
            version=row.get('version', 1),
            is_latest=row.get('is_latest', True),
            validation_status=row.get('validation_status', 'pending'),
            validation_errors=parse_json(row.get('validation_errors'), []),
            created_at=row.get('created_at'),
            updated_at=row.get('updated_at')
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'classification_type': self.classification_type,
            'schema_template_id': self.schema_template_id,
            'data': self.data,
            'bucket_id': self.bucket_id,
            'source_page_id': self.source_page_id,
            'title': self.title,
            'country': self.country,
            'version': self.version,
            'is_latest': self.is_latest,
            'validation_status': self.validation_status,
            'validation_errors': self.validation_errors,
            'created_at': _serialize_datetime(self.created_at),
            'updated_at': _serialize_datetime(self.updated_at)
        }
    
    def get_field(self, field_name: str, default=None):
        """Get a field from the data JSON"""
        return self.data.get(field_name, default)
    
    def to_legacy_visa(self) -> Optional[Visa]:
        """Convert to legacy Visa model (for backward compatibility)"""
        if self.classification_type != 'visa':
            return None
        
        return Visa(
            id=self.id,
            visa_type=self.data.get('visa_type', ''),
            country=self.data.get('country', self.country),
            category=self.data.get('category', ''),
            requirements=self.data.get('requirements', {}),
            fees=self.data.get('fees', {}),
            processing_time=self.data.get('processing_time', ''),
            documents_required=self.data.get('documents_required', []),
            source_urls=self.data.get('source_urls', []),
            version=self.version,
            created_at=self.created_at
        )
    
    def to_legacy_general_content(self) -> Optional[GeneralContent]:
        """Convert to legacy GeneralContent model (for backward compatibility)"""
        if self.classification_type != 'general_content':
            return None
        
        return GeneralContent(
            id=self.id,
            country=self.data.get('country', self.country),
            title=self.data.get('title', self.title),
            content_type=self.data.get('content_type', ''),
            summary=self.data.get('summary', ''),
            key_points=self.data.get('key_points', []),
            content=self.data.get('content', ''),
            application_links=self.data.get('application_links', []),
            source_url=self.data.get('source_url', ''),
            metadata=self.data.get('metadata', {}),
            version=self.version,
            created_at=self.created_at
        )


@dataclass
class ClassificationBucket:
    """
    A classification run/batch grouping results together.
    
    Tracks a single classification operation with its configuration
    and results.
    """
    bucket_id: str
    bucket_name: str
    
    # Classification info
    classification_type: str = ""
    schema_template_id: str = ""
    
    description: str = ""
    config: Dict = field(default_factory=dict)
    
    # Status
    status: str = "pending"  # pending, running, completed, failed
    
    # Stats
    pages_processed: int = 0
    items_extracted: int = 0
    errors: int = 0
    
    # Database fields
    id: Optional[int] = None
    created_at: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    
    @classmethod
    def from_db_row(cls, row: dict) -> 'ClassificationBucket':
        """Create from database row"""
        def parse_json(value, default):
            if isinstance(value, str):
                try:
                    return json.loads(value) if value else default
                except json.JSONDecodeError:
                    return default
            return value if value else default
        
        return cls(
            id=row.get('id'),
            bucket_id=row.get('bucket_id', ''),
            bucket_name=row.get('bucket_name', ''),
            classification_type=row.get('classification_type', ''),
            schema_template_id=row.get('schema_template_id', ''),
            description=row.get('description', ''),
            config=parse_json(row.get('config'), {}),
            status=row.get('status', 'pending'),
            pages_processed=row.get('pages_processed', 0),
            items_extracted=row.get('items_extracted', 0),
            errors=row.get('errors', 0),
            created_at=row.get('created_at'),
            started_at=row.get('started_at'),
            completed_at=row.get('completed_at')
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'bucket_id': self.bucket_id,
            'bucket_name': self.bucket_name,
            'classification_type': self.classification_type,
            'schema_template_id': self.schema_template_id,
            'description': self.description,
            'config': self.config,
            'status': self.status,
            'pages_processed': self.pages_processed,
            'items_extracted': self.items_extracted,
            'errors': self.errors,
            'created_at': _serialize_datetime(self.created_at),
            'started_at': _serialize_datetime(self.started_at),
            'completed_at': _serialize_datetime(self.completed_at)
        }


@dataclass
class CrawlSession:
    """
    A crawling session grouping related crawled pages.
    """
    session_id: str
    session_name: str
    
    country: str = ""
    config: Dict = field(default_factory=dict)
    
    pages_crawled: int = 0
    status: str = "pending"  # pending, running, completed, failed
    
    # Database fields
    id: Optional[int] = None
    created_at: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    
    @classmethod
    def from_db_row(cls, row: dict) -> 'CrawlSession':
        """Create from database row"""
        def parse_json(value, default):
            if isinstance(value, str):
                try:
                    return json.loads(value) if value else default
                except json.JSONDecodeError:
                    return default
            return value if value else default
        
        return cls(
            id=row.get('id'),
            session_id=row.get('session_id', ''),
            session_name=row.get('session_name', ''),
            country=row.get('country', ''),
            config=parse_json(row.get('config'), {}),
            pages_crawled=row.get('pages_crawled', 0),
            status=row.get('status', 'pending'),
            created_at=row.get('created_at'),
            started_at=row.get('started_at'),
            completed_at=row.get('completed_at')
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'session_name': self.session_name,
            'country': self.country,
            'config': self.config,
            'pages_crawled': self.pages_crawled,
            'status': self.status,
            'created_at': _serialize_datetime(self.created_at),
            'started_at': _serialize_datetime(self.started_at),
            'completed_at': _serialize_datetime(self.completed_at)
        }
