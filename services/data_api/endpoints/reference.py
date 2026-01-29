"""
Reference Data Endpoints - Countries, Categories, Document Types
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from shared.database import Database
from services.data_api.auth import verify_api_key

router = APIRouter(prefix="/data", tags=["Reference Data"])


@router.get("/countries")
async def list_countries(
    active_only: bool = Query(True, description="Only return active countries"),
    key_info: dict = Depends(verify_api_key)
):
    """
    Get list of available countries.

    - **active_only**: If true, only return active countries (default: true)
    """
    db = Database()
    countries = db.get_countries(active_only=active_only)

    return {
        "total": len(countries),
        "countries": countries
    }


@router.get("/categories")
async def list_categories(
    key_info: dict = Depends(verify_api_key)
):
    """
    Get list of visa categories.
    """
    db = Database()
    categories = db.get_categories()

    return {
        "total": len(categories),
        "categories": categories
    }


@router.get("/document-types")
async def list_document_types(
    key_info: dict = Depends(verify_api_key)
):
    """
    Get list of document types.
    """
    db = Database()
    doc_types = db.get_document_types()

    return {
        "total": len(doc_types),
        "document_types": doc_types
    }


@router.get("/general-content")
async def list_general_content(
    country: Optional[str] = Query(None, description="Filter by country code"),
    content_type: Optional[str] = Query(None, description="Filter by content type"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    key_info: dict = Depends(verify_api_key)
):
    """
    Get general immigration content (guides, FAQs, etc.)

    - **country**: Filter by country code
    - **content_type**: Filter by type (guide, faq, process, requirements, timeline, overview)
    - **limit**: Maximum results
    - **offset**: Pagination offset
    """
    db = Database()
    content = db.get_general_content(country=country, content_type=content_type)

    total = len(content)

    # Convert to dict and apply pagination
    content_list = [c.to_dict() if hasattr(c, 'to_dict') else c for c in content]
    content_list = content_list[offset:offset + limit]

    return {
        "total": total,
        "content": content_list
    }


@router.get("/stats")
async def get_stats(
    key_info: dict = Depends(verify_api_key)
):
    """
    Get data pool statistics.
    """
    db = Database()
    stats = db.get_stats()

    return {
        "status": "healthy",
        "data": stats
    }
