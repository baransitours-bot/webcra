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
