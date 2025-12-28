"""
Query Log Repository - Database Layer for Query Logging
Logs every Assistant query with full context sent to LLM
"""

import sqlite3
import json
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from shared.logger import setup_logger

logger = setup_logger('query_log_repository')


class QueryLogRepository:
    """
    Repository for managing query logs in database.

    Logs every query with:
    - User's question
    - Visas sent as context
    - General content sent as context
    - Full formatted context string
    - LLM response
    - Metadata (model, tokens, response time, etc.)
    """

    def __init__(self, db_path: str = "data/immigration.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # ============ CREATE OPERATIONS ============

    def log_query(
        self,
        query: str,
        answer: str,
        visas_context: List[Dict],
        general_context: List[Dict],
        full_context: str,
        llm_provider: str,
        llm_model: str,
        system_prompt: str,
        user_profile: Optional[Dict] = None,
        embedding_version: Optional[int] = None,
        retrieval_method: str = 'basic',
        tokens_used: Optional[int] = None,
        response_time_ms: Optional[int] = None,
        session_id: Optional[str] = None,
        status: str = 'success',
        error_message: Optional[str] = None
    ) -> int:
        """
        Log a query with full context.

        Args:
            query: User's question
            answer: LLM's answer
            visas_context: List of visa dicts sent to LLM
            general_context: List of general content dicts sent to LLM
            full_context: Full formatted context string
            llm_provider: 'openai' or 'openrouter'
            llm_model: Model name used
            system_prompt: System prompt used
            user_profile: Optional user profile dict
            embedding_version: Which embedding version was used
            retrieval_method: 'enhanced' or 'basic'
            tokens_used: Total tokens if available
            response_time_ms: Response time in milliseconds
            session_id: Optional session ID for chat history linking
            status: 'success', 'error', or 'timeout'
            error_message: Error details if failed

        Returns:
            Query log ID
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO query_logs (
                    query, user_profile, visas_context, general_context, full_context,
                    llm_provider, llm_model, system_prompt, answer,
                    embedding_version, retrieval_method, tokens_used, response_time_ms,
                    status, error_message, session_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                query,
                json.dumps(user_profile) if user_profile else None,
                json.dumps(visas_context),
                json.dumps(general_context),
                full_context,
                llm_provider,
                llm_model,
                system_prompt,
                answer,
                embedding_version,
                retrieval_method,
                tokens_used,
                response_time_ms,
                status,
                error_message,
                session_id
            ))

            conn.commit()
            log_id = cursor.lastrowid

            logger.debug(f"Logged query #{log_id}: {query[:50]}...")
            return log_id

        finally:
            conn.close()

    # ============ READ OPERATIONS ============

    def get_query_logs(
        self,
        session_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
        status: Optional[str] = None
    ) -> List[Dict]:
        """
        Get query logs from database.

        Args:
            session_id: Optional filter by session
            limit: Maximum number of logs to return
            offset: Offset for pagination
            status: Optional filter by status ('success', 'error', 'timeout')

        Returns:
            List of query log dictionaries
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            query = "SELECT * FROM query_logs WHERE 1=1"
            params = []

            if session_id:
                query += " AND session_id = ?"
                params.append(session_id)

            if status:
                query += " AND status = ?"
                params.append(status)

            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor.execute(query, params)
            rows = cursor.fetchall()

            logs = []
            for row in rows:
                log = dict(row)
                # Parse JSON fields
                if log['user_profile']:
                    log['user_profile'] = json.loads(log['user_profile'])
                if log['visas_context']:
                    log['visas_context'] = json.loads(log['visas_context'])
                if log['general_context']:
                    log['general_context'] = json.loads(log['general_context'])
                logs.append(log)

            return logs

        finally:
            conn.close()

    def get_query_by_id(self, query_id: int) -> Optional[Dict]:
        """
        Get a specific query log by ID.

        Args:
            query_id: Query log ID

        Returns:
            Query log dict or None if not found
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT * FROM query_logs WHERE id = ?
            """, (query_id,))

            row = cursor.fetchone()
            if not row:
                return None

            log = dict(row)
            # Parse JSON fields
            if log['user_profile']:
                log['user_profile'] = json.loads(log['user_profile'])
            if log['visas_context']:
                log['visas_context'] = json.loads(log['visas_context'])
            if log['general_context']:
                log['general_context'] = json.loads(log['general_context'])

            return log

        finally:
            conn.close()

    def get_recent_queries(self, limit: int = 10) -> List[Dict]:
        """
        Get most recent query logs.

        Args:
            limit: Number of recent queries

        Returns:
            List of query log dictionaries
        """
        return self.get_query_logs(limit=limit)

    # ============ STATISTICS ============

    def get_stats(self, session_id: Optional[str] = None) -> Dict:
        """
        Get query log statistics.

        Args:
            session_id: Optional filter by session

        Returns:
            Statistics dictionary
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            stats = {
                'total_queries': 0,
                'successful_queries': 0,
                'failed_queries': 0,
                'avg_response_time_ms': 0,
                'total_tokens_used': 0
            }

            # Build base query
            where_clause = ""
            params = []
            if session_id:
                where_clause = "WHERE session_id = ?"
                params = [session_id]

            # Total queries
            cursor.execute(f"SELECT COUNT(*) as count FROM query_logs {where_clause}", params)
            stats['total_queries'] = cursor.fetchone()['count']

            # Successful queries
            cursor.execute(f"SELECT COUNT(*) as count FROM query_logs {where_clause} {'AND' if where_clause else 'WHERE'} status = 'success'", params)
            stats['successful_queries'] = cursor.fetchone()['count']

            # Failed queries
            cursor.execute(f"SELECT COUNT(*) as count FROM query_logs {where_clause} {'AND' if where_clause else 'WHERE'} status != 'success'", params)
            stats['failed_queries'] = cursor.fetchone()['count']

            # Average response time
            cursor.execute(f"""
                SELECT AVG(response_time_ms) as avg_time
                FROM query_logs
                {where_clause}
                {'AND' if where_clause else 'WHERE'} response_time_ms IS NOT NULL
            """, params)
            result = cursor.fetchone()
            if result['avg_time']:
                stats['avg_response_time_ms'] = int(result['avg_time'])

            # Total tokens
            cursor.execute(f"""
                SELECT SUM(tokens_used) as total_tokens
                FROM query_logs
                {where_clause}
                {'AND' if where_clause else 'WHERE'} tokens_used IS NOT NULL
            """, params)
            result = cursor.fetchone()
            if result['total_tokens']:
                stats['total_tokens_used'] = result['total_tokens']

            return stats

        finally:
            conn.close()

    # ============ SEARCH OPERATIONS ============

    def search_queries(
        self,
        search_term: str,
        limit: int = 50
    ) -> List[Dict]:
        """
        Search queries by text.

        Args:
            search_term: Search term (searches in query and answer)
            limit: Maximum results

        Returns:
            List of matching query logs
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT * FROM query_logs
                WHERE query LIKE ? OR answer LIKE ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (f'%{search_term}%', f'%{search_term}%', limit))

            rows = cursor.fetchall()

            logs = []
            for row in rows:
                log = dict(row)
                # Parse JSON fields
                if log['user_profile']:
                    log['user_profile'] = json.loads(log['user_profile'])
                if log['visas_context']:
                    log['visas_context'] = json.loads(log['visas_context'])
                if log['general_context']:
                    log['general_context'] = json.loads(log['general_context'])
                logs.append(log)

            return logs

        finally:
            conn.close()

    # ============ DELETE OPERATIONS ============

    def delete_query_log(self, query_id: int) -> bool:
        """
        Delete a specific query log.

        Args:
            query_id: Query log ID

        Returns:
            True if deleted
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("DELETE FROM query_logs WHERE id = ?", (query_id,))
            conn.commit()
            deleted = cursor.rowcount > 0

            if deleted:
                logger.info(f"Deleted query log #{query_id}")

            return deleted

        finally:
            conn.close()

    def delete_old_logs(self, days: int = 30) -> int:
        """
        Delete query logs older than specified days.

        Args:
            days: Delete logs older than this many days

        Returns:
            Number of logs deleted
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                DELETE FROM query_logs
                WHERE created_at < datetime('now', '-' || ? || ' days')
            """, (days,))

            conn.commit()
            deleted = cursor.rowcount

            logger.info(f"Deleted {deleted} query logs older than {days} days")
            return deleted

        finally:
            conn.close()

    def clear_all_logs(self) -> int:
        """
        Delete ALL query logs.

        Returns:
            Number of logs deleted
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT COUNT(*) as count FROM query_logs")
            count = cursor.fetchone()['count']

            cursor.execute("DELETE FROM query_logs")
            conn.commit()

            logger.info(f"Cleared all {count} query logs")
            return count

        finally:
            conn.close()
