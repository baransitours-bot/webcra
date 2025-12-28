"""
Database Migration System
Adds modern features: embeddings versioning, query logs, chat history
"""

import sqlite3
import pickle
from pathlib import Path
from typing import Dict, Any
from datetime import datetime
from shared.logger import setup_logger

logger = setup_logger('database_migrations')


class DatabaseMigrator:
    """Handles database schema migrations"""

    def __init__(self, db_path: str = "data/immigration.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def check_migration_status(self) -> Dict[str, bool]:
        """Check which migrations have been applied"""
        conn = self.get_connection()
        cursor = conn.cursor()

        status = {}

        # Check if modern embeddings table exists
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='embeddings_v2'
        """)
        status['embeddings_v2'] = cursor.fetchone() is not None

        # Check if query_logs table exists
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='query_logs'
        """)
        status['query_logs'] = cursor.fetchone() is not None

        # Check if chat_sessions table exists
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='chat_sessions'
        """)
        status['chat_sessions'] = cursor.fetchone() is not None

        # Check if chat_messages table exists
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='chat_messages'
        """)
        status['chat_messages'] = cursor.fetchone() is not None

        conn.close()
        return status

    def migrate_to_modern_schema(self) -> Dict[str, Any]:
        """
        Migrate database to modern schema with:
        - Embeddings versioning (supports both visas and general content)
        - Query logging
        - Chat sessions and messages

        Returns:
            Migration result summary
        """
        logger.info("Starting database migration to modern schema...")

        conn = self.get_connection()
        cursor = conn.cursor()

        result = {
            'success': False,
            'tables_created': [],
            'errors': [],
            'old_embeddings_migrated': 0
        }

        try:
            # ============ EMBEDDINGS V2 TABLE ============
            logger.info("Creating modern embeddings table...")

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS embeddings_v2 (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    -- Content reference (generic - supports visas AND general content)
                    content_type TEXT NOT NULL,        -- 'visa' or 'general_content'
                    content_id INTEGER NOT NULL,       -- ID of the visa or general_content

                    -- Embedding data
                    embedding BLOB NOT NULL,           -- Pickled numpy array
                    embedding_dim INTEGER NOT NULL,    -- Dimension (384 for all-MiniLM-L6-v2)

                    -- Model info
                    model_name TEXT NOT NULL,          -- 'all-MiniLM-L6-v2'
                    model_version TEXT,                -- Model version if available

                    -- Versioning
                    version INTEGER NOT NULL DEFAULT 1,
                    is_latest INTEGER NOT NULL DEFAULT 1,  -- 0 or 1

                    -- Metadata
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by TEXT DEFAULT 'system',

                    -- Indexes
                    UNIQUE(content_type, content_id, version)
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_embeddings_v2_latest
                ON embeddings_v2(content_type, content_id, is_latest)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_embeddings_v2_version
                ON embeddings_v2(version)
            """)

            result['tables_created'].append('embeddings_v2')
            logger.info("✓ Created embeddings_v2 table")

            # Migrate old embeddings to new table
            logger.info("Migrating old embeddings to new schema...")
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='embeddings'")
            if cursor.fetchone():
                # Old table exists, migrate data
                cursor.execute("""
                    SELECT e.*, v.id as visa_db_id
                    FROM embeddings e
                    JOIN visas v ON e.visa_id = v.id
                    WHERE v.is_latest = 1
                """)

                old_embeddings = cursor.fetchall()
                migrated = 0

                for old_emb in old_embeddings:
                    # Get embedding dimension
                    embedding_blob = old_emb['embedding']
                    try:
                        import numpy as np
                        embedding_array = pickle.loads(embedding_blob)
                        dim = len(embedding_array) if hasattr(embedding_array, '__len__') else 384
                    except:
                        dim = 384  # Default dimension

                    # Insert into new table
                    cursor.execute("""
                        INSERT OR IGNORE INTO embeddings_v2
                        (content_type, content_id, embedding, embedding_dim,
                         model_name, version, is_latest, created_at)
                        VALUES (?, ?, ?, ?, ?, 1, 1, ?)
                    """, (
                        'visa',
                        old_emb['visa_db_id'],
                        embedding_blob,
                        dim,
                        old_emb['model_name'],
                        old_emb['indexed_at']
                    ))
                    migrated += 1

                result['old_embeddings_migrated'] = migrated
                logger.info(f"✓ Migrated {migrated} old embeddings to new schema")

            # ============ QUERY LOGS TABLE ============
            logger.info("Creating query_logs table...")

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS query_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    -- Query info
                    query TEXT NOT NULL,               -- User's question
                    user_profile TEXT,                 -- JSON of user profile if provided

                    -- Context sent to LLM
                    visas_context TEXT,                -- JSON array of visas sent to LLM
                    general_context TEXT,              -- JSON array of general content sent to LLM
                    full_context TEXT,                 -- Full formatted context string

                    -- LLM details
                    llm_provider TEXT,                 -- 'openai' or 'openrouter'
                    llm_model TEXT,                    -- Model used
                    system_prompt TEXT,                -- System prompt used

                    -- Response
                    answer TEXT,                       -- LLM's answer

                    -- Metadata
                    embedding_version INTEGER,         -- Which embedding version was used
                    retrieval_method TEXT,             -- 'enhanced' or 'basic'
                    tokens_used INTEGER,               -- Total tokens if available
                    response_time_ms INTEGER,          -- How long it took

                    -- Status
                    status TEXT DEFAULT 'success',     -- 'success', 'error', 'timeout'
                    error_message TEXT,                -- Error details if failed

                    -- Session tracking
                    session_id TEXT,                   -- Link to chat session if part of conversation

                    -- Timestamps
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_query_logs_session
                ON query_logs(session_id)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_query_logs_created
                ON query_logs(created_at)
            """)

            result['tables_created'].append('query_logs')
            logger.info("✓ Created query_logs table")

            # ============ CHAT SESSIONS TABLE ============
            logger.info("Creating chat_sessions table...")

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    id TEXT PRIMARY KEY,               -- UUID

                    -- Session metadata
                    title TEXT,                        -- Auto-generated or user-set
                    user_profile TEXT,                 -- JSON of user profile for this session

                    -- Configuration for this session
                    config TEXT,                       -- JSON of session-specific config
                                                       -- (LLM model, temperature, embedding version, etc.)

                    -- Status
                    is_active INTEGER DEFAULT 1,      -- 0 or 1
                    message_count INTEGER DEFAULT 0,

                    -- Timestamps
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_message_at TIMESTAMP
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_sessions_active
                ON chat_sessions(is_active, updated_at DESC)
            """)

            result['tables_created'].append('chat_sessions')
            logger.info("✓ Created chat_sessions table")

            # ============ CHAT MESSAGES TABLE ============
            logger.info("Creating chat_messages table...")

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    -- Session reference
                    session_id TEXT NOT NULL,

                    -- Message data
                    role TEXT NOT NULL,                -- 'user' or 'assistant'
                    content TEXT NOT NULL,             -- Message content

                    -- Context (for assistant messages)
                    context_visas TEXT,                -- JSON of visas used for this response
                    context_general TEXT,              -- JSON of general content used
                    query_log_id INTEGER,              -- Link to query_logs for full details

                    -- Metadata
                    tokens INTEGER,                    -- Token count
                    model_used TEXT,                   -- Which LLM model generated this

                    -- Timestamps
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE,
                    FOREIGN KEY (query_log_id) REFERENCES query_logs(id)
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_session
                ON chat_messages(session_id, created_at)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_role
                ON chat_messages(role)
            """)

            result['tables_created'].append('chat_messages')
            logger.info("✓ Created chat_messages table")

            # Commit all changes
            conn.commit()

            result['success'] = True
            logger.info("✅ Migration completed successfully!")

        except Exception as e:
            conn.rollback()
            result['errors'].append(str(e))
            logger.error(f"❌ Migration failed: {e}")
            import traceback
            logger.error(traceback.format_exc())

        finally:
            conn.close()

        return result

    def migrate_cache_to_database(self) -> Dict[str, Any]:
        """
        Migrate embeddings from .pkl cache files to database.

        This is separate from schema migration because cache files
        may not exist on all systems.

        Returns:
            Migration result with counts
        """
        logger.info("Migrating embeddings from cache files to database...")

        result = {
            'success': False,
            'visa_embeddings_migrated': 0,
            'general_embeddings_migrated': 0,
            'errors': []
        }

        visa_cache = Path('data/.visa_embeddings.pkl')
        general_cache = Path('data/.general_embeddings.pkl')

        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Migrate visa embeddings
            if visa_cache.exists():
                logger.info("Loading visa embeddings cache...")
                with open(visa_cache, 'rb') as f:
                    visa_embeddings = pickle.load(f)

                logger.info(f"Found {len(visa_embeddings)} visa embeddings in cache")

                for visa_id, data in visa_embeddings.items():
                    embedding = data['embedding']
                    visa_obj = data.get('visa', {})

                    # Get dimension
                    try:
                        import numpy as np
                        dim = len(embedding) if hasattr(embedding, '__len__') else 384
                    except:
                        dim = 384

                    # Pickle the embedding for storage
                    embedding_blob = pickle.dumps(embedding)

                    # Insert into database
                    cursor.execute("""
                        INSERT OR REPLACE INTO embeddings_v2
                        (content_type, content_id, embedding, embedding_dim,
                         model_name, version, is_latest, created_by)
                        VALUES (?, ?, ?, ?, ?, 1, 1, 'cache_migration')
                    """, (
                        'visa',
                        visa_id,
                        embedding_blob,
                        dim,
                        'all-MiniLM-L6-v2'
                    ))

                    result['visa_embeddings_migrated'] += 1

                logger.info(f"✓ Migrated {result['visa_embeddings_migrated']} visa embeddings")

            # Migrate general content embeddings
            if general_cache.exists():
                logger.info("Loading general content embeddings cache...")
                with open(general_cache, 'rb') as f:
                    general_embeddings = pickle.load(f)

                logger.info(f"Found {len(general_embeddings)} general embeddings in cache")

                for content_id, data in general_embeddings.items():
                    embedding = data['embedding']

                    # Get dimension
                    try:
                        import numpy as np
                        dim = len(embedding) if hasattr(embedding, '__len__') else 384
                    except:
                        dim = 384

                    # Pickle the embedding for storage
                    embedding_blob = pickle.dumps(embedding)

                    # Insert into database
                    cursor.execute("""
                        INSERT OR REPLACE INTO embeddings_v2
                        (content_type, content_id, embedding, embedding_dim,
                         model_name, version, is_latest, created_by)
                        VALUES (?, ?, ?, ?, ?, 1, 1, 'cache_migration')
                    """, (
                        'general_content',
                        content_id,
                        embedding_blob,
                        dim,
                        'all-MiniLM-L6-v2'
                    ))

                    result['general_embeddings_migrated'] += 1

                logger.info(f"✓ Migrated {result['general_embeddings_migrated']} general embeddings")

            conn.commit()
            result['success'] = True
            logger.info("✅ Cache migration completed!")

        except Exception as e:
            conn.rollback()
            result['errors'].append(str(e))
            logger.error(f"❌ Cache migration failed: {e}")
            import traceback
            logger.error(traceback.format_exc())

        finally:
            conn.close()

        return result

    def run_all_migrations(self) -> Dict[str, Any]:
        """Run all pending migrations"""
        logger.info("=" * 60)
        logger.info("Starting full database migration...")
        logger.info("=" * 60)

        # Check current status
        status = self.check_migration_status()
        logger.info(f"Current migration status: {status}")

        results = {
            'schema_migration': None,
            'cache_migration': None,
            'all_success': False
        }

        # Run schema migration
        if not all(status.values()):
            logger.info("\nRunning schema migration...")
            results['schema_migration'] = self.migrate_to_modern_schema()
        else:
            logger.info("\n✓ Schema already migrated")
            results['schema_migration'] = {'success': True, 'already_migrated': True}

        # Run cache migration if schema succeeded
        if results['schema_migration']['success']:
            logger.info("\nRunning cache migration...")
            results['cache_migration'] = self.migrate_cache_to_database()

        results['all_success'] = (
            results['schema_migration']['success'] and
            results['cache_migration']['success']
        )

        logger.info("=" * 60)
        if results['all_success']:
            logger.info("✅ All migrations completed successfully!")
        else:
            logger.error("❌ Some migrations failed. Check logs above.")
        logger.info("=" * 60)

        return results


