"""
API Key Authentication for Data API
"""

import hashlib
import secrets
from typing import Optional
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader
from shared.database import Database

# API Key header
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def hash_api_key(api_key: str) -> str:
    """Hash an API key for storage"""
    return hashlib.sha256(api_key.encode()).hexdigest()


def generate_api_key() -> str:
    """Generate a new API key"""
    return f"dp_{secrets.token_urlsafe(32)}"


def verify_api_key(api_key: str = Security(api_key_header)) -> dict:
    """
    Verify API key and return key info.
    Raises HTTPException if invalid.
    """
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required. Provide X-API-Key header.",
            headers={"WWW-Authenticate": "ApiKey"}
        )

    db = Database()
    key_hash = hash_api_key(api_key)
    key_info = db.get_api_key(key_hash)

    if not key_info:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"}
        )

    # Update last used
    db.update_api_key_last_used(key_hash)

    return key_info


def check_permission(key_info: dict, permission: str) -> bool:
    """Check if API key has a specific permission"""
    permissions = key_info.get('permissions', {})

    # If no permissions defined, allow all (for backward compatibility)
    if not permissions:
        return True

    return permissions.get(permission, False) or permissions.get('all', False)


def require_permission(permission: str):
    """Decorator-style dependency that requires a specific permission"""
    def checker(key_info: dict = Security(verify_api_key)) -> dict:
        if not check_permission(key_info, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {permission} required"
            )
        return key_info
    return checker


class APIKeyManager:
    """Manage API keys"""

    def __init__(self):
        self.db = Database()

    def create_key(self, name: str, permissions: dict = None,
                   rate_limit: int = 1000) -> tuple[str, int]:
        """
        Create a new API key.
        Returns (api_key, key_id).
        """
        api_key = generate_api_key()
        key_hash = hash_api_key(api_key)

        key_id = self.db.create_api_key(
            key_hash=key_hash,
            name=name,
            permissions=permissions,
            rate_limit=rate_limit
        )

        return api_key, key_id

    def revoke_key(self, key_hash: str) -> bool:
        """Revoke an API key"""
        with self.db.get_connection() as conn:
            from sqlalchemy import text
            result = conn.execute(text("""
                UPDATE api_keys SET is_active = FALSE WHERE key_hash = :key_hash
            """), {'key_hash': key_hash})
            return result.rowcount > 0

    def list_keys(self) -> list:
        """List all API keys (without the actual key)"""
        with self.db.get_connection() as conn:
            from sqlalchemy import text
            result = conn.execute(text("""
                SELECT id, name, permissions, rate_limit, is_active, created_at, last_used
                FROM api_keys ORDER BY created_at DESC
            """))
            return [dict(row._mapping) for row in result.fetchall()]
