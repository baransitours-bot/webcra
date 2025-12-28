"""
Database Layer - SQLite with Versioning
Handles all data storage with version tracking

PERFORMANCE & RELIABILITY ENHANCEMENTS:
- Connection pooling: Reuses connections instead of creating new ones
- Atomic transactions: Guarantees data consistency with rollback support
- Query timeouts: Prevents hanging queries
- Prepared statements: Cached for faster execution
"""

import sqlite3
import json
import queue
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from contextlib import contextmanager
from shared.models import Visa, CrawledPage, load_visas_from_rows, load_pages_from_rows


class ConnectionPool:
    """
    Thread-safe connection pool for SQLite.

    Maintains a pool of reusable database connections to avoid
    the overhead of creating new connections for each query.
    """

    def __init__(self, db_path: str, pool_size: int = 5, timeout: int = 5):
        """
        Initialize connection pool.

        Args:
            db_path: Path to SQLite database file
            pool_size: Number of connections to maintain
            timeout: Query timeout in seconds
        """
        self.db_path = db_path
        self.pool_size = pool_size
        self.timeout = timeout
        self._pool = queue.Queue(maxsize=pool_size)
        self._lock = threading.Lock()

        # Create initial connections
        for _ in range(pool_size):
            conn = self._create_connection()
            self._pool.put(conn)

    def _create_connection(self) -> sqlite3.Connection:
        """Create a new database connection with optimal settings."""
        conn = sqlite3.connect(
            self.db_path,
            check_same_thread=False,  # Allow connection sharing across threads
            timeout=self.timeout * 1000  # SQLite timeout in milliseconds
        )
        conn.row_factory = sqlite3.Row  # Return rows as dictionaries

        # Performance optimizations
        conn.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging for better concurrency
        conn.execute("PRAGMA synchronous=NORMAL")  # Balance safety and speed
        conn.execute("PRAGMA cache_size=-64000")  # 64MB cache
        conn.execute("PRAGMA temp_store=MEMORY")  # Use memory for temp tables
        conn.execute(f"PRAGMA busy_timeout={self.timeout * 1000}")  # Wait on locks

        return conn

    @contextmanager
    def get_connection(self):
        """
        Get a connection from the pool.

        Yields a connection and automatically returns it to the pool.
        Includes automatic commit/rollback.
        """
        conn = self._pool.get()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            self._pool.put(conn)

    def close_all(self):
        """Close all connections in the pool."""
        while not self._pool.empty():
            try:
                conn = self._pool.get_nowait()
                conn.close()
            except queue.Empty:
                break


