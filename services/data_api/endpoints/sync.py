"""
Sync and Export Endpoints - For data synchronization with external systems

Updated to use the new classified_data table instead of legacy tables.
"""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel
import json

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
    types: Optional[str] = Query("visa,general_content", description="Comma-separated classification types"),
    key_info: dict = Depends(verify_api_key)
):
    """
    Get data changes since a specific datetime (delta sync).

    - **since**: ISO datetime string (e.g., 2024-01-01T00:00:00)
    - **types**: Comma-separated classification types (default: visa,general_content)

    Returns created, updated items since the specified time.
    """
    try:
        since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid datetime format. Use ISO format.")

    db = Database()
    type_list = [t.strip() for t in types.split(',')]
    changes = {}

    with db.get_connection() as conn:
        from sqlalchemy import text

        for classification_type in type_list:
            result = conn.execute(text("""
                SELECT * FROM classified_data
                WHERE classification_type = :type
                AND is_latest = TRUE
                AND (created_at >= :since OR updated_at >= :since)
                ORDER BY updated_at DESC
            """), {'type': classification_type, 'since': since_dt})

            rows = [dict(row._mapping) for row in result.fetchall()]

            # Parse JSON fields
            for row in rows:
                if row.get('data') and isinstance(row['data'], str):
                    row['data'] = json.loads(row['data'])
                if row.get('validation_errors') and isinstance(row['validation_errors'], str):
                    row['validation_errors'] = json.loads(row['validation_errors'])

            changes[classification_type] = {
                'count': len(rows),
                'items': rows
            }

        # Also check reference tables
        if 'countries' in type_list:
            result = conn.execute(text("""
                SELECT * FROM countries WHERE created_at >= :since
            """), {'since': since_dt})
            rows = result.fetchall()
            changes['countries'] = {
                'count': len(rows),
                'items': [dict(row._mapping) for row in rows]
            }

        if 'categories' in type_list:
            result = conn.execute(text("""
                SELECT * FROM categories WHERE created_at >= :since
            """), {'since': since_dt})
            rows = result.fetchall()
            changes['categories'] = {
                'count': len(rows),
                'items': [dict(row._mapping) for row in rows]
            }

    return {
        "since": since,
        "checked_at": datetime.utcnow().isoformat(),
        "changes": changes
    }


@router.get("/export")
async def export_data(
    types: str = Query("visa,general_content", description="Comma-separated classification types"),
    include_reference: bool = Query(True, description="Include countries and categories"),
    country: Optional[str] = Query(None, description="Filter by country"),
    key_info: dict = Depends(verify_api_key)
):
    """
    Export all data (full sync).

    - **types**: Comma-separated classification types to export
    - **include_reference**: Include countries and categories tables
    - **country**: Optional country filter

    Returns all current data for the specified types.
    """
    db = Database()
    type_list = [t.strip() for t in types.split(',')]
    export_result = {}

    with db.get_connection() as conn:
        from sqlalchemy import text

        for classification_type in type_list:
            if country:
                result = conn.execute(text("""
                    SELECT * FROM classified_data
                    WHERE classification_type = :type
                    AND is_latest = TRUE
                    AND country = :country
                    ORDER BY title
                """), {'type': classification_type, 'country': country})
            else:
                result = conn.execute(text("""
                    SELECT * FROM classified_data
                    WHERE classification_type = :type
                    AND is_latest = TRUE
                    ORDER BY title
                """), {'type': classification_type})

            rows = [dict(row._mapping) for row in result.fetchall()]

            # Parse JSON fields
            for row in rows:
                if row.get('data') and isinstance(row['data'], str):
                    row['data'] = json.loads(row['data'])
                if row.get('validation_errors') and isinstance(row['validation_errors'], str):
                    row['validation_errors'] = json.loads(row['validation_errors'])

            export_result[classification_type] = rows

        if include_reference:
            result = conn.execute(text("SELECT * FROM countries ORDER BY name"))
            export_result['countries'] = [dict(row._mapping) for row in result.fetchall()]

            result = conn.execute(text("SELECT * FROM categories ORDER BY name"))
            export_result['categories'] = [dict(row._mapping) for row in result.fetchall()]

            result = conn.execute(text("SELECT * FROM document_types ORDER BY name"))
            export_result['document_types'] = [dict(row._mapping) for row in result.fetchall()]

    return {
        "exported_at": datetime.utcnow().isoformat(),
        "filter": {"country": country} if country else None,
        "tables": {k: {"count": len(v), "data": v} for k, v in export_result.items()}
    }


@router.get("/schema/{type_name}")
async def get_type_schema(
    type_name: str,
    key_info: dict = Depends(verify_api_key)
):
    """
    Get schema information for a classification type.

    - **type_name**: Classification type (visa, general_content, or reference tables)
    """
    # Reference table schemas (static)
    reference_schemas = {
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

    if type_name in reference_schemas:
        return reference_schemas[type_name]

    # For classification types, get schema from database
    db = Database()
    with db.get_connection() as conn:
        from sqlalchemy import text

        # Get the default template for this type
        result = conn.execute(text("""
            SELECT t.type_id, t.type_name, t.description as type_description,
                   s.template_id, s.template_name, s.schema_definition, s.description as template_description
            FROM classification_types t
            LEFT JOIN classification_schema_templates s
                ON s.template_id = t.default_template_id
            WHERE t.type_id = :type_id
        """), {'type_id': type_name})

        row = result.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Schema not found for type: {type_name}")

        row_dict = dict(row._mapping)
        schema_def = row_dict.get('schema_definition')
        if schema_def and isinstance(schema_def, str):
            schema_def = json.loads(schema_def)

        return {
            "type": row_dict['type_id'],
            "type_name": row_dict['type_name'],
            "description": row_dict['type_description'],
            "template": {
                "template_id": row_dict['template_id'],
                "template_name": row_dict['template_name'],
                "description": row_dict['template_description']
            },
            "fields": schema_def or {}
        }
