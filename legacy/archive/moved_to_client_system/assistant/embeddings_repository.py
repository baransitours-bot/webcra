"""
Embeddings Repository - Database Layer for Vector Embeddings
Handles all embedding storage with versioning support
"""

import sqlite3
import pickle
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from shared.logger import setup_logger

logger = setup_logger('embeddings_repository')


class EmbeddingsRepository:
    """
    Repository for managing vector embeddings in database with versioning.

    Supports:
    - Both visa and general_content embeddings
    - Multiple embedding versions (can compare different models/approaches)
    - Version selection (latest or specific version)
    - Bulk operations for efficiency
    """

    def __init__(self, db_path: str = "data/immigration.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # ============ SAVE OPERATIONS ============

    def save_embedding(
        self,
        content_type: str,
        content_id: int,
        embedding: np.ndarray,
        model_name: str = 'all-MiniLM-L6-v2',
        model_version: Optional[str] = None,
        version: Optional[int] = None
    ) -> int:
        """
        Save a single embedding to database.

        Args:
            content_type: 'visa' or 'general_content'
            content_id: ID of the content (visa.id or general_content.id)
            embedding: Numpy array of the embedding
            model_name: Name of the embedding model used
            model_version: Optional model version string
            version: Optional specific version number (auto-increments if None)

        Returns:
            Embedding ID
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Get current max version if not specified
            if version is None:
                cursor.execute("""
                    SELECT MAX(version) as max_version
                    FROM embeddings_v2
                    WHERE content_type = ? AND content_id = ?
                """, (content_type, content_id))

                result = cursor.fetchone()
                version = (result['max_version'] or 0) + 1

            # Mark old versions as not latest
            if version > 1:
                cursor.execute("""
                    UPDATE embeddings_v2
                    SET is_latest = 0
                    WHERE content_type = ? AND content_id = ?
                """, (content_type, content_id))

            # Pickle the numpy array
            embedding_blob = pickle.dumps(embedding)
            embedding_dim = len(embedding)

            # Insert new embedding
            cursor.execute("""
                INSERT INTO embeddings_v2
                (content_type, content_id, embedding, embedding_dim,
                 model_name, model_version, version, is_latest)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                content_type,
                content_id,
                embedding_blob,
                embedding_dim,
                model_name,
                model_version,
                version
            ))

            conn.commit()
            embedding_id = cursor.lastrowid

            logger.debug(f"Saved embedding: {content_type}#{content_id} v{version}")
            return embedding_id

        finally:
            conn.close()

    def save_embeddings_bulk(
        self,
        embeddings_data: List[Dict],
        model_name: str = 'all-MiniLM-L6-v2',
        version: Optional[int] = None
    ) -> int:
        """
        Save multiple embeddings in one transaction (faster).

        Args:
            embeddings_data: List of dicts with keys:
                - content_type: 'visa' or 'general_content'
                - content_id: ID of the content
                - embedding: Numpy array
            model_name: Name of the embedding model
            version: Optional global version number for all embeddings

        Returns:
            Number of embeddings saved
        """
        if not embeddings_data:
            return 0

        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # If version specified, mark all old versions as not latest
            if version is not None:
                for data in embeddings_data:
                    cursor.execute("""
                        UPDATE embeddings_v2
                        SET is_latest = 0
                        WHERE content_type = ? AND content_id = ?
                    """, (data['content_type'], data['content_id']))

            # Prepare bulk insert data
            insert_data = []
            for data in embeddings_data:
                content_type = data['content_type']
                content_id = data['content_id']
                embedding = data['embedding']

                # Get version if not specified
                current_version = version
                if current_version is None:
                    cursor.execute("""
                        SELECT MAX(version) as max_version
                        FROM embeddings_v2
                        WHERE content_type = ? AND content_id = ?
                    """, (content_type, content_id))
                    result = cursor.fetchone()
                    current_version = (result['max_version'] or 0) + 1

                # Pickle embedding
                embedding_blob = pickle.dumps(embedding)
                embedding_dim = len(embedding)

                insert_data.append((
                    content_type,
                    content_id,
                    embedding_blob,
                    embedding_dim,
                    model_name,
                    None,  # model_version
                    current_version,
                    1  # is_latest
                ))

            # Bulk insert
            cursor.executemany("""
                INSERT OR REPLACE INTO embeddings_v2
                (content_type, content_id, embedding, embedding_dim,
                 model_name, model_version, version, is_latest)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, insert_data)

            conn.commit()
            count = len(insert_data)

            logger.info(f"Saved {count} embeddings in bulk")
            return count

        finally:
            conn.close()

    # ============ RETRIEVAL OPERATIONS ============

    def get_embeddings(
        self,
        content_type: Optional[str] = None,
        version: str = 'latest'
    ) -> List[Dict]:
        """
        Get embeddings from database.

        Args:
            content_type: Optional filter ('visa' or 'general_content')
            version: 'latest' or specific version number

        Returns:
            List of embedding dictionaries with:
                - id: embedding ID
                - content_type: 'visa' or 'general_content'
                - content_id: ID of the content
                - embedding: Numpy array (unpickled)
                - model_name: Model used
                - version: Version number
                - created_at: Timestamp
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            query = "SELECT * FROM embeddings_v2 WHERE 1=1"
            params = []

            if content_type:
                query += " AND content_type = ?"
                params.append(content_type)

            if version == 'latest':
                query += " AND is_latest = 1"
            else:
                query += " AND version = ?"
                params.append(int(version))

            query += " ORDER BY created_at DESC"

            cursor.execute(query, params)
            rows = cursor.fetchall()

            embeddings = []
            corrupted_count = 0

            for row in rows:
                try:
                    # Unpickle the embedding
                    embedding_array = pickle.loads(row['embedding'])

                    embeddings.append({
                        'id': row['id'],
                        'content_type': row['content_type'],
                        'content_id': row['content_id'],
                        'embedding': embedding_array,
                        'embedding_dim': row['embedding_dim'],
                        'model_name': row['model_name'],
                        'model_version': row['model_version'],
                        'version': row['version'],
                        'is_latest': row['is_latest'],
                        'created_at': row['created_at'],
                        'created_by': row['created_by']
                    })
                except Exception as e:
                    # Skip corrupted embeddings
                    corrupted_count += 1
                    logger.warning(f"Skipping corrupted embedding (id={row['id']}): {str(e)[:100]}")
                    continue

            if corrupted_count > 0:
                logger.warning(f"⚠️ Skipped {corrupted_count} corrupted embeddings. Consider clearing and re-indexing.")

            logger.debug(f"Retrieved {len(embeddings)} valid embeddings (type={content_type}, version={version})")
            return embeddings

        finally:
            conn.close()

    def get_embedding_for_content(
        self,
        content_type: str,
        content_id: int,
        version: str = 'latest'
    ) -> Optional[np.ndarray]:
        """
        Get embedding for specific content.

        Args:
            content_type: 'visa' or 'general_content'
            content_id: ID of the content
            version: 'latest' or specific version number

        Returns:
            Numpy array or None if not found
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            if version == 'latest':
                cursor.execute("""
                    SELECT embedding FROM embeddings_v2
                    WHERE content_type = ? AND content_id = ? AND is_latest = 1
                """, (content_type, content_id))
            else:
                cursor.execute("""
                    SELECT embedding FROM embeddings_v2
                    WHERE content_type = ? AND content_id = ? AND version = ?
                """, (content_type, content_id, int(version)))

            row = cursor.fetchone()

            if row:
                return pickle.loads(row['embedding'])
            return None

        finally:
            conn.close()

    # ============ VERSION MANAGEMENT ============

    def get_embedding_versions(self) -> List[Dict]:
        """
        Get list of all embedding versions with metadata.

        Returns:
            List of version info dicts:
                - version: Version number
                - count: Number of embeddings in this version
                - model_name: Model used
                - created_at: When first embedding was created
                - is_latest: Whether this is the latest version
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT
                    version,
                    COUNT(*) as count,
                    model_name,
                    MIN(created_at) as created_at,
                    MAX(is_latest) as is_latest
                FROM embeddings_v2
                GROUP BY version
                ORDER BY version DESC
            """)

            rows = cursor.fetchall()

            versions = []
            for row in rows:
                versions.append({
                    'version': row['version'],
                    'count': row['count'],
                    'model_name': row['model_name'],
                    'created_at': row['created_at'],
                    'is_latest': bool(row['is_latest'])
                })

            return versions

        finally:
            conn.close()

    def set_latest_version(self, version: int) -> bool:
        """
        Mark a specific version as latest.

        This allows switching between embedding versions without
        re-indexing everything.

        Args:
            version: Version number to mark as latest

        Returns:
            True if successful
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Mark all as not latest
            cursor.execute("UPDATE embeddings_v2 SET is_latest = 0")

            # Mark specified version as latest
            cursor.execute("""
                UPDATE embeddings_v2
                SET is_latest = 1
                WHERE version = ?
            """, (version,))

            conn.commit()

            logger.info(f"Set embedding version {version} as latest")
            return True

        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to set latest version: {e}")
            return False

        finally:
            conn.close()

    def get_latest_version_number(self) -> int:
        """
        Get the current latest version number.

        Returns:
            Latest version number (1 if no embeddings exist)
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT MAX(version) as max_version
                FROM embeddings_v2
                WHERE is_latest = 1
            """)

            result = cursor.fetchone()
            return result['max_version'] or 1

        finally:
            conn.close()

    # ============ STATISTICS ============

    def get_stats(self, version: str = 'latest') -> Dict:
        """
        Get embedding statistics.

        Args:
            version: 'latest' or specific version number

        Returns:
            Statistics dict with counts by content type
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            stats = {
                'total_embeddings': 0,
                'visa_embeddings': 0,
                'general_embeddings': 0,
                'version': version,
                'model_name': None
            }

            if version == 'latest':
                condition = "is_latest = 1"
                params = []
            else:
                condition = "version = ?"
                params = [int(version)]

            # Total
            cursor.execute(f"""
                SELECT COUNT(*) as count, model_name
                FROM embeddings_v2
                WHERE {condition}
                GROUP BY model_name
            """, params)

            row = cursor.fetchone()
            if row:
                stats['total_embeddings'] = row['count']
                stats['model_name'] = row['model_name']

            # By content type
            cursor.execute(f"""
                SELECT content_type, COUNT(*) as count
                FROM embeddings_v2
                WHERE {condition}
                GROUP BY content_type
            """, params)

            for row in cursor.fetchall():
                if row['content_type'] == 'visa':
                    stats['visa_embeddings'] = row['count']
                elif row['content_type'] == 'general_content':
                    stats['general_embeddings'] = row['count']

            return stats

        finally:
            conn.close()

    # ============ DELETION OPERATIONS ============

    def delete_embeddings(
        self,
        content_type: Optional[str] = None,
        version: Optional[int] = None
    ) -> int:
        """
        Delete embeddings from database.

        Args:
            content_type: Optional filter ('visa' or 'general_content')
            version: Optional specific version (deletes all if None)

        Returns:
            Number of embeddings deleted
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            query = "DELETE FROM embeddings_v2 WHERE 1=1"
            params = []

            if content_type:
                query += " AND content_type = ?"
                params.append(content_type)

            if version is not None:
                query += " AND version = ?"
                params.append(version)

            cursor.execute(query, params)
            deleted = cursor.rowcount

            conn.commit()
            logger.info(f"Deleted {deleted} embeddings")
            return deleted

        finally:
            conn.close()

    def clear_all_embeddings(self) -> int:
        """
        Delete ALL embeddings from database.

        Returns:
            Number of embeddings deleted
        """
        return self.delete_embeddings()
