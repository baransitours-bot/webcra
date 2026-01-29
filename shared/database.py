"""
Database Layer - MySQL with Connection Pooling
Handles all data storage with version tracking

FEATURES:
- MySQL database support
- Connection pooling via SQLAlchemy
- Atomic transactions with rollback support
- Environment-based configuration
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Optional
from contextlib import contextmanager

from sqlalchemy import create_engine, text, pool
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

from shared.models import Visa, CrawledPage, load_visas_from_rows, load_pages_from_rows

# Load environment variables
load_dotenv()


class Database:
    """
    MySQL database with connection pooling and atomic transactions.

    Configuration via environment variables:
    - DB_HOST: MySQL host (default: localhost)
    - DB_PORT: MySQL port (default: 3306)
    - DB_NAME: Database name (default: immigration_data_pool)
    - DB_USER: Database user (default: root)
    - DB_PASSWORD: Database password (required)
    """

    def __init__(
        self,
        host: str = None,
        port: int = None,
        database: str = None,
        user: str = None,
        password: str = None,
        pool_size: int = 5
    ):
        # Get config from params or environment
        self.host = host or os.getenv('DB_HOST', 'localhost')
        self.port = port or int(os.getenv('DB_PORT', '3306'))
        self.database = database or os.getenv('DB_NAME', 'immigration_data_pool')
        self.user = user or os.getenv('DB_USER', 'root')
        self.password = password or os.getenv('DB_PASSWORD', '')

        # Build connection URL
        self.connection_url = (
            f"mysql+pymysql://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.database}"
            f"?charset=utf8mb4"
        )

        # Create engine with connection pooling
        self._engine = create_engine(
            self.connection_url,
            pool_size=pool_size,
            max_overflow=10,
            pool_pre_ping=True,  # Check connection health
            pool_recycle=3600,   # Recycle connections after 1 hour
            echo=False           # Set True for SQL debugging
        )

        # Session factory
        self._Session = sessionmaker(bind=self._engine)

        # Initialize schema
        self.init_database()

    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections.
        Auto-commits on success, rolls back on error.
        """
        connection = self._engine.connect()
        transaction = connection.begin()
        try:
            yield connection
            transaction.commit()
        except Exception:
            transaction.rollback()
            raise
        finally:
            connection.close()

    @contextmanager
    def transaction(self):
        """
        Explicit transaction context manager for atomic operations.
        """
        with self.get_connection() as conn:
            yield conn

    def init_database(self):
        """Initialize database schema"""
        with self.get_connection() as conn:
            # Crawled pages with versioning
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS crawled_pages (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    url VARCHAR(2048) NOT NULL,
                    country VARCHAR(100) NOT NULL,
                    title VARCHAR(500),
                    content LONGTEXT,
                    metadata JSON,
                    session_id VARCHAR(36),
                    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    version INT DEFAULT 1,
                    is_latest BOOLEAN DEFAULT TRUE,
                    UNIQUE KEY unique_url_version (url(500), version),
                    INDEX idx_crawled_url (url(500), is_latest),
                    INDEX idx_crawled_country (country, is_latest),
                    INDEX idx_session (session_id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # Crawl Sessions
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS crawl_sessions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    session_id VARCHAR(36) UNIQUE NOT NULL,
                    session_name VARCHAR(200) NOT NULL,
                    country VARCHAR(100),
                    config JSON,
                    pages_crawled INT DEFAULT 0,
                    status ENUM('pending', 'running', 'completed', 'failed', 'cancelled') DEFAULT 'pending',
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP NULL,
                    metadata JSON,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # Classification Buckets (for grouping results)
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS classification_buckets (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    bucket_id VARCHAR(36) UNIQUE NOT NULL,
                    bucket_name VARCHAR(200) NOT NULL,
                    classification_type VARCHAR(100),
                    schema_template_id VARCHAR(100),
                    source_crawl_session_id VARCHAR(36),
                    description TEXT,
                    config JSON,
                    status ENUM('pending', 'running', 'completed', 'failed') DEFAULT 'pending',
                    pages_processed INT DEFAULT 0,
                    items_extracted INT DEFAULT 0,
                    errors INT DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    started_at TIMESTAMP NULL,
                    completed_at TIMESTAMP NULL,
                    INDEX idx_source_session (source_crawl_session_id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # ============ NEW FLEXIBLE CLASSIFICATION SYSTEM ============

            # Classification Types - defines what types of data can be classified
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS classification_types (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    type_id VARCHAR(100) UNIQUE NOT NULL,
                    type_name VARCHAR(200) NOT NULL,
                    default_template_id VARCHAR(100),
                    description TEXT,
                    icon VARCHAR(50) DEFAULT '📄',
                    color VARCHAR(50) DEFAULT '#808080',
                    is_active BOOLEAN DEFAULT TRUE,
                    is_system BOOLEAN DEFAULT FALSE,
                    metadata JSON,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_type_active (is_active),
                    INDEX idx_type_system (is_system)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # Schema Templates - defines extraction schemas for each type
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS classification_schema_templates (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    template_id VARCHAR(100) UNIQUE NOT NULL,
                    template_name VARCHAR(200) NOT NULL,
                    version VARCHAR(50) NOT NULL DEFAULT '1.0',
                    classification_type VARCHAR(100) NOT NULL,
                    schema_definition JSON NOT NULL,
                    description TEXT,
                    fields_description JSON,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_by VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_template_type (classification_type),
                    INDEX idx_template_active (is_active),
                    FOREIGN KEY (classification_type) REFERENCES classification_types(type_id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # Classified Data - unified storage for all extracted data
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS classified_data (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    classification_type VARCHAR(100) NOT NULL,
                    schema_template_id VARCHAR(100) NOT NULL,
                    data JSON NOT NULL,
                    bucket_id VARCHAR(36),
                    source_page_id INT,
                    title VARCHAR(500),
                    country VARCHAR(100),
                    version INT DEFAULT 1,
                    is_latest BOOLEAN DEFAULT TRUE,
                    validation_status ENUM('pending', 'valid', 'invalid') DEFAULT 'pending',
                    validation_errors JSON,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_classified_type (classification_type),
                    INDEX idx_classified_template (schema_template_id),
                    INDEX idx_classified_bucket (bucket_id),
                    INDEX idx_classified_country (country),
                    INDEX idx_classified_latest (is_latest),
                    INDEX idx_classified_validation (validation_status),
                    FOREIGN KEY (classification_type) REFERENCES classification_types(type_id) ON DELETE CASCADE,
                    FOREIGN KEY (bucket_id) REFERENCES classification_buckets(bucket_id) ON DELETE SET NULL,
                    FOREIGN KEY (source_page_id) REFERENCES crawled_pages(id) ON DELETE SET NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # ============ LEGACY TABLES (To be deprecated) ============

            # Structured visas with versioning (LEGACY - use classified_data instead)
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS visas (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    visa_type VARCHAR(255) NOT NULL,
                    country VARCHAR(100) NOT NULL,
                    category VARCHAR(100),
                    requirements JSON,
                    fees JSON,
                    processing_time VARCHAR(255),
                    documents_required JSON,
                    timeline_stages JSON,
                    cost_breakdown JSON,
                    source_urls JSON,
                    valid_from TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    valid_to TIMESTAMP NULL,
                    version INT DEFAULT 1,
                    is_latest BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_visa_version (visa_type(100), country, version),
                    INDEX idx_visa_latest (country, is_latest),
                    INDEX idx_visa_category (category, is_latest),
                    INDEX idx_visa_type_country (visa_type(100), country, is_latest)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # General immigration content with versioning
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS general_content (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    country VARCHAR(100) NOT NULL,
                    title VARCHAR(500) NOT NULL,
                    content_type VARCHAR(100) NOT NULL,
                    summary TEXT,
                    key_points JSON,
                    content LONGTEXT,
                    application_links JSON,
                    source_url VARCHAR(2048),
                    metadata JSON,
                    version INT DEFAULT 1,
                    is_latest BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_content_version (title(200), country, version),
                    INDEX idx_general_content_latest (country, content_type, is_latest)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # Reference tables
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS countries (
                    code VARCHAR(10) PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS categories (
                    code VARCHAR(50) PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS document_types (
                    code VARCHAR(50) PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # API Keys for external access
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS api_keys (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    key_hash VARCHAR(255) NOT NULL UNIQUE,
                    name VARCHAR(100) NOT NULL,
                    permissions JSON,
                    rate_limit INT DEFAULT 1000,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_used TIMESTAMP NULL,
                    INDEX idx_api_key_hash (key_hash)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # Embeddings for semantic search
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    visa_id INT NOT NULL,
                    embedding LONGBLOB NOT NULL,
                    model_name VARCHAR(100) NOT NULL,
                    indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_visa_model (visa_id, model_name),
                    INDEX idx_embeddings_visa (visa_id),
                    FOREIGN KEY (visa_id) REFERENCES visas(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # Settings (unified config storage)
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS settings (
                    `key` VARCHAR(100) PRIMARY KEY,
                    value TEXT NOT NULL,
                    type VARCHAR(50) NOT NULL,
                    category VARCHAR(50),
                    scope ENUM('application', 'service') DEFAULT 'application',
                    service_name VARCHAR(50) DEFAULT NULL,
                    description TEXT,
                    is_editable BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_settings_category (category),
                    INDEX idx_settings_scope (scope, service_name)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # Settings audit log
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS settings_audit (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    setting_key VARCHAR(100) NOT NULL,
                    old_value TEXT,
                    new_value TEXT,
                    changed_by VARCHAR(100) DEFAULT 'system',
                    change_reason VARCHAR(255),
                    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_audit_key (setting_key),
                    INDEX idx_audit_time (changed_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # Add scope column if it doesn't exist (for existing databases)
            try:
                conn.execute(text("""
                    ALTER TABLE settings ADD COLUMN scope ENUM('application', 'service') DEFAULT 'application'
                """))
            except:
                pass
            try:
                conn.execute(text("""
                    ALTER TABLE settings ADD COLUMN service_name VARCHAR(50) DEFAULT NULL
                """))
            except:
                pass
            try:
                conn.execute(text("""
                    ALTER TABLE settings ADD COLUMN is_editable BOOLEAN DEFAULT TRUE
                """))
            except:
                pass
            try:
                conn.execute(text("""
                    ALTER TABLE settings ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                """))
            except:
                pass

            # Insert default settings if empty
            result = conn.execute(text("SELECT COUNT(*) as count FROM settings"))
            row = result.fetchone()
            if row[0] == 0:
                default_settings = [
                    ('llm.provider', 'openrouter', 'string', 'llm', 'LLM provider'),
                    ('llm.model', 'google/gemini-2.0-flash-001:free', 'string', 'llm', 'Model to use'),
                    ('llm.temperature', '0.3', 'float', 'llm', 'LLM temperature'),
                    ('llm.max_tokens', '2000', 'integer', 'llm', 'Max tokens'),
                    ('crawler.delay', '2.0', 'float', 'crawler', 'Delay between requests'),
                    ('crawler.max_pages', '50', 'integer', 'crawler', 'Max pages per country'),
                    ('crawler.max_depth', '3', 'integer', 'crawler', 'Max crawl depth'),
                ]
                for key, value, type_, category, description in default_settings:
                    conn.execute(text("""
                        INSERT IGNORE INTO settings (`key`, value, type, category, description)
                        VALUES (:key, :value, :type, :category, :description)
                    """), {'key': key, 'value': value, 'type': type_, 'category': category, 'description': description})

            # Insert default reference data
            default_countries = [
                ('AU', 'Australia'), ('CA', 'Canada'), ('UK', 'United Kingdom'),
                ('US', 'United States'), ('DE', 'Germany'), ('AE', 'United Arab Emirates')
            ]
            for code, name in default_countries:
                conn.execute(text("""
                    INSERT IGNORE INTO countries (code, name) VALUES (:code, :name)
                """), {'code': code, 'name': name})

            default_categories = [
                ('work', 'Work Visa'), ('study', 'Student Visa'), ('family', 'Family Visa'),
                ('tourist', 'Tourist Visa'), ('business', 'Business Visa')
            ]
            for code, name in default_categories:
                conn.execute(text("""
                    INSERT IGNORE INTO categories (code, name) VALUES (:code, :name)
                """), {'code': code, 'name': name})

    # ============ CRAWLED PAGES ============

    def save_crawled_page(self, url: str, country: str, title: str,
                         content: str, metadata: Dict, session_id: Optional[str] = None) -> int:
        """Save crawled page with automatic versioning and optional session link"""
        with self.get_connection() as conn:
            # Get max version
            result = conn.execute(text("""
                SELECT MAX(version) as max_version FROM crawled_pages WHERE url = :url
            """), {'url': url})
            row = result.fetchone()
            new_version = (row[0] or 0) + 1

            # Mark old versions as not latest
            if new_version > 1:
                conn.execute(text("""
                    UPDATE crawled_pages SET is_latest = FALSE WHERE url = :url
                """), {'url': url})

            # Insert new version
            result = conn.execute(text("""
                INSERT INTO crawled_pages (url, country, title, content, metadata, session_id, version, is_latest)
                VALUES (:url, :country, :title, :content, :metadata, :session_id, :version, TRUE)
            """), {
                'url': url, 'country': country, 'title': title,
                'content': content, 'metadata': json.dumps(metadata), 
                'session_id': session_id, 'version': new_version
            })

            return result.lastrowid

    def get_latest_pages(self, country: Optional[str] = None) -> List[Dict]:
        """Get latest version of all crawled pages"""
        with self.get_connection() as conn:
            if country:
                result = conn.execute(text("""
                    SELECT * FROM crawled_pages
                    WHERE is_latest = TRUE AND country = :country
                    ORDER BY crawled_at DESC
                """), {'country': country})
            else:
                result = conn.execute(text("""
                    SELECT * FROM crawled_pages WHERE is_latest = TRUE
                    ORDER BY crawled_at DESC
                """))

            return [dict(row._mapping) for row in result.fetchall()]

    def get_pages(self, country: Optional[str] = None) -> List[CrawledPage]:
        """Get crawled pages as CrawledPage model objects"""
        rows = self.get_latest_pages(country)
        return load_pages_from_rows(rows)

    def get_page_by_id(self, page_id: int) -> Optional[Dict]:
        """Get a specific page by its ID"""
        with self.get_connection() as conn:
            result = conn.execute(text("""
                SELECT * FROM crawled_pages WHERE id = :id
            """), {'id': page_id})
            row = result.fetchone()
            if row:
                data = dict(row._mapping)
                if data.get('metadata') and isinstance(data['metadata'], str):
                    try:
                        data['metadata'] = json.loads(data['metadata'])
                    except:
                        pass
                return data
            return None

    def get_page_history(self, url: str) -> List[Dict]:
        """Get all versions of a specific URL"""
        with self.get_connection() as conn:
            result = conn.execute(text("""
                SELECT * FROM crawled_pages WHERE url = :url ORDER BY version DESC
            """), {'url': url})
            return [dict(row._mapping) for row in result.fetchall()]

    # ============ VISAS (DEPRECATED) ============

    def save_visa(self, visa_type: str, country: str, category: str,
                  requirements: Dict, fees: Dict, processing_time: str,
                  documents_required: List = None, timeline_stages: Dict = None,
                  cost_breakdown: Dict = None, source_urls: List = None) -> int:
        """
        DEPRECATED: Use save_classified_data() with classification_type='visa' instead.
        Save visa with automatic versioning
        """
        with self.get_connection() as conn:
            # Get max version
            result = conn.execute(text("""
                SELECT MAX(version) as max_version FROM visas
                WHERE visa_type = :visa_type AND country = :country
            """), {'visa_type': visa_type, 'country': country})
            row = result.fetchone()
            new_version = (row[0] or 0) + 1

            # Mark old versions as not latest
            if new_version > 1:
                conn.execute(text("""
                    UPDATE visas SET is_latest = FALSE, valid_to = CURRENT_TIMESTAMP
                    WHERE visa_type = :visa_type AND country = :country
                """), {'visa_type': visa_type, 'country': country})

            # Insert new version
            result = conn.execute(text("""
                INSERT INTO visas (visa_type, country, category, requirements, fees,
                    processing_time, documents_required, timeline_stages, cost_breakdown,
                    source_urls, version, is_latest)
                VALUES (:visa_type, :country, :category, :requirements, :fees,
                    :processing_time, :documents_required, :timeline_stages,
                    :cost_breakdown, :source_urls, :version, TRUE)
            """), {
                'visa_type': visa_type, 'country': country, 'category': category,
                'requirements': json.dumps(requirements), 'fees': json.dumps(fees),
                'processing_time': processing_time,
                'documents_required': json.dumps(documents_required or []),
                'timeline_stages': json.dumps(timeline_stages or {}),
                'cost_breakdown': json.dumps(cost_breakdown or {}),
                'source_urls': json.dumps(source_urls or []),
                'version': new_version
            })

            return result.lastrowid

    def get_latest_visas(self, country: Optional[str] = None) -> List[Dict]:
        """DEPRECATED: Use get_classified_data(classification_type='visa'). Get latest version of all visas"""
        with self.get_connection() as conn:
            if country:
                result = conn.execute(text("""
                    SELECT * FROM visas WHERE is_latest = TRUE AND country = :country
                    ORDER BY created_at DESC
                """), {'country': country})
            else:
                result = conn.execute(text("""
                    SELECT * FROM visas WHERE is_latest = TRUE ORDER BY created_at DESC
                """))

            visas = []
            for row in result.fetchall():
                visa = dict(row._mapping)
                # Parse JSON fields
                for field in ['requirements', 'fees', 'documents_required',
                              'timeline_stages', 'cost_breakdown', 'source_urls']:
                    if visa.get(field):
                        if isinstance(visa[field], str):
                            visa[field] = json.loads(visa[field])
                visas.append(visa)

            return visas

    def get_visas(self, country: Optional[str] = None) -> List[Visa]:
        """DEPRECATED: Use get_classified_data(classification_type='visa'). Get visas as Visa model objects"""
        rows = self.get_latest_visas(country)
        return load_visas_from_rows(rows)

    def get_visa_history(self, visa_type: str, country: str) -> List[Dict]:
        """Get all versions of a specific visa"""
        with self.get_connection() as conn:
            result = conn.execute(text("""
                SELECT * FROM visas
                WHERE visa_type = :visa_type AND country = :country
                ORDER BY version DESC
            """), {'visa_type': visa_type, 'country': country})
            return [dict(row._mapping) for row in result.fetchall()]

    # ============ GENERAL CONTENT (DEPRECATED) ============

    def save_general_content(
        self, country: str, title: str, content_type: str, summary: str,
        key_points: List[str], content: str, application_links: List[Dict[str, str]],
        source_url: str, metadata: Dict
    ) -> int:
        """DEPRECATED: Use save_classified_data(classification_type='general_content'). Save general immigration content"""
        with self.get_connection() as conn:
            # Get max version
            result = conn.execute(text("""
                SELECT MAX(version) as max_version FROM general_content
                WHERE title = :title AND country = :country
            """), {'title': title, 'country': country})
            row = result.fetchone()
            new_version = (row[0] or 0) + 1

            # Mark old versions as not latest
            if new_version > 1:
                conn.execute(text("""
                    UPDATE general_content SET is_latest = FALSE
                    WHERE title = :title AND country = :country
                """), {'title': title, 'country': country})

            # Insert new version
            result = conn.execute(text("""
                INSERT INTO general_content (country, title, content_type, summary,
                    key_points, content, application_links, source_url, metadata, version, is_latest)
                VALUES (:country, :title, :content_type, :summary, :key_points, :content,
                    :application_links, :source_url, :metadata, :version, TRUE)
            """), {
                'country': country, 'title': title, 'content_type': content_type,
                'summary': summary, 'key_points': json.dumps(key_points),
                'content': content, 'application_links': json.dumps(application_links),
                'source_url': source_url, 'metadata': json.dumps(metadata),
                'version': new_version
            })

            return result.lastrowid

    def get_general_content(
        self, country: Optional[str] = None, content_type: Optional[str] = None
    ) -> List['GeneralContent']:
        """DEPRECATED: Use get_classified_data(classification_type='general_content'). Get general content"""
        from shared.models import GeneralContent

        with self.get_connection() as conn:
            query = "SELECT * FROM general_content WHERE is_latest = TRUE"
            params = {}

            if country:
                query += " AND country = :country"
                params['country'] = country
            if content_type:
                query += " AND content_type = :content_type"
                params['content_type'] = content_type

            query += " ORDER BY created_at DESC"

            result = conn.execute(text(query), params)
            rows = [dict(row._mapping) for row in result.fetchall()]

            # Parse JSON fields
            for row in rows:
                for field in ['key_points', 'application_links', 'metadata']:
                    if row.get(field) and isinstance(row[field], str):
                        row[field] = json.loads(row[field])

            return [GeneralContent.from_db_row(row) for row in rows]

    # ============ REFERENCE DATA ============

    def get_countries(self, active_only: bool = True) -> List[Dict]:
        """Get all countries"""
        with self.get_connection() as conn:
            if active_only:
                result = conn.execute(text(
                    "SELECT * FROM countries WHERE active = TRUE ORDER BY name"
                ))
            else:
                result = conn.execute(text("SELECT * FROM countries ORDER BY name"))
            return [dict(row._mapping) for row in result.fetchall()]

    def get_categories(self) -> List[Dict]:
        """Get all visa categories"""
        with self.get_connection() as conn:
            result = conn.execute(text("SELECT * FROM categories ORDER BY name"))
            return [dict(row._mapping) for row in result.fetchall()]

    def get_document_types(self) -> List[Dict]:
        """Get all document types"""
        with self.get_connection() as conn:
            result = conn.execute(text("SELECT * FROM document_types ORDER BY name"))
            return [dict(row._mapping) for row in result.fetchall()]

    # ============ API KEYS ============

    def create_api_key(self, key_hash: str, name: str, permissions: Dict = None,
                       rate_limit: int = 1000) -> int:
        """Create a new API key"""
        with self.get_connection() as conn:
            result = conn.execute(text("""
                INSERT INTO api_keys (key_hash, name, permissions, rate_limit)
                VALUES (:key_hash, :name, :permissions, :rate_limit)
            """), {
                'key_hash': key_hash, 'name': name,
                'permissions': json.dumps(permissions or {}),
                'rate_limit': rate_limit
            })
            return result.lastrowid

    def get_api_key(self, key_hash: str) -> Optional[Dict]:
        """Get API key by hash"""
        with self.get_connection() as conn:
            result = conn.execute(text("""
                SELECT * FROM api_keys WHERE key_hash = :key_hash AND is_active = TRUE
            """), {'key_hash': key_hash})
            row = result.fetchone()
            if row:
                data = dict(row._mapping)
                if data.get('permissions') and isinstance(data['permissions'], str):
                    data['permissions'] = json.loads(data['permissions'])
                return data
            return None

    def update_api_key_last_used(self, key_hash: str):
        """Update last used timestamp for API key"""
        with self.get_connection() as conn:
            conn.execute(text("""
                UPDATE api_keys SET last_used = CURRENT_TIMESTAMP
                WHERE key_hash = :key_hash
            """), {'key_hash': key_hash})

    # ============ EMBEDDINGS ============

    def save_embedding(self, visa_id: int, embedding: bytes,
                       model_name: str = "all-MiniLM-L6-v2") -> int:
        """Save embedding for a visa"""
        with self.get_connection() as conn:
            # Delete old embedding
            conn.execute(text("""
                DELETE FROM embeddings WHERE visa_id = :visa_id AND model_name = :model_name
            """), {'visa_id': visa_id, 'model_name': model_name})

            # Insert new
            result = conn.execute(text("""
                INSERT INTO embeddings (visa_id, embedding, model_name)
                VALUES (:visa_id, :embedding, :model_name)
            """), {'visa_id': visa_id, 'embedding': embedding, 'model_name': model_name})

            return result.lastrowid

    def get_embeddings(self, model_name: str = "all-MiniLM-L6-v2") -> List[Dict]:
        """Get all embeddings for a specific model"""
        with self.get_connection() as conn:
            result = conn.execute(text("""
                SELECT e.*, v.visa_type, v.country
                FROM embeddings e
                JOIN visas v ON e.visa_id = v.id
                WHERE e.model_name = :model_name AND v.is_latest = TRUE
            """), {'model_name': model_name})

            return [{
                'visa_id': row[1],
                'embedding': row[2],
                'visa_type': row[5],
                'country': row[6],
                'indexed_at': row[4]
            } for row in result.fetchall()]

    def get_embedding(self, visa_id: int,
                      model_name: str = "all-MiniLM-L6-v2") -> Optional[bytes]:
        """Get embedding for a specific visa"""
        with self.get_connection() as conn:
            result = conn.execute(text("""
                SELECT embedding FROM embeddings
                WHERE visa_id = :visa_id AND model_name = :model_name
            """), {'visa_id': visa_id, 'model_name': model_name})
            row = result.fetchone()
            return row[0] if row else None

    # ============ STATISTICS ============

    def get_stats(self) -> Dict:
        """Get database statistics"""
        with self.get_connection() as conn:
            stats = {}

            result = conn.execute(text(
                "SELECT COUNT(*) FROM crawled_pages WHERE is_latest = TRUE"))
            stats['pages_crawled'] = result.fetchone()[0]

            result = conn.execute(text(
                "SELECT COUNT(*) FROM visas WHERE is_latest = TRUE"))
            stats['visas_total'] = result.fetchone()[0]

            result = conn.execute(text(
                "SELECT COUNT(*) FROM general_content WHERE is_latest = TRUE"))
            stats['general_content'] = result.fetchone()[0]

            result = conn.execute(text(
                "SELECT COUNT(DISTINCT country) FROM visas WHERE is_latest = TRUE"))
            stats['countries'] = result.fetchone()[0]

            result = conn.execute(text("SELECT COUNT(*) FROM embeddings"))
            stats['embeddings'] = result.fetchone()[0]

            result = conn.execute(text(
                "SELECT COUNT(*) FROM api_keys WHERE is_active = TRUE"))
            stats['api_keys'] = result.fetchone()[0]

            return stats

    # ============ DATA MANAGEMENT / DELETION ============

    def delete_crawled_pages(self, country: Optional[str] = None) -> int:
        """Delete crawled pages"""
        with self.get_connection() as conn:
            if country:
                result = conn.execute(text(
                    "SELECT COUNT(*) FROM crawled_pages WHERE country = :country"
                ), {'country': country})
                count = result.fetchone()[0]
                conn.execute(text(
                    "DELETE FROM crawled_pages WHERE country = :country"
                ), {'country': country})
            else:
                result = conn.execute(text("SELECT COUNT(*) FROM crawled_pages"))
                count = result.fetchone()[0]
                conn.execute(text("DELETE FROM crawled_pages"))
            return count

    def delete_visas(self, country: Optional[str] = None) -> int:
        """Delete visas"""
        with self.get_connection() as conn:
            if country:
                result = conn.execute(text(
                    "SELECT COUNT(*) FROM visas WHERE country = :country"
                ), {'country': country})
                count = result.fetchone()[0]
                conn.execute(text(
                    "DELETE FROM visas WHERE country = :country"
                ), {'country': country})
            else:
                result = conn.execute(text("SELECT COUNT(*) FROM visas"))
                count = result.fetchone()[0]
                conn.execute(text("DELETE FROM visas"))
            return count

    def delete_general_content(self, country: Optional[str] = None) -> int:
        """Delete general content"""
        with self.get_connection() as conn:
            if country:
                result = conn.execute(text(
                    "SELECT COUNT(*) FROM general_content WHERE country = :country"
                ), {'country': country})
                count = result.fetchone()[0]
                conn.execute(text(
                    "DELETE FROM general_content WHERE country = :country"
                ), {'country': country})
            else:
                result = conn.execute(text("SELECT COUNT(*) FROM general_content"))
                count = result.fetchone()[0]
                conn.execute(text("DELETE FROM general_content"))
            return count

    def delete_embeddings(self) -> int:
        """Delete all embeddings"""
        with self.get_connection() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM embeddings"))
            count = result.fetchone()[0]
            conn.execute(text("DELETE FROM embeddings"))
            return count

    def delete_all_data(self) -> Dict[str, int]:
        """Delete ALL data (not settings or reference data)"""
        return {
            'pages': self.delete_crawled_pages(),
            'visas': self.delete_visas(),
            'general_content': self.delete_general_content(),
            'embeddings': self.delete_embeddings()
        }

    # ============ SETTINGS ============

    def get_setting(self, key: str) -> Optional[str]:
        """Get a setting value"""
        with self.get_connection() as conn:
            result = conn.execute(text(
                "SELECT value FROM settings WHERE `key` = :key"
            ), {'key': key})
            row = result.fetchone()
            return row[0] if row else None

    def set_setting(self, key: str, value: str, type_: str = 'string',
                    category: str = None, description: str = None):
        """Set a setting value"""
        with self.get_connection() as conn:
            conn.execute(text("""
                INSERT INTO settings (`key`, value, type, category, description)
                VALUES (:key, :value, :type, :category, :description)
                ON DUPLICATE KEY UPDATE value = :value, type = :type,
                    category = COALESCE(:category, category),
                    description = COALESCE(:description, description)
            """), {
                'key': key, 'value': value, 'type': type_,
                'category': category, 'description': description
            })

    def get_all_settings(self, category: str = None) -> Dict[str, str]:
        """Get all settings, optionally filtered by category"""
        with self.get_connection() as conn:
            if category:
                result = conn.execute(text(
                    "SELECT `key`, value FROM settings WHERE category = :category"
                ), {'category': category})
            else:
                result = conn.execute(text("SELECT `key`, value FROM settings"))

            return {row[0]: row[1] for row in result.fetchall()}

    # ============ CUSTOM LLM MODELS ============

    def get_custom_llm_models(self, provider: str = None) -> List[Dict[str, str]]:
        """Get custom LLM models, optionally filtered by provider"""
        with self.get_connection() as conn:
            if provider:
                result = conn.execute(text("""
                    SELECT `key`, value FROM settings 
                    WHERE category = 'llm_models' AND `key` LIKE :pattern
                    ORDER BY value
                """), {'pattern': f'{provider}:%'})
            else:
                result = conn.execute(text("""
                    SELECT `key`, value FROM settings 
                    WHERE category = 'llm_models'
                    ORDER BY value
                """))
            
            models = []
            for row in result.fetchall():
                key_parts = row[0].split(':', 1)
                models.append({
                    'provider': key_parts[0] if len(key_parts) > 1 else 'openrouter',
                    'model_id': row[1],
                    'display_name': row[1]
                })
            return models

    def add_custom_llm_model(self, provider: str, model_id: str):
        """Add a custom LLM model"""
        key = f"{provider}:{model_id}"
        self.set_setting(
            key=key,
            value=model_id,
            type_='string',
            category='llm_models',
            description=f'Custom {provider} model'
        )

    def remove_custom_llm_model(self, provider: str, model_id: str):
        """Remove a custom LLM model"""
        key = f"{provider}:{model_id}"
        with self.get_connection() as conn:
            conn.execute(text(
                "DELETE FROM settings WHERE `key` = :key AND category = 'llm_models'"
            ), {'key': key})

    # ============ UNCLASSIFIED PAGES ============

    def get_unclassified_pages(self, country: Optional[str] = None) -> List[CrawledPage]:
        """Get crawled pages that haven't been classified yet"""
        with self.get_connection() as conn:
            if country:
                result = conn.execute(text("""
                    SELECT cp.* FROM crawled_pages cp
                    WHERE cp.is_latest = TRUE AND cp.country = :country
                    AND NOT EXISTS (
                        SELECT 1 FROM visas v
                        WHERE v.is_latest = TRUE
                        AND JSON_EXTRACT(v.source_urls, '$[0]') = cp.url
                    )
                    ORDER BY cp.crawled_at DESC
                """), {'country': country})
            else:
                result = conn.execute(text("""
                    SELECT cp.* FROM crawled_pages cp
                    WHERE cp.is_latest = TRUE
                    AND NOT EXISTS (
                        SELECT 1 FROM visas v
                        WHERE v.is_latest = TRUE
                        AND JSON_EXTRACT(v.source_urls, '$[0]') = cp.url
                    )
                    ORDER BY cp.crawled_at DESC
                """))

            rows = [dict(row._mapping) for row in result.fetchall()]
            return load_pages_from_rows(rows)

    def close(self):
        """Close database connections"""
        self._engine.dispose()

    # ============ FLEXIBLE CLASSIFICATION SYSTEM ============

    def get_classified_data(
        self,
        classification_type: str = None,
        schema_template_id: str = None,
        bucket_id: str = None,
        country: str = None,
        is_latest: bool = True,
        limit: int = None,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get classified data with flexible filtering.
        
        Args:
            classification_type: Filter by type (visa, general_content, etc.)
            schema_template_id: Filter by template
            bucket_id: Filter by classification bucket
            country: Filter by country
            is_latest: If True, only return latest versions
            limit: Max results
            offset: Offset for pagination
            
        Returns:
            List of classified data records
        """
        with self.get_connection() as conn:
            query = "SELECT * FROM classified_data WHERE 1=1"
            params = {}
            
            if classification_type:
                query += " AND classification_type = :classification_type"
                params['classification_type'] = classification_type
            if schema_template_id:
                query += " AND schema_template_id = :schema_template_id"
                params['schema_template_id'] = schema_template_id
            if bucket_id:
                # Robust bucket identifier resolution with collation handling:
                # Cross-references the provided ID (could be UUID or Internal Integer ID)
                # against both identifier columns in the mapping table.
                # Explicit COLLATE handles potential mix of utf8mb4_unicode_ci and utf8mb4_0900_ai_ci.
                query += """ AND (
                    bucket_id = :bucket_id COLLATE utf8mb4_unicode_ci
                    OR bucket_id IN (
                        SELECT CAST(id AS CHAR) COLLATE utf8mb4_unicode_ci FROM classification_buckets 
                        WHERE bucket_id = :bucket_id COLLATE utf8mb4_unicode_ci
                    )
                    OR bucket_id IN (
                        SELECT bucket_id FROM classification_buckets 
                        WHERE CAST(id AS CHAR) = :bucket_id COLLATE utf8mb4_unicode_ci
                    )
                )"""
                params['bucket_id'] = str(bucket_id)
            if country:
                query += " AND country = :country"
                params['country'] = country
            if is_latest:
                query += " AND is_latest = TRUE"
            
            query += " ORDER BY created_at DESC"
            
            if limit:
                query += f" LIMIT {limit}"
            if offset:
                query += f" OFFSET {offset}"
            
            result = conn.execute(text(query), params)
            rows = [dict(row._mapping) for row in result.fetchall()]
            
            # Parse JSON fields
            for row in rows:
                for field in ['data', 'validation_errors']:
                    if row.get(field) and isinstance(row[field], str):
                        try:
                            row[field] = json.loads(row[field])
                        except json.JSONDecodeError:
                            pass
            
            return rows

    def save_classified_data(
        self,
        classification_type: str,
        schema_template_id: str,
        data: Dict,
        title: str = "",
        country: str = "",
        bucket_id: str = None,
        source_page_id: int = None,
        validation_status: str = "pending",
        validation_errors: List = None
    ) -> int:
        """
        Save classified data to the unified table.
        
        Args:
            classification_type: Type of classification
            schema_template_id: Template used
            data: The extracted data as JSON
            title: Title for easy searching
            country: Country for filtering
            bucket_id: Classification bucket ID
            source_page_id: Source page ID
            validation_status: valid, invalid, or pending
            validation_errors: List of validation errors
            
        Returns:
            ID of the new record
        """
        with self.get_connection() as conn:
            # Check for existing record with same type, title, country
            result = conn.execute(text("""
                SELECT MAX(version) as max_version FROM classified_data
                WHERE classification_type = :classification_type 
                AND title = :title AND country = :country
            """), {
                'classification_type': classification_type,
                'title': title,
                'country': country
            })
            row = result.fetchone()
            new_version = (row[0] or 0) + 1
            
            # Mark old versions as not latest
            if new_version > 1:
                conn.execute(text("""
                    UPDATE classified_data SET is_latest = FALSE
                    WHERE classification_type = :classification_type 
                    AND title = :title AND country = :country
                """), {
                    'classification_type': classification_type,
                    'title': title,
                    'country': country
                })
            
            # Insert new record
            result = conn.execute(text("""
                INSERT INTO classified_data 
                (classification_type, schema_template_id, data, bucket_id, source_page_id,
                 title, country, version, is_latest, validation_status, validation_errors)
                VALUES (:classification_type, :schema_template_id, :data, :bucket_id, :source_page_id,
                        :title, :country, :version, TRUE, :validation_status, :validation_errors)
            """), {
                'classification_type': classification_type,
                'schema_template_id': schema_template_id,
                'data': json.dumps(data),
                'bucket_id': bucket_id,
                'source_page_id': source_page_id,
                'title': title,
                'country': country,
                'version': new_version,
                'validation_status': validation_status,
                'validation_errors': json.dumps(validation_errors or [])
            })
            
            return result.lastrowid

    def get_classification_buckets(
        self,
        classification_type: str = None,
        status: str = None,
        limit: int = None
    ) -> List[Dict]:
        """Get classification buckets with optional filtering"""
        with self.get_connection() as conn:
            query = "SELECT * FROM classification_buckets WHERE 1=1"
            params = {}
            
            if classification_type:
                query += " AND classification_type = :classification_type"
                params['classification_type'] = classification_type
            if status:
                query += " AND status = :status"
                params['status'] = status
            
            query += " ORDER BY created_at DESC"
            
            if limit:
                query += f" LIMIT {limit}"
            
            result = conn.execute(text(query), params)
            return [dict(row._mapping) for row in result.fetchall()]
    
    def get_classification_types(self, include_inactive: bool = False) -> List['ClassificationType']:
        """Get all classification types"""
        from shared.models import ClassificationType
        
        with self.get_connection() as conn:
            query = "SELECT * FROM classification_types"
            if not include_inactive:
                query += " WHERE is_active = TRUE"
            query += " ORDER BY type_name"
            
            result = conn.execute(text(query))
            rows = [dict(row._mapping) for row in result.fetchall()]
            
            return [ClassificationType.from_db_row(row) for row in rows]

    def create_classification_bucket(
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
            bucket_id (UUID)
        """
        import uuid
        bucket_id = str(uuid.uuid4())
        
        with self.get_connection() as conn:
            conn.execute(text("""
                INSERT INTO classification_buckets 
                (bucket_id, bucket_name, classification_type, schema_template_id, description, config, status)
                VALUES (:bucket_id, :bucket_name, :classification_type, :schema_template_id, :description, :config, 'pending')
            """), {
                'bucket_id': bucket_id,
                'bucket_name': bucket_name,
                'classification_type': classification_type,
                'schema_template_id': schema_template_id,
                'description': description,
                'config': json.dumps(config or {})
            })
        
        return bucket_id

    def update_classification_bucket(
        self,
        bucket_id: str,
        status: str = None,
        pages_processed: int = None,
        items_extracted: int = None,
        errors: int = None
    ):
        """Update a classification bucket"""
        with self.get_connection() as conn:
            updates = []
            params = {'bucket_id': bucket_id}
            
            if status is not None:
                updates.append("status = :status")
                params['status'] = status
                if status == 'running':
                    updates.append("started_at = CURRENT_TIMESTAMP")
                elif status in ('completed', 'failed'):
                    updates.append("completed_at = CURRENT_TIMESTAMP")
            if pages_processed is not None:
                updates.append("pages_processed = :pages_processed")
                params['pages_processed'] = pages_processed
            if items_extracted is not None:
                updates.append("items_extracted = :items_extracted")
                params['items_extracted'] = items_extracted
            if errors is not None:
                updates.append("errors = :errors")
                params['errors'] = errors
            
            if updates:
                conn.execute(text(f"""
                    UPDATE classification_buckets 
                    SET {', '.join(updates)}
                    WHERE bucket_id = :bucket_id
                """), params)

    def get_crawl_sessions(
        self,
        country: str = None,
        status: str = None,
        limit: int = None
    ) -> List[Dict]:
        """Get crawl sessions with optional filtering"""
        with self.get_connection() as conn:
            query = "SELECT * FROM crawl_sessions WHERE 1=1"
            params = {}
            
            if country:
                query += " AND country = :country"
                params['country'] = country
            if status:
                query += " AND status = :status"
                params['status'] = status
            
            query += " ORDER BY created_at DESC"
            
            if limit:
                query += f" LIMIT {limit}"
            
            result = conn.execute(text(query), params)
            rows = [dict(row._mapping) for row in result.fetchall()]
            
            # Parse JSON fields
            for row in rows:
                if row.get('config') and isinstance(row['config'], str):
                    try:
                        row['config'] = json.loads(row['config'])
                    except json.JSONDecodeError:
                        pass
            
            return rows

    def get_sessions(self, country: str = None, status: str = None, limit: int = None) -> List[Dict]:
        """Alias for get_crawl_sessions for backward compatibility/consistency"""
        sessions = self.get_crawl_sessions(country, status, limit)
        
        # Add pages_count to each session for UI display
        with self.get_connection() as conn:
            for session in sessions:
                result = conn.execute(text("""
                    SELECT COUNT(*) FROM crawled_pages 
                    WHERE session_id = :session_id AND is_latest = TRUE
                """), {'session_id': session['session_id']})
                session['pages_count'] = result.fetchone()[0]
                
        return sessions

    def create_crawl_session(
        self,
        session_name: str,
        country: str = "",
        config: Dict = None
    ) -> str:
        """
        Create a new crawl session.
        
        Returns:
            session_id (UUID)
        """
        import uuid
        session_id = str(uuid.uuid4())
        
        with self.get_connection() as conn:
            conn.execute(text("""
                INSERT INTO crawl_sessions 
                (session_id, session_name, country, config, status)
                VALUES (:session_id, :session_name, :country, :config, 'pending')
            """), {
                'session_id': session_id,
                'session_name': session_name,
                'country': country,
                'config': json.dumps(config or {})
            })
        
        return session_id

    def update_crawl_session(
        self,
        session_id: str,
        status: str = None,
        pages_crawled: int = None
    ):
        """Update a crawl session"""
        with self.get_connection() as conn:
            updates = []
            params = {'session_id': session_id}
            
            if status is not None:
                updates.append("status = :status")
                params['status'] = status
                if status == 'running':
                    updates.append("started_at = CURRENT_TIMESTAMP")
                elif status in ('completed', 'failed'):
                    updates.append("completed_at = CURRENT_TIMESTAMP")
            if pages_crawled is not None:
                updates.append("pages_crawled = :pages_crawled")
                params['pages_crawled'] = pages_crawled
            
            if updates:
                conn.execute(text(f"""
                    UPDATE crawl_sessions 
                    SET {', '.join(updates)}
                    WHERE session_id = :session_id
                """), params)

    def update_crawl_session_status(self, session_id: str, status: str):
        """Alias for update_crawl_session for status only"""
        self.update_crawl_session(session_id, status=status)

    def get_session_stats(self, session_id: str) -> Dict:
        """Get statistics for a specific session"""
        with self.get_connection() as conn:
            # Get session info
            result = conn.execute(text("""
                SELECT * FROM crawl_sessions WHERE session_id = :session_id
            """), {'session_id': session_id})
            session = result.fetchone()
            
            if not session:
                return {}
            
            # Get page count
            result = conn.execute(text("""
                SELECT COUNT(*) FROM crawled_pages 
                WHERE session_id = :session_id AND is_latest = TRUE
            """), {'session_id': session_id})
            pages_count = result.fetchone()[0]
            
            return {
                'session_id': session_id,
                'name': session[2],
                'status': session[6],
                'pages_count': pages_count,
                'started_at': session[7],
                'completed_at': session[8]
            }

    def get_pages_by_session(self, session_id: str) -> List[Dict]:
        """Get all pages from a specific crawl session"""
        with self.get_connection() as conn:
            result = conn.execute(text("""
                SELECT * FROM crawled_pages 
                WHERE session_id = :session_id AND is_latest = TRUE
                ORDER BY crawled_at DESC
            """), {'session_id': session_id})
            
            return [dict(row._mapping) for row in result.fetchall()]

    def get_flexible_stats(self) -> Dict:
        """Get statistics for the flexible classification system"""
        with self.get_connection() as conn:
            stats = {}
            
            # Classification types
            result = conn.execute(text(
                "SELECT COUNT(*) FROM classification_types WHERE is_active = TRUE"))
            stats['classification_types'] = result.fetchone()[0]
            
            # Schema templates
            result = conn.execute(text(
                "SELECT COUNT(*) FROM classification_schema_templates WHERE is_active = TRUE"))
            stats['schema_templates'] = result.fetchone()[0]
            
            # Classified data by type
            result = conn.execute(text("""
                SELECT classification_type, COUNT(*) as count 
                FROM classified_data WHERE is_latest = TRUE
                GROUP BY classification_type
            """))
            stats['classified_data_by_type'] = {row[0]: row[1] for row in result.fetchall()}
            
            # Total classified data
            result = conn.execute(text(
                "SELECT COUNT(*) FROM classified_data WHERE is_latest = TRUE"))
            stats['total_classified_data'] = result.fetchone()[0]
            
            # Classification buckets
            result = conn.execute(text("SELECT COUNT(*) FROM classification_buckets"))
            stats['classification_buckets'] = result.fetchone()[0]
            
            # Crawl sessions
            result = conn.execute(text("SELECT COUNT(*) FROM crawl_sessions"))
            stats['crawl_sessions'] = result.fetchone()[0]
            
            return stats

    def delete_crawl_session(self, session_id: str) -> int:
        """Delete a crawl session and unlink pages."""
        with self.get_connection() as conn:
            # First, check if session exists
            result = conn.execute(text("SELECT id FROM crawl_sessions WHERE session_id = :session_id"), {'session_id': session_id})
            if not result.fetchone():
                return 0
            
            # Unlink pages (set session_id to NULL)
            conn.execute(text("UPDATE crawled_pages SET session_id = NULL WHERE session_id = :session_id"), {'session_id': session_id})
            
            # Delete session
            conn.execute(text("DELETE FROM crawl_sessions WHERE session_id = :session_id"), {'session_id': session_id})
            return 1

    def delete_classification_bucket(self, bucket_id: str) -> int:
        """Delete a classification bucket and its items."""
        with self.get_connection() as conn:
            # Robust item deletion with collation handling
            conn.execute(text("""
                DELETE FROM classified_data 
                WHERE bucket_id = :bucket_id COLLATE utf8mb4_unicode_ci
                OR bucket_id IN (
                    SELECT CAST(id AS CHAR) COLLATE utf8mb4_unicode_ci FROM classification_buckets 
                    WHERE bucket_id = :bucket_id COLLATE utf8mb4_unicode_ci
                )
                OR bucket_id IN (
                    SELECT bucket_id FROM classification_buckets 
                    WHERE CAST(id AS CHAR) = :bucket_id COLLATE utf8mb4_unicode_ci
                )
            """), {'bucket_id': str(bucket_id)})
            
            # Delete bucket tracking record
            result = conn.execute(text("""
                DELETE FROM classification_buckets 
                WHERE bucket_id = :bucket_id COLLATE utf8mb4_unicode_ci
                OR CAST(id AS CHAR) = :bucket_id COLLATE utf8mb4_unicode_ci
            """), {'bucket_id': str(bucket_id)})
            
            return result.rowcount

    def delete_classified_data_by_type(self, classification_type: str) -> int:
        """Delete all classified data of a specific type."""
        with self.get_connection() as conn:
            result = conn.execute(text(
                "DELETE FROM classified_data WHERE classification_type = :type"
            ), {'type': classification_type})
            return result.rowcount

    # ============ HELPER METHODS ============

    def get_classified_page_ids(self) -> set:
        """
        Get set of page IDs that have been classified.
        Used to determine which crawled pages have been processed.
        """
        with self.get_connection() as conn:
            result = conn.execute(text("""
                SELECT DISTINCT source_page_id FROM classified_data
                WHERE source_page_id IS NOT NULL AND is_latest = TRUE
            """))
            return {row[0] for row in result.fetchall()}

    def get_legacy_visa_count(self) -> int:
        """
        Get count of legacy visas (if table exists).
        Used for migration status checks.
        """
        with self.get_connection() as conn:
            try:
                result = conn.execute(text("SELECT COUNT(*) FROM visas WHERE is_latest = TRUE"))
                return result.fetchone()[0]
            except Exception:
                return 0

    def get_legacy_general_content_count(self) -> int:
        """
        Get count of legacy general content (if table exists).
        Used for migration status checks.
        """
        with self.get_connection() as conn:
            try:
                result = conn.execute(text("SELECT COUNT(*) FROM general_content WHERE is_latest = TRUE"))
                return result.fetchone()[0]
            except Exception:
                return 0
