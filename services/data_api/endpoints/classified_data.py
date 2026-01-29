"""
Classified Data API Endpoints

Provides access to the unified classified_data table with flexible filtering.
Supports the new dynamic classification system.
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
import json

from services.data_api.auth import verify_api_key

router = APIRouter(prefix="/classified-data", tags=["Classified Data"])


# ============ RESPONSE MODELS ============

class ClassifiedDataItem(BaseModel):
    """Single classified data item"""
    id: int
    classification_type: str
    schema_template_id: str
    data: Dict[str, Any]
    title: str
    country: str
    bucket_id: Optional[str] = None
    source_page_id: Optional[int] = None
    version: int
    is_latest: bool
    validation_status: str
    created_at: Optional[str] = None


class ClassifiedDataResponse(BaseModel):
    """Response for classified data queries"""
    classification_type: Optional[str] = None
    schema_template_id: Optional[str] = None
    count: int
    data: List[ClassifiedDataItem]


class ClassificationTypeResponse(BaseModel):
    """Classification type info"""
    type_id: str
    type_name: str
    default_template_id: Optional[str] = None
    description: str
    icon: str
    color: str
    is_active: bool
    is_system: bool


class SchemaTemplateResponse(BaseModel):
    """Schema template info"""
    template_id: str
    template_name: str
    version: str
    classification_type: str
    schema_definition: Dict[str, Any]
    description: str
    is_active: bool


# ============ ENDPOINTS ============

@router.get("", response_model=ClassifiedDataResponse)
async def get_classified_data(
    type: Optional[str] = Query(None, description="Classification type (e.g., 'visa', 'general_content')"),
    bucket_id: Optional[str] = Query(None, description="Filter by classification bucket"),
    country: Optional[str] = Query(None, description="Filter by country code"),
    schema_template: Optional[str] = Query(None, description="Filter by schema template"),
    fields: Optional[str] = Query(None, description="Comma-separated list of fields to return from data JSON"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    key_info: dict = Depends(verify_api_key)
):
    """
    Get classified data with flexible filtering.
    
    The data is returned from the unified classified_data table which stores
    all extracted information regardless of type (visa, general_content, custom types).
    
    Each item's `data` field contains JSON matching the schema template used.
    
    **Examples:**
    - Get all visa data: `?type=visa`
    - Get visa data for Australia: `?type=visa&country=AU`
    - Get data from a specific bucket: `?bucket_id=abc-123`
    - Limit fields returned: `?type=visa&fields=visa_type,country,fees`
    """
    try:
        from shared.database import Database
        db = Database()
        
        rows = db.get_classified_data(
            classification_type=type,
            schema_template_id=schema_template,
            bucket_id=bucket_id,
            country=country,
            limit=limit,
            offset=offset
        )
        
        # Parse field selection
        selected_fields = None
        if fields:
            selected_fields = [f.strip() for f in fields.split(',')]
        
        # Convert to response format
        items = []
        for row in rows:
            item_data = row.get('data', {})
            
            # Filter fields if specified
            if selected_fields:
                item_data = {k: v for k, v in item_data.items() if k in selected_fields}
            
            items.append(ClassifiedDataItem(
                id=row.get('id'),
                classification_type=row.get('classification_type', ''),
                schema_template_id=row.get('schema_template_id', ''),
                data=item_data,
                title=row.get('title', ''),
                country=row.get('country', ''),
                bucket_id=row.get('bucket_id'),
                source_page_id=row.get('source_page_id'),
                version=row.get('version', 1),
                is_latest=row.get('is_latest', True),
                validation_status=row.get('validation_status', 'pending'),
                created_at=str(row.get('created_at')) if row.get('created_at') else None
            ))
        
        # Determine schema template from first item if not specified
        inferred_template = None
        if items and not schema_template:
            inferred_template = items[0].schema_template_id
        
        return ClassifiedDataResponse(
            classification_type=type,
            schema_template_id=schema_template or inferred_template,
            count=len(items),
            data=items
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching classified data: {str(e)}")


@router.get("/{item_id}")
async def get_classified_data_item(
    item_id: int,
    key_info: dict = Depends(verify_api_key)
):
    """
    Get a single classified data item by ID.
    
    Returns the full item including all data fields.
    """
    try:
        from shared.database import Database
        from sqlalchemy import text
        
        db = Database()
        
        with db.get_connection() as conn:
            result = conn.execute(text("""
                SELECT * FROM classified_data WHERE id = :id
            """), {'id': item_id})
            
            row = result.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
            
            row_dict = dict(row._mapping)
            
            # Parse JSON fields
            if row_dict.get('data') and isinstance(row_dict['data'], str):
                row_dict['data'] = json.loads(row_dict['data'])
            if row_dict.get('validation_errors') and isinstance(row_dict['validation_errors'], str):
                row_dict['validation_errors'] = json.loads(row_dict['validation_errors'])
            
            return row_dict
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching item: {str(e)}")


@router.get("/types", response_model=List[ClassificationTypeResponse])
async def get_classification_types(
    active_only: bool = Query(True, description="Only return active types"),
    key_info: dict = Depends(verify_api_key)
):
    """
    Get all available classification types.
    
    Types define categories of data that can be extracted.
    System types (visa, general_content) are always available.
    """
    try:
        from services.classification_types.manager import ClassificationTypeManager
        
        manager = ClassificationTypeManager()
        types = manager.get_all_types(active_only=active_only)
        
        return [
            ClassificationTypeResponse(
                type_id=t.type_id,
                type_name=t.type_name,
                default_template_id=t.default_template_id,
                description=t.description or '',
                icon=t.icon or '📄',
                color=t.color or '#808080',
                is_active=t.is_active,
                is_system=t.is_system
            )
            for t in types
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching types: {str(e)}")


@router.get("/types/{type_id}")
async def get_classification_type(
    type_id: str,
    key_info: dict = Depends(verify_api_key)
):
    """
    Get details for a specific classification type.
    
    Includes statistics about data extracted with this type.
    """
    try:
        from services.classification_types.manager import ClassificationTypeManager
        
        manager = ClassificationTypeManager()
        type_obj = manager.get_type(type_id)
        
        if not type_obj:
            raise HTTPException(status_code=404, detail=f"Type '{type_id}' not found")
        
        stats = manager.get_type_stats(type_id)
        
        return {
            **type_obj.to_dict(),
            'stats': stats
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching type: {str(e)}")


@router.get("/templates", response_model=List[SchemaTemplateResponse])
async def get_schema_templates(
    type: Optional[str] = Query(None, description="Filter by classification type"),
    active_only: bool = Query(True, description="Only return active templates"),
    key_info: dict = Depends(verify_api_key)
):
    """
    Get schema templates.
    
    Templates define the structure of data to extract (fields, types, requirements).
    """
    try:
        from services.schema_templates.manager import SchemaTemplateManager
        
        manager = SchemaTemplateManager()
        
        if type:
            templates = manager.get_templates_by_type(type, active_only=active_only)
        else:
            templates = manager.get_all_templates(active_only=active_only)
        
        return [
            SchemaTemplateResponse(
                template_id=t.template_id,
                template_name=t.template_name,
                version=t.version,
                classification_type=t.classification_type,
                schema_definition=t.schema_definition,
                description=t.description or '',
                is_active=t.is_active
            )
            for t in templates
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching templates: {str(e)}")


@router.get("/templates/{template_id}")
async def get_schema_template(
    template_id: str,
    key_info: dict = Depends(verify_api_key)
):
    """
    Get a specific schema template.
    
    Includes usage statistics.
    """
    try:
        from services.schema_templates.manager import SchemaTemplateManager
        
        manager = SchemaTemplateManager()
        template = manager.get_template(template_id)
        
        if not template:
            raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")
        
        stats = manager.get_template_stats(template_id)
        
        return {
            **template.to_dict(),
            'stats': stats
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching template: {str(e)}")


@router.get("/buckets")
async def get_classification_buckets(
    type: Optional[str] = Query(None, description="Filter by classification type"),
    status: Optional[str] = Query(None, description="Filter by status (pending, running, completed, failed)"),
    limit: int = Query(50, ge=1, le=100),
    key_info: dict = Depends(verify_api_key)
):
    """
    Get classification buckets (classification runs).
    
    Each bucket represents a single classification operation.
    """
    try:
        from shared.database import Database
        
        db = Database()
        buckets = db.get_classification_buckets(
            classification_type=type,
            status=status,
            limit=limit
        )
        
        return {
            "count": len(buckets),
            "buckets": buckets
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching buckets: {str(e)}")


@router.get("/stats")
async def get_classification_stats(
    key_info: dict = Depends(verify_api_key)
):
    """
    Get statistics for the flexible classification system.
    
    Includes counts by type, template, and validation status.
    """
    try:
        from shared.database import Database
        
        db = Database()
        stats = db.get_flexible_stats()
        
        return stats
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching stats: {str(e)}")


# ============ SEARCH ============

class SearchRequest(BaseModel):
    """Search request body"""
    query: str
    type: Optional[str] = None
    filters: Optional[Dict[str, Any]] = None
    fields: Optional[List[str]] = None
    limit: int = 20


@router.post("/search")
async def search_classified_data(
    request: SearchRequest,
    key_info: dict = Depends(verify_api_key)
):
    """
    Search classified data by keyword.
    
    Searches the title field and the JSON data field.
    
    **Request body:**
    - `query`: Search term
    - `type`: Filter by classification type
    - `filters`: Additional filters (country, bucket_id)
    - `fields`: Fields to return from data JSON
    - `limit`: Max results
    """
    try:
        from shared.database import Database
        from sqlalchemy import text
        
        db = Database()
        
        # Build query
        query = """
            SELECT * FROM classified_data 
            WHERE is_latest = TRUE
            AND (
                title LIKE :search_term
                OR JSON_SEARCH(data, 'one', :search_term) IS NOT NULL
            )
        """
        params = {'search_term': f'%{request.query}%'}
        
        if request.type:
            query += " AND classification_type = :type"
            params['type'] = request.type
        
        if request.filters:
            if 'country' in request.filters:
                query += " AND country = :country"
                params['country'] = request.filters['country']
            if 'bucket_id' in request.filters:
                query += " AND bucket_id = :bucket_id"
                params['bucket_id'] = request.filters['bucket_id']
        
        query += f" ORDER BY created_at DESC LIMIT {request.limit}"
        
        with db.get_connection() as conn:
            result = conn.execute(text(query), params)
            rows = [dict(row._mapping) for row in result.fetchall()]
        
        # Parse JSON and filter fields
        items = []
        for row in rows:
            if row.get('data') and isinstance(row['data'], str):
                row['data'] = json.loads(row['data'])
            
            if request.fields:
                row['data'] = {k: v for k, v in row['data'].items() if k in request.fields}
            
            items.append(row)
        
        return {
            "query": request.query,
            "count": len(items),
            "results": items
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")