def run_migrations():
    """
    Standalone migration runner.

    Usage:
        python -c "from shared.database_migrations import run_migrations; run_migrations()"
    """
    migrator = DatabaseMigrator()
    results = migrator.run_all_migrations()

    print("\n" + "=" * 60)
    print("MIGRATION SUMMARY")
    print("=" * 60)

    if results['schema_migration']:
        print("\n📋 Schema Migration:")
        print(f"  Success: {results['schema_migration']['success']}")
        print(f"  Tables created: {results['schema_migration'].get('tables_created', [])}")
        print(f"  Old embeddings migrated: {results['schema_migration'].get('old_embeddings_migrated', 0)}")
        if results['schema_migration'].get('errors'):
            print(f"  Errors: {results['schema_migration']['errors']}")

    if results['cache_migration']:
        print("\n💾 Cache Migration:")
        print(f"  Success: {results['cache_migration']['success']}")
        print(f"  Visa embeddings: {results['cache_migration'].get('visa_embeddings_migrated', 0)}")
        print(f"  General embeddings: {results['cache_migration'].get('general_embeddings_migrated', 0)}")
        if results['cache_migration'].get('errors'):
            print(f"  Errors: {results['cache_migration']['errors']}")

    print("\n" + "=" * 60)
    print(f"Overall: {'✅ SUCCESS' if results['all_success'] else '❌ FAILED'}")
    print("=" * 60)

    return results


if __name__ == '__main__':
    run_migrations()
