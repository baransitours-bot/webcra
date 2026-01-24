"""
Sync and Export Endpoints - For data synchronization with external systems
"""

from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from shared.database import Database
from services.data_api.auth import verify_api_key

router = APIRouter(prefix="/data", tags=["Sync & Export"])


class ExportResponse(BaseModel):
    """Export response model"""
    exported_at: str
    tables: dict


@router.get("/changes")
async def get_changes(
    since: str = Query(..., description="ISO datetime to get changes since (e.g., 2024-01-01T00:00:00)"),
    tables: Optional[str] = Query("visas,general_content", description="Comma-separated tables to check"),
    key_info: dict = Depends(verify_api_key)
):
    """
    Get data changes since a specific datetime (delta sync).

    - **since**: ISO datetime string (e.g., 2024-01-01T00:00:00)
    - **tables**: Comma-separated list of tables to check (default: visas,general_content)

    Returns created, updated items since the specified time.
    """
    try:
        since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid datetime format. Use ISO format.")

    db = Database()
    table_list = [t.strip() for t in tables.split(',')]
    changes = {}

    with db.get_connection() as conn:
        from sqlalchemy import text

        if 'visas' in table_list:
            result = conn.execute(text("""
                SELECT * FROM visas
                WHERE is_latest = TRUE AND (created_at >= :since OR updated_at >= :since)
                ORDER BY updated_at DESC
            """), {'since': since_dt})
            rows = [dict(row._mapping) for row in result.fetchall()]

            # Parse JSON fields
            import json
            for row in rows:
                for field in ['requirements', 'fees', 'documents_required',
                              'timeline_stages', 'cost_breakdown', 'source_urls']:
                    if row.get(field) and isinstance(row[field], str):
                        row[field] = json.loads(row[field])

            changes['visas'] = {
                'count': len(rows),
                'items': rows
            }

        if 'general_content' in table_list:
            result = conn.execute(text("""
                SELECT * FROM general_content
                WHERE is_latest = TRUE AND (created_at >= :since OR updated_at >= :since)
                ORDER BY updated_at DESC
            """), {'since': since_dt})
            rows = [dict(row._mapping) for row in result.fetchall()]

            # Parse JSON fields
            import json
            for row in rows:
                for field in ['key_points', 'application_links', 'metadata']:
                    if row.get(field) and isinstance(row[field], str):
                        row[field] = json.loads(row[field])

            changes['general_content'] = {
                'count': len(rows),
                'items': rows
            }

        if 'countries' in table_list:
            result = conn.execute(text("""
                SELECT * FROM countries WHERE created_at >= :since
            """), {'since': since_dt})
            changes['countries'] = {
                'count': result.rowcount,
                'items': [dict(row._mapping) for row in result.fetchall()]
            }

        if 'categories' in table_list:
            result = conn.execute(text("""
                SELECT * FROM categories WHERE created_at >= :since
            """), {'since': since_dt})
            changes['categories'] = {
                'count': result.rowcount,
                'items': [dict(row._mapping) for row in result.fetchall()]
            }

    return {
        "since": since,
        "checked_at": datetime.utcnow().isoformat(),
        "changes": changes
    }