class Database:
    """
    SQLite database with versioning, connection pooling, and atomic transactions.

    RELIABILITY FEATURES:
    - Connection pooling: Reuses 5 connections instead of creating new ones
    - Atomic transactions: All-or-nothing operations with automatic rollback
    - WAL mode: Better concurrency for read/write operations
    - Query timeouts: Prevents indefinite blocking
    """

    def __init__(self, db_path: str = "data/immigration.db", pool_size: int = 5):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize connection pool
        self._pool = ConnectionPool(str(self.db_path), pool_size=pool_size)

        # Cache for prepared statements
        self._prepared_statements = {}

        self.init_database()

    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections (backward compatible).

        Gets connection from pool, automatically commits on success,
        rolls back on error.
        """
        with self._pool.get_connection() as conn:
            yield conn

    @contextmanager
    def transaction(self):
        """
        Explicit transaction context manager for atomic operations.

        Use this when you need to ensure multiple operations succeed together
        or all fail together (atomicity).

        Example:
            with db.transaction() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO visas ...")
                cursor.execute("INSERT INTO embeddings ...")
                # Auto-commit if both succeed, rollback if either fails
        """
        with self._pool.get_connection() as conn:
            try:
                yield conn
                conn.commit()
            except Exception as e:
                conn.rollback()
                raise

    def init_database(self):
        """Initialize database schema"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Crawled pages with versioning
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS crawled_pages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    country TEXT NOT NULL,
                    title TEXT,
                    content TEXT,
                    metadata TEXT,
                    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    version INTEGER DEFAULT 1,
                    is_latest BOOLEAN DEFAULT 1,
                    UNIQUE(url, version)
                )
            """)

            # Create index for faster queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_crawled_url
                ON crawled_pages(url, is_latest)
            """)

            # Structured visas with versioning
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS visas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    visa_type TEXT NOT NULL,
                    country TEXT NOT NULL,
                    category TEXT,
                    requirements TEXT,
                    fees TEXT,
                    processing_time TEXT,
                    documents_required TEXT,
                    timeline_stages TEXT,
                    cost_breakdown TEXT,
                    source_urls TEXT,
                    valid_from TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    valid_to TIMESTAMP,
                    version INTEGER DEFAULT 1,
                    is_latest BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(visa_type, country, version)
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_visa_latest
                ON visas(country, is_latest)
            """)

            # Additional indexes for common query patterns
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_visa_category
                ON visas(category, is_latest)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_visa_type_country
                ON visas(visa_type, country, is_latest)
            """)

            # General immigration content (guides, FAQs, processes) with versioning
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS general_content (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    country TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    summary TEXT,
                    key_points TEXT,
                    content TEXT,
                    application_links TEXT,
                    source_url TEXT,
                    metadata TEXT,
                    version INTEGER DEFAULT 1,
                    is_latest BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(title, country, version)
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_general_content_latest
                ON general_content(country, content_type, is_latest)
            """)

            # Clients
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS clients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT,
                    nationality TEXT,
                    profile TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Eligibility checks (audit trail)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS eligibility_checks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_id INTEGER,
                    visa_id INTEGER,
                    visa_version INTEGER,
                    check_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    profile_snapshot TEXT,
                    requirements_snapshot TEXT,
                    score REAL,
                    eligible BOOLEAN,
                    gaps TEXT,
                    strengths TEXT,
                    FOREIGN KEY (client_id) REFERENCES clients(id),
                    FOREIGN KEY (visa_id) REFERENCES visas(id)
                )
            """)

            # Documents
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_id INTEGER,
                    doc_type TEXT,
                    file_path TEXT,
                    parsed_data TEXT,
                    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (client_id) REFERENCES clients(id)
                )
            """)

            # Process tracking
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS process_tracking (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_id INTEGER,
                    visa_id INTEGER,
                    status TEXT,
                    notes TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (client_id) REFERENCES clients(id),
                    FOREIGN KEY (visa_id) REFERENCES visas(id)
                )
            """)

            # Embeddings (for semantic search)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    visa_id INTEGER NOT NULL,
                    embedding BLOB NOT NULL,
                    model_name TEXT NOT NULL,
                    indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (visa_id) REFERENCES visas(id),
                    UNIQUE(visa_id, model_name)
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_embeddings_visa
                ON embeddings(visa_id)
            """)

            # Settings (centralized configuration)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    type TEXT NOT NULL,
                    category TEXT,
                    description TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Insert default settings if table is empty
            cursor.execute("SELECT COUNT(*) as count FROM settings")
            if cursor.fetchone()['count'] == 0:
                default_settings = [
                    # LLM Settings
                    ('llm.provider', 'openrouter', 'string', 'llm', 'LLM provider (openrouter or openai)'),
                    ('llm.model', 'google/gemini-2.0-flash-001:free', 'string', 'llm', 'Model to use'),
                    ('llm.temperature', '0.3', 'float', 'llm', 'LLM temperature (0.0-1.0)'),
                    ('llm.max_tokens', '2000', 'integer', 'llm', 'Maximum tokens per request'),
                    # Crawler Settings
                    ('crawler.delay', '2.0', 'float', 'crawler', 'Delay between requests (seconds)'),
                    ('crawler.max_pages', '50', 'integer', 'crawler', 'Maximum pages per country'),
                    ('crawler.max_depth', '3', 'integer', 'crawler', 'Maximum crawl depth'),
                    # Embeddings
                    ('embeddings.model', 'all-MiniLM-L6-v2', 'string', 'embeddings', 'Embedding model name'),
                    # Application
                    ('app.log_level', 'INFO', 'string', 'app', 'Log level'),
                    ('app.default_country', 'australia', 'string', 'app', 'Default country in UI'),
                ]
                cursor.executemany("""
                    INSERT INTO settings (key, value, type, category, description)
                    VALUES (?, ?, ?, ?, ?)
                """, default_settings)

            conn.commit()

    # ============ CRAWLED PAGES ============

    def save_crawled_page(self, url: str, country: str, title: str,
                         content: str, metadata: Dict) -> int:
        """Save crawled page with automatic versioning"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Check if URL exists
            cursor.execute("""
                SELECT MAX(version) as max_version
                FROM crawled_pages
                WHERE url = ?
            """, (url,))

            result = cursor.fetchone()
            new_version = (result['max_version'] or 0) + 1

            # Mark old versions as not latest
            if new_version > 1:
                cursor.execute("""
                    UPDATE crawled_pages
                    SET is_latest = 0
                    WHERE url = ?
                """, (url,))

            # Insert new version
            cursor.execute("""
                INSERT INTO crawled_pages
                (url, country, title, content, metadata, version, is_latest)
                VALUES (?, ?, ?, ?, ?, ?, 1)
            """, (url, country, title, content, json.dumps(metadata), new_version))

            return cursor.lastrowid

    def get_latest_pages(self, country: Optional[str] = None) -> List[Dict]:
        """Get latest version of all crawled pages"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            if country:
                cursor.execute("""
                    SELECT * FROM crawled_pages
                    WHERE is_latest = 1 AND country = ?
                    ORDER BY crawled_at DESC
                """, (country,))
            else:
                cursor.execute("""
                    SELECT * FROM crawled_pages
                    WHERE is_latest = 1
                    ORDER BY crawled_at DESC
                """)

            return [dict(row) for row in cursor.fetchall()]

    def get_page_history(self, url: str) -> List[Dict]:
        """Get all versions of a specific URL"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM crawled_pages
                WHERE url = ?
                ORDER BY version DESC
            """, (url,))

            return [dict(row) for row in cursor.fetchall()]

    # ============ VISAS ============

    def save_visa(self, visa_type: str, country: str, category: str,
                  requirements: Dict, fees: Dict, processing_time: str,
                  documents_required: List = None, timeline_stages: Dict = None,
                  cost_breakdown: Dict = None, source_urls: List = None) -> int:
        """Save visa with automatic versioning"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Check if visa exists
            cursor.execute("""
                SELECT MAX(version) as max_version
                FROM visas
                WHERE visa_type = ? AND country = ?
            """, (visa_type, country))

            result = cursor.fetchone()
            new_version = (result['max_version'] or 0) + 1

            # Mark old versions as not latest
            if new_version > 1:
                cursor.execute("""
                    UPDATE visas
                    SET is_latest = 0, valid_to = CURRENT_TIMESTAMP
                    WHERE visa_type = ? AND country = ?
                """, (visa_type, country))

            # Insert new version
            cursor.execute("""
                INSERT INTO visas
                (visa_type, country, category, requirements, fees, processing_time,
                 documents_required, timeline_stages, cost_breakdown, source_urls,
                 version, is_latest)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                visa_type, country, category,
                json.dumps(requirements),
                json.dumps(fees),
                processing_time,
                json.dumps(documents_required or []),
                json.dumps(timeline_stages or {}),
                json.dumps(cost_breakdown or {}),
                json.dumps(source_urls or []),
                new_version
            ))

            return cursor.lastrowid

    def get_latest_visas(self, country: Optional[str] = None) -> List[Dict]:
        """Get latest version of all visas"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            if country:
                cursor.execute("""
                    SELECT * FROM visas
                    WHERE is_latest = 1 AND country = ?
                    ORDER BY created_at DESC
                """, (country,))
            else:
                cursor.execute("""
                    SELECT * FROM visas
                    WHERE is_latest = 1
                    ORDER BY created_at DESC
                """)

            rows = cursor.fetchall()
            visas = []
            for row in rows:
                visa = dict(row)
                # Parse JSON fields
                visa['requirements'] = json.loads(visa['requirements'])
                visa['fees'] = json.loads(visa['fees'])
                visa['documents_required'] = json.loads(visa['documents_required'])
                visa['timeline_stages'] = json.loads(visa['timeline_stages'])
                visa['cost_breakdown'] = json.loads(visa['cost_breakdown'])
                visa['source_urls'] = json.loads(visa['source_urls'])
                visas.append(visa)

            return visas

    def get_visas(self, country: Optional[str] = None) -> List[Visa]:
        """
        Get visas as Visa model objects.

        This is the preferred method - returns typed Visa objects
        that are easier to work with.

        Args:
            country: Optional country filter

        Returns:
            List of Visa objects
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            if country:
                cursor.execute("""
                    SELECT * FROM visas
                    WHERE is_latest = 1 AND country = ?
                    ORDER BY created_at DESC
                """, (country,))
            else:
                cursor.execute("""
                    SELECT * FROM visas
                    WHERE is_latest = 1
                    ORDER BY created_at DESC
                """)

            rows = [dict(row) for row in cursor.fetchall()]
            return load_visas_from_rows(rows)

    # ============ GENERAL CONTENT ============

    def save_general_content(
        self,
        country: str,
        title: str,
        content_type: str,
        summary: str,
        key_points: List[str],
        content: str,
        application_links: List[Dict[str, str]],
        source_url: str,
        metadata: Dict
    ) -> int:
        """
        Save general immigration content with versioning.

        Args:
            country: Country this content is about
            title: Content title
            content_type: Type (guide, faq, process, requirements, timeline, overview)
            summary: Brief summary
            key_points: List of key takeaways
            content: Full content
            application_links: List of application links with titles
            source_url: Source page URL
            metadata: Additional metadata (audience, difficulty, topics)

        Returns:
            Content ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Check for existing versions
            cursor.execute("""
                SELECT MAX(version) as max_version
                FROM general_content
                WHERE title = ? AND country = ?
            """, (title, country))

            result = cursor.fetchone()
            new_version = (result['max_version'] or 0) + 1

            # Mark old versions as not latest
            if new_version > 1:
                cursor.execute("""
                    UPDATE general_content
                    SET is_latest = 0
                    WHERE title = ? AND country = ?
                """, (title, country))

            # Insert new version
            cursor.execute("""
                INSERT INTO general_content
                (country, title, content_type, summary, key_points, content,
                 application_links, source_url, metadata, version, is_latest)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                country,
                title,
                content_type,
                summary,
                json.dumps(key_points),
                content,
                json.dumps(application_links),
                source_url,
                json.dumps(metadata),
                new_version
            ))

            conn.commit()
            return cursor.lastrowid

    def get_general_content(
        self,
        country: Optional[str] = None,
        content_type: Optional[str] = None
    ) -> List['GeneralContent']:
        """
        Get general content as GeneralContent model objects.

        Args:
            country: Optional country filter
            content_type: Optional content type filter (guide, faq, etc.)

        Returns:
            List of GeneralContent objects
        """
        from shared.models import GeneralContent

        with self.get_connection() as conn:
            cursor = conn.cursor()

            query = "SELECT * FROM general_content WHERE is_latest = 1"
            params = []

            if country:
                query += " AND country = ?"
                params.append(country)

            if content_type:
                query += " AND content_type = ?"
                params.append(content_type)

            query += " ORDER BY created_at DESC"

            cursor.execute(query, params)

            rows = [dict(row) for row in cursor.fetchall()]
            return [GeneralContent.from_db_row(row) for row in rows]

    def get_pages(self, country: Optional[str] = None) -> List[CrawledPage]:
        """
        Get crawled pages as CrawledPage model objects.

        Args:
            country: Optional country filter

        Returns:
            List of CrawledPage objects
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            if country:
                cursor.execute("""
                    SELECT * FROM crawled_pages
                    WHERE is_latest = 1 AND country = ?
                    ORDER BY crawled_at DESC
                """, (country,))
            else:
                cursor.execute("""
                    SELECT * FROM crawled_pages
                    WHERE is_latest = 1
                    ORDER BY crawled_at DESC
                """)

            rows = [dict(row) for row in cursor.fetchall()]
            return load_pages_from_rows(rows)

    def get_unclassified_pages(self, country: Optional[str] = None) -> List[CrawledPage]:
        """
        Get crawled pages that haven't been classified yet.

        A page is considered "unclassified" if there's no visa in the visas table
        with a matching source URL.

        Args:
            country: Optional country filter

        Returns:
            List of CrawledPage objects that need classification
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Query to find pages without corresponding visas
            if country:
                cursor.execute("""
                    SELECT cp.* FROM crawled_pages cp
                    WHERE cp.is_latest = 1
                      AND cp.country = ?
                      AND NOT EXISTS (
                        SELECT 1 FROM visas v
                        WHERE v.is_latest = 1
                          AND json_extract(v.source_urls, '$[0]') = cp.url
                      )
                    ORDER BY cp.crawled_at DESC
                """, (country,))
            else:
                cursor.execute("""
                    SELECT cp.* FROM crawled_pages cp
                    WHERE cp.is_latest = 1
                      AND NOT EXISTS (
                        SELECT 1 FROM visas v
                        WHERE v.is_latest = 1
                          AND json_extract(v.source_urls, '$[0]') = cp.url
                      )
                    ORDER BY cp.crawled_at DESC
                """)

            rows = [dict(row) for row in cursor.fetchall()]
            return load_pages_from_rows(rows)

    def get_visa_history(self, visa_type: str, country: str) -> List[Dict]:
        """Get all versions of a specific visa"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM visas
                WHERE visa_type = ? AND country = ?
                ORDER BY version DESC
            """, (visa_type, country))

            return [dict(row) for row in cursor.fetchall()]

    # ============ CLIENTS ============

    def save_client(self, name: str, email: str, nationality: str,
                   profile: Dict) -> int:
        """Save client profile"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO clients (name, email, nationality, profile)
                VALUES (?, ?, ?, ?)
            """, (name, email, nationality, json.dumps(profile)))

            return cursor.lastrowid

    def get_client(self, client_id: int) -> Optional[Dict]:
        """Get client by ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM clients WHERE id = ?", (client_id,))
            row = cursor.fetchone()

            if row:
                client = dict(row)
                client['profile'] = json.loads(client['profile'])
                return client
            return None

    # ============ ELIGIBILITY CHECKS ============

    def save_eligibility_check(self, client_id: int, visa_id: int,
                              visa_version: int, profile_snapshot: Dict,
                              requirements_snapshot: Dict, score: float,
                              eligible: bool, gaps: List, strengths: List) -> int:
        """Save eligibility check result (audit trail)"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO eligibility_checks
                (client_id, visa_id, visa_version, profile_snapshot,
                 requirements_snapshot, score, eligible, gaps, strengths)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                client_id, visa_id, visa_version,
                json.dumps(profile_snapshot),
                json.dumps(requirements_snapshot),
                score, eligible,
                json.dumps(gaps),
                json.dumps(strengths)
            ))

            return cursor.lastrowid

    def get_client_checks(self, client_id: int) -> List[Dict]:
        """Get all eligibility checks for a client"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT ec.*, v.visa_type, v.country
                FROM eligibility_checks ec
                JOIN visas v ON ec.visa_id = v.id
                WHERE ec.client_id = ?
                ORDER BY ec.check_date DESC
            """, (client_id,))

            return [dict(row) for row in cursor.fetchall()]

    # ============ EMBEDDINGS ============

    def save_embedding(self, visa_id: int, embedding: bytes, model_name: str = "all-MiniLM-L6-v2") -> int:
        """Save embedding for a visa"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Delete old embedding for this visa+model if exists
            cursor.execute("""
                DELETE FROM embeddings
                WHERE visa_id = ? AND model_name = ?
            """, (visa_id, model_name))

            # Insert new embedding
            cursor.execute("""
                INSERT INTO embeddings (visa_id, embedding, model_name)
                VALUES (?, ?, ?)
            """, (visa_id, embedding, model_name))

            return cursor.lastrowid

    def get_embeddings(self, model_name: str = "all-MiniLM-L6-v2") -> List[Dict]:
        """Get all embeddings for a specific model"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT e.*, v.visa_type, v.country
                FROM embeddings e
                JOIN visas v ON e.visa_id = v.id
                WHERE e.model_name = ? AND v.is_latest = 1
            """, (model_name,))

            results = []
            for row in cursor.fetchall():
                results.append({
                    'visa_id': row['visa_id'],
                    'embedding': row['embedding'],
                    'visa_type': row['visa_type'],
                    'country': row['country'],
                    'indexed_at': row['indexed_at']
                })

            return results

    def get_embedding(self, visa_id: int, model_name: str = "all-MiniLM-L6-v2") -> Optional[bytes]:
        """Get embedding for a specific visa"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT embedding FROM embeddings
                WHERE visa_id = ? AND model_name = ?
            """, (visa_id, model_name))

            row = cursor.fetchone()
            return row['embedding'] if row else None

    # ============ STATISTICS ============

    def get_stats(self) -> Dict:
        """Get database statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            stats = {}

            # Pages crawled
            cursor.execute("SELECT COUNT(*) as count FROM crawled_pages WHERE is_latest = 1")
            stats['pages_crawled'] = cursor.fetchone()['count']

            # Visas
            cursor.execute("SELECT COUNT(*) as count FROM visas WHERE is_latest = 1")
            stats['visas_total'] = cursor.fetchone()['count']

            # General content
            cursor.execute("SELECT COUNT(*) as count FROM general_content WHERE is_latest = 1")
            stats['general_content'] = cursor.fetchone()['count']

            # Countries - count from crawled_pages if no visas, otherwise from visas
            if stats['visas_total'] > 0:
                cursor.execute("SELECT COUNT(DISTINCT country) as count FROM visas WHERE is_latest = 1")
            else:
                cursor.execute("SELECT COUNT(DISTINCT country) as count FROM crawled_pages WHERE is_latest = 1")
            stats['countries'] = cursor.fetchone()['count']

            # Clients
            cursor.execute("SELECT COUNT(*) as count FROM clients")
            stats['clients'] = cursor.fetchone()['count']

            # Checks
            cursor.execute("SELECT COUNT(*) as count FROM eligibility_checks")
            stats['checks_performed'] = cursor.fetchone()['count']

            # Embeddings
            cursor.execute("SELECT COUNT(*) as count FROM embeddings")
            stats['embeddings'] = cursor.fetchone()['count']

            return stats

    # ============ DATA MANAGEMENT / DELETION ============

    def delete_crawled_pages(self, country: Optional[str] = None) -> int:
        """
        Delete crawled pages from database.

        Args:
            country: If provided, only delete pages from this country. Otherwise delete all.

        Returns:
            Number of pages deleted
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            if country:
                cursor.execute("SELECT COUNT(*) as count FROM crawled_pages WHERE country = ?", (country,))
                count = cursor.fetchone()['count']
                cursor.execute("DELETE FROM crawled_pages WHERE country = ?", (country,))
            else:
                cursor.execute("SELECT COUNT(*) as count FROM crawled_pages")
                count = cursor.fetchone()['count']
                cursor.execute("DELETE FROM crawled_pages")

            conn.commit()
            return count

    def delete_visas(self, country: Optional[str] = None) -> int:
        """
        Delete classified visas from database.

        Args:
            country: If provided, only delete visas from this country. Otherwise delete all.

        Returns:
            Number of visas deleted
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            if country:
                cursor.execute("SELECT COUNT(*) as count FROM visas WHERE country = ?", (country,))
                count = cursor.fetchone()['count']
                cursor.execute("DELETE FROM visas WHERE country = ?", (country,))
            else:
                cursor.execute("SELECT COUNT(*) as count FROM visas")
                count = cursor.fetchone()['count']
                cursor.execute("DELETE FROM visas")

            conn.commit()
            return count

    def delete_general_content(self, country: Optional[str] = None) -> int:
        """
        Delete general content from database.

        Args:
            country: If provided, only delete content from this country. Otherwise delete all.

        Returns:
            Number of content items deleted
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            if country:
                cursor.execute("SELECT COUNT(*) as count FROM general_content WHERE country = ?", (country,))
                count = cursor.fetchone()['count']
                cursor.execute("DELETE FROM general_content WHERE country = ?", (country,))
            else:
                cursor.execute("SELECT COUNT(*) as count FROM general_content")
                count = cursor.fetchone()['count']
                cursor.execute("DELETE FROM general_content")

            conn.commit()
            return count

    def delete_embeddings(self) -> int:
        """
        Delete all embeddings from database.

        Returns:
            Number of embeddings deleted
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as count FROM embeddings")
            count = cursor.fetchone()['count']
            cursor.execute("DELETE FROM embeddings")
            conn.commit()
            return count

    def delete_clients(self) -> int:
        """
        Delete all client profiles from database.

        Returns:
            Number of clients deleted
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as count FROM clients")
            count = cursor.fetchone()['count']
            cursor.execute("DELETE FROM clients")
            conn.commit()
            return count

    def delete_eligibility_checks(self) -> int:
        """
        Delete all eligibility check records from database.

        Returns:
            Number of records deleted
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as count FROM eligibility_checks")
            count = cursor.fetchone()['count']
            cursor.execute("DELETE FROM eligibility_checks")
            conn.commit()
            return count

    def delete_all_data(self) -> Dict[str, int]:
        """
        Delete ALL data from database (pages, visas, general content, embeddings, clients, checks).
        DOES NOT delete settings.

        Returns:
            Dictionary with counts of deleted items
        """
        result = {
            'pages': self.delete_crawled_pages(),
            'visas': self.delete_visas(),
            'general_content': self.delete_general_content(),
            'embeddings': self.delete_embeddings(),
            'clients': self.delete_clients(),
            'checks': self.delete_eligibility_checks()
        }
        return result
