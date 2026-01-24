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
                    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    version INT DEFAULT 1,
                    is_latest BOOLEAN DEFAULT TRUE,
                    UNIQUE KEY unique_url_version (url(500), version),
                    INDEX idx_crawled_url (url(500), is_latest),
                    INDEX idx_crawled_country (country, is_latest)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

            # Structured visas with versioning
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

            # Settings
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS settings (
                    `key` VARCHAR(100) PRIMARY KEY,
                    value TEXT NOT NULL,
                    type VARCHAR(50) NOT NULL,
                    category VARCHAR(50),
                    description TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """))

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
                         content: str, metadata: Dict) -> int:
        """Save crawled page with automatic versioning"""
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
                INSERT INTO crawled_pages (url, country, title, content, metadata, version, is_latest)
                VALUES (:url, :country, :title, :content, :metadata, :version, TRUE)
            """), {
                'url': url, 'country': country, 'title': title,
                'content': content, 'metadata': json.dumps(metadata), 'version': new_version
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

    def get_page_history(self, url: str) -> List[Dict]:
        """Get all versions of a specific URL"""
        with self.get_connection() as conn:
            result = conn.execute(text("""
                SELECT * FROM crawled_pages WHERE url = :url ORDER BY version DESC
            """), {'url': url})
            return [dict(row._mapping) for row in result.fetchall()]

    # ============ VISAS ============

    def save_visa(self, visa_type: str, country: str, category: str,
                  requirements: Dict, fees: Dict, processing_time: str,
                  documents_required: List = None, timeline_stages: Dict = None,
                  cost_breakdown: Dict = None, source_urls: List = None) -> int:
        """Save visa with automatic versioning"""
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
        """Get latest version of all visas"""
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
        """Get visas as Visa model objects"""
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

    # ============ GENERAL CONTENT ============

    def save_general_content(
        self, country: str, title: str, content_type: str, summary: str,
        key_points: List[str], content: str, application_links: List[Dict[str, str]],
        source_url: str, metadata: Dict
    ) -> int:
        """Save general immigration content with versioning"""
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
        """Get general content as GeneralContent model objects"""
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