@router.get("/export")
async def export_data(
    tables: str = Query("visas,general_content,countries,categories",
                        description="Comma-separated tables to export"),
    country: Optional[str] = Query(None, description="Filter by country"),
    key_info: dict = Depends(verify_api_key)
):
    """
    Export all data (full sync).

    - **tables**: Comma-separated list of tables to export
    - **country**: Optional country filter

    Returns all current data for the specified tables.
    """
    db = Database()
    table_list = [t.strip() for t in tables.split(',')]
    export_data = {}

    with db.get_connection() as conn:
        from sqlalchemy import text
        import json

        if 'visas' in table_list:
            if country:
                result = conn.execute(text("""
                    SELECT * FROM visas WHERE is_latest = TRUE AND country = :country
                """), {'country': country})
            else:
                result = conn.execute(text("""
                    SELECT * FROM visas WHERE is_latest = TRUE
                """))

            rows = [dict(row._mapping) for row in result.fetchall()]
            for row in rows:
                for field in ['requirements', 'fees', 'documents_required',
                              'timeline_stages', 'cost_breakdown', 'source_urls']:
                    if row.get(field) and isinstance(row[field], str):
                        row[field] = json.loads(row[field])

            export_data['visas'] = rows

        if 'general_content' in table_list:
            if country:
                result = conn.execute(text("""
                    SELECT * FROM general_content WHERE is_latest = TRUE AND country = :country
                """), {'country': country})
            else:
                result = conn.execute(text("""
                    SELECT * FROM general_content WHERE is_latest = TRUE
                """))

            rows = [dict(row._mapping) for row in result.fetchall()]
            for row in rows:
                for field in ['key_points', 'application_links', 'metadata']:
                    if row.get(field) and isinstance(row[field], str):
                        row[field] = json.loads(row[field])

            export_data['general_content'] = rows

        if 'countries' in table_list:
            result = conn.execute(text("SELECT * FROM countries ORDER BY name"))
            export_data['countries'] = [dict(row._mapping) for row in result.fetchall()]

        if 'categories' in table_list:
            result = conn.execute(text("SELECT * FROM categories ORDER BY name"))
            export_data['categories'] = [dict(row._mapping) for row in result.fetchall()]

        if 'document_types' in table_list:
            result = conn.execute(text("SELECT * FROM document_types ORDER BY name"))
            export_data['document_types'] = [dict(row._mapping) for row in result.fetchall()]

    return {
        "exported_at": datetime.utcnow().isoformat(),
        "filter": {"country": country} if country else None,
        "tables": {k: {"count": len(v), "data": v} for k, v in export_data.items()}
    }


@router.get("/schema/{table_name}")
async def get_table_schema(
    table_name: str,
    key_info: dict = Depends(verify_api_key)
):
    """
    Get schema information for a table.

    - **table_name**: Name of the table (visas, general_content, countries, categories)
    """
    schemas = {
        "visas": {
            "table": "visas",
            "description": "Visa programs and requirements",
            "fields": {
                "id": {"type": "integer", "description": "Unique identifier"},
                "visa_type": {"type": "string", "description": "Visa name/type"},
                "country": {"type": "string", "description": "Country code"},
                "category": {"type": "string", "description": "Visa category", "enum": ["work", "study", "family", "tourist", "business"]},
                "requirements": {"type": "object", "description": "Eligibility requirements"},
                "fees": {"type": "object", "description": "Fee structure"},
                "processing_time": {"type": "string", "description": "Processing time"},
                "documents_required": {"type": "array", "description": "Required documents"},
                "source_urls": {"type": "array", "description": "Source URLs"},
                "version": {"type": "integer", "description": "Data version"},
                "created_at": {"type": "datetime", "description": "Creation timestamp"},
                "updated_at": {"type": "datetime", "description": "Last update timestamp"}
            }
        },
        "general_content": {
            "table": "general_content",
            "description": "General immigration content (guides, FAQs, etc.)",
            "fields": {
                "id": {"type": "integer", "description": "Unique identifier"},
                "country": {"type": "string", "description": "Country code"},
                "title": {"type": "string", "description": "Content title"},
                "content_type": {"type": "string", "description": "Type of content", "enum": ["guide", "faq", "process", "requirements", "timeline", "overview"]},
                "summary": {"type": "string", "description": "Brief summary"},
                "key_points": {"type": "array", "description": "Key takeaways"},
                "content": {"type": "string", "description": "Full content"},
                "source_url": {"type": "string", "description": "Source URL"},
                "version": {"type": "integer", "description": "Data version"},
                "created_at": {"type": "datetime", "description": "Creation timestamp"}
            }
        },
        "countries": {
            "table": "countries",
            "description": "Available countries",
            "fields": {
                "code": {"type": "string", "description": "Country code (ISO 3166-1 alpha-2)"},
                "name": {"type": "string", "description": "Country name"},
                "active": {"type": "boolean", "description": "Whether country is active"}
            }
        },
        "categories": {
            "table": "categories",
            "description": "Visa categories",
            "fields": {
                "code": {"type": "string", "description": "Category code"},
                "name": {"type": "string", "description": "Category name"},
                "description": {"type": "string", "description": "Category description"}
            }
        }
    }

    if table_name not in schemas:
        raise HTTPException(status_code=404, detail=f"Schema not found for table: {table_name}")

    return schemas[table_name]
