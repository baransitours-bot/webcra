"""
Chat Repository - Database Layer for Chat History
Manages chat sessions and messages with database persistence
"""

import sqlite3
import json
import uuid
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from shared.logger import setup_logger

logger = setup_logger('chat_repository')


class ChatRepository:
    """
    Repository for managing chat sessions and messages in database.

    Chat Sessions:
    - Create and manage conversation sessions
    - Session-specific configuration
    - Resume conversations

    Chat Messages:
    - Store all messages (user + assistant)
    - Link to query logs for full context
    - Track token usage per message
    """

    def __init__(self, db_path: str = "data/immigration.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # ============ SESSION OPERATIONS ============

    def create_session(
        self,
        title: Optional[str] = None,
        user_profile: Optional[Dict] = None,
        config: Optional[Dict] = None
    ) -> str:
        """
        Create a new chat session.

        Args:
            title: Optional session title (auto-generated if None)
            user_profile: Optional user profile for this session
            config: Optional session-specific config (LLM model, temp, etc.)

        Returns:
            Session ID (UUID)
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Generate UUID for session
            session_id = str(uuid.uuid4())

            # Auto-generate title if not provided
            if not title:
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
                title = f"Conversation - {timestamp}"

            cursor.execute("""
                INSERT INTO chat_sessions (
                    id, title, user_profile, config, is_active, message_count
                )
                VALUES (?, ?, ?, ?, 1, 0)
            """, (
                session_id,
                title,
                json.dumps(user_profile) if user_profile else None,
                json.dumps(config) if config else None
            ))

            conn.commit()
            logger.info(f"Created chat session: {session_id} - {title}")
            return session_id

        finally:
            conn.close()

    def get_session(self, session_id: str) -> Optional[Dict]:
        """
        Get session by ID.

        Args:
            session_id: Session UUID

        Returns:
            Session dict or None if not found
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT * FROM chat_sessions WHERE id = ?
            """, (session_id,))

            row = cursor.fetchone()
            if not row:
                return None

            session = dict(row)
            # Parse JSON fields
            if session['user_profile']:
                session['user_profile'] = json.loads(session['user_profile'])
            if session['config']:
                session['config'] = json.loads(session['config'])

            return session

        finally:
            conn.close()

    def get_active_sessions(self, limit: int = 50) -> List[Dict]:
        """
        Get all active sessions.

        Args:
            limit: Maximum sessions to return

        Returns:
            List of session dicts
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT * FROM chat_sessions
                WHERE is_active = 1
                ORDER BY updated_at DESC
                LIMIT ?
            """, (limit,))

            rows = cursor.fetchall()
            sessions = []

            for row in rows:
                session = dict(row)
                # Parse JSON fields
                if session['user_profile']:
                    session['user_profile'] = json.loads(session['user_profile'])
                if session['config']:
                    session['config'] = json.loads(session['config'])
                sessions.append(session)

            return sessions

        finally:
            conn.close()

    def update_session(
        self,
        session_id: str,
        title: Optional[str] = None,
        config: Optional[Dict] = None,
        is_active: Optional[bool] = None
    ) -> bool:
        """
        Update session metadata.

        Args:
            session_id: Session UUID
            title: New title
            config: New configuration
            is_active: Active status

        Returns:
            True if updated
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            updates = []
            params = []

            if title is not None:
                updates.append("title = ?")
                params.append(title)

            if config is not None:
                updates.append("config = ?")
                params.append(json.dumps(config))

            if is_active is not None:
                updates.append("is_active = ?")
                params.append(1 if is_active else 0)

            if not updates:
                return False

            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(session_id)

            query = f"UPDATE chat_sessions SET {', '.join(updates)} WHERE id = ?"
            cursor.execute(query, params)

            conn.commit()
            updated = cursor.rowcount > 0

            if updated:
                logger.info(f"Updated session: {session_id}")

            return updated

        finally:
            conn.close()

    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session (cascades to messages).

        Args:
            session_id: Session UUID

        Returns:
            True if deleted
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
            conn.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info(f"Deleted session: {session_id}")

            return deleted

        finally:
            conn.close()

    # ============ MESSAGE OPERATIONS ============

    def save_message(
        self,
        session_id: str,
        role: str,
        content: str,
        context_visas: Optional[List[Dict]] = None,
        context_general: Optional[List[Dict]] = None,
        query_log_id: Optional[int] = None,
        tokens: Optional[int] = None,
        model_used: Optional[str] = None
    ) -> int:
        """
        Save a message to a session.

        Args:
            session_id: Session UUID
            role: 'user' or 'assistant'
            content: Message text
            context_visas: Visas used for this response (assistant only)
            context_general: General content used (assistant only)
            query_log_id: Link to query_logs table
            tokens: Token count
            model_used: LLM model that generated this

        Returns:
            Message ID
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO chat_messages (
                    session_id, role, content, context_visas, context_general,
                    query_log_id, tokens, model_used
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                role,
                content,
                json.dumps(context_visas) if context_visas else None,
                json.dumps(context_general) if context_general else None,
                query_log_id,
                tokens,
                model_used
            ))

            # Update session's message count and last_message_at
            cursor.execute("""
                UPDATE chat_sessions
                SET message_count = message_count + 1,
                    last_message_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (session_id,))

            conn.commit()
            message_id = cursor.lastrowid

            logger.debug(f"Saved message #{message_id} to session {session_id}")
            return message_id

        finally:
            conn.close()

    def get_session_messages(
        self,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[Dict]:
        """
        Get all messages for a session.

        Args:
            session_id: Session UUID
            limit: Optional limit (gets latest N messages)

        Returns:
            List of message dicts
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            if limit:
                cursor.execute("""
                    SELECT * FROM chat_messages
                    WHERE session_id = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (session_id, limit))
            else:
                cursor.execute("""
                    SELECT * FROM chat_messages
                    WHERE session_id = ?
                    ORDER BY created_at ASC
                """, (session_id,))

            rows = cursor.fetchall()
            messages = []

            for row in rows:
                message = dict(row)
                # Parse JSON fields
                if message['context_visas']:
                    message['context_visas'] = json.loads(message['context_visas'])
                if message['context_general']:
                    message['context_general'] = json.loads(message['context_general'])
                messages.append(message)

            # Reverse if we used limit (to get chronological order)
            if limit:
                messages.reverse()

            return messages

        finally:
            conn.close()

    def get_message(self, message_id: int) -> Optional[Dict]:
        """
        Get a specific message.

        Args:
            message_id: Message ID

        Returns:
            Message dict or None
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT * FROM chat_messages WHERE id = ?
            """, (message_id,))

            row = cursor.fetchone()
            if not row:
                return None

            message = dict(row)
            # Parse JSON fields
            if message['context_visas']:
                message['context_visas'] = json.loads(message['context_visas'])
            if message['context_general']:
                message['context_general'] = json.loads(message['context_general'])

            return message

        finally:
            conn.close()

    # ============ STATISTICS ============

    def get_stats(self) -> Dict:
        """
        Get chat statistics.

        Returns:
            Statistics dict
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            stats = {}

            # Total sessions
            cursor.execute("SELECT COUNT(*) as count FROM chat_sessions")
            stats['total_sessions'] = cursor.fetchone()['count']

            # Active sessions
            cursor.execute("SELECT COUNT(*) as count FROM chat_sessions WHERE is_active = 1")
            stats['active_sessions'] = cursor.fetchone()['count']

            # Total messages
            cursor.execute("SELECT COUNT(*) as count FROM chat_messages")
            stats['total_messages'] = cursor.fetchone()['count']

            # Average messages per session
            cursor.execute("""
                SELECT AVG(message_count) as avg_count
                FROM chat_sessions
                WHERE message_count > 0
            """)
            result = cursor.fetchone()
            stats['avg_messages_per_session'] = int(result['avg_count']) if result['avg_count'] else 0

            return stats

        finally:
            conn.close()

    # ============ SEARCH & CLEANUP ============

    def search_sessions(self, search_term: str, limit: int = 50) -> List[Dict]:
        """
        Search sessions by title or content.

        Args:
            search_term: Search term
            limit: Max results

        Returns:
            List of matching sessions
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT DISTINCT s.*
                FROM chat_sessions s
                LEFT JOIN chat_messages m ON s.id = m.session_id
                WHERE s.title LIKE ? OR m.content LIKE ?
                ORDER BY s.updated_at DESC
                LIMIT ?
            """, (f'%{search_term}%', f'%{search_term}%', limit))

            rows = cursor.fetchall()
            sessions = []

            for row in rows:
                session = dict(row)
                if session['user_profile']:
                    session['user_profile'] = json.loads(session['user_profile'])
                if session['config']:
                    session['config'] = json.loads(session['config'])
                sessions.append(session)

            return sessions

        finally:
            conn.close()

    def delete_old_sessions(self, days: int = 90) -> int:
        """
        Delete sessions older than specified days.

        Args:
            days: Delete sessions older than this

        Returns:
            Number of sessions deleted
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                DELETE FROM chat_sessions
                WHERE updated_at < datetime('now', '-' || ? || ' days')
            """, (days,))

            conn.commit()
            deleted = cursor.rowcount

            logger.info(f"Deleted {deleted} sessions older than {days} days")
            return deleted

        finally:
            conn.close()

    def clear_all_sessions(self) -> int:
        """
        Delete ALL chat sessions and messages.

        Returns:
            Number of sessions deleted
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT COUNT(*) as count FROM chat_sessions")
            count = cursor.fetchone()['count']

            cursor.execute("DELETE FROM chat_sessions")
            conn.commit()

            logger.info(f"Cleared all {count} chat sessions")
            return count

        finally:
            conn.close()
