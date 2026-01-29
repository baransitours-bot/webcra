"""
Visa Data Endpoints
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from shared.database import Database
from services.data_api.auth import verify_api_key

router = APIRouter(prefix="/data/visas", tags=["Visas"])


class VisaResponse(BaseModel):
    """Visa response model"""
    id: int
    visa_type: str
    country: str
    category: Optional[str]
    requirements: Optional[dict]
    fees: Optional[dict]
    processing_time: Optional[str]
    documents_required: Optional[list]
    source_urls: Optional[list]
    version: int
    created_at: Optional[str]


class VisaListResponse(BaseModel):
    """List of visas response"""
    total: int
    visas: List[dict]


@router.get("", response_model=VisaListResponse)
async def list_visas(
    country: Optional[str] = Query(None, description="Filter by country code"),
    category: Optional[str] = Query(None, description="Filter by category"),
    fields: Optional[str] = Query(None, description="Comma-separated list of fields to return"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    key_info: dict = Depends(verify_api_key)
):
    """
    Get list of visas with optional filtering.

    - **country**: Filter by country code (e.g., AU, CA, UK)
    - **category**: Filter by category (work, study, family, tourist, business)
    - **fields**: Comma-separated fields to return (e.g., id,visa_type,country,fees)
    - **limit**: Maximum number of results (default 100, max 1000)
    - **offset**: Offset for pagination
    """
    db = Database()
    visas = db.get_latest_visas(country=country)

    # Filter by category
    if category:
        visas = [v for v in visas if v.get('category') == category]

    total = len(visas)

    # Apply pagination
    visas = visas[offset:offset + limit]

    # Filter fields if specified
    if fields:
        field_list = [f.strip() for f in fields.split(',')]
        visas = [{k: v for k, v in visa.items() if k in field_list} for visa in visas]

    return VisaListResponse(total=total, visas=visas)


@router.get("/{visa_id}")
async def get_visa(
    visa_id: int,
    fields: Optional[str] = Query(None, description="Comma-separated list of fields"),
    key_info: dict = Depends(verify_api_key)
):
    """
    Get a specific visa by ID.

    - **visa_id**: The visa ID
    - **fields**: Optional comma-separated fields to return
    """
    db = Database()

    with db.get_connection() as conn:
        from sqlalchemy import text
        result = conn.execute(text("""
            SELECT * FROM visas WHERE id = :id AND is_latest = TRUE
        """), {'id': visa_id})
        row = result.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Visa not found")

    visa = dict(row._mapping)

    # Parse JSON fields
    import json
    for field in ['requirements', 'fees', 'documents_required',
                  'timeline_stages', 'cost_breakdown', 'source_urls']:
        if visa.get(field) and isinstance(visa[field], str):
            visa[field] = json.loads(visa[field])

    # Filter fields if specified
    if fields:
        field_list = [f.strip() for f in fields.split(',')]
        visa = {k: v for k, v in visa.items() if k in field_list}

    return visa


@router.get("/{visa_id}/requirements")
async def get_visa_requirements(
    visa_id: int,
    key_info: dict = Depends(verify_api_key)
):
    """
    Get requirements for a specific visa.
    """
    visa = await get_visa(visa_id, fields="requirements,documents_required", key_info=key_info)
    return {
        "visa_id": visa_id,
        "requirements": visa.get("requirements", {}),
        "documents_required": visa.get("documents_required", [])
    }


class SearchRequest(BaseModel):
    """Search request model"""
    query: str
    filters: Optional[dict] = None
    fields: Optional[List[str]] = None
    limit: int = 20


@router.post("/search")
async def search_visas(
    request: SearchRequest,
    key_info: dict = Depends(verify_api_key)
):
    """
    Search visas by keyword.

    - **query**: Search term
    - **filters**: Optional filters (country, category)
    - **fields**: Optional list of fields to return
    - **limit**: Maximum results (default 20)
    """
    db = Database()
    visas = db.get_latest_visas()

    query_lower = request.query.lower()

    # Search in visa_type and category
    results = []
    for visa in visas:
        if (query_lower in visa.get('visa_type', '').lower() or
            query_lower in visa.get('category', '').lower() or
            query_lower in str(visa.get('requirements', '')).lower()):

            # Apply filters
            if request.filters:
                if request.filters.get('country') and visa.get('country') != request.filters['country']:
                    continue
                if request.filters.get('category') and visa.get('category') != request.filters['category']:
                    continue

            results.append(visa)

            if len(results) >= request.limit:
                break

    # Filter fields
    if request.fields:
        results = [{k: v for k, v in visa.items() if k in request.fields} for visa in results]

    return {
        "query": request.query,
        "total": len(results),
        "results": results
    }
