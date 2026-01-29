"""
Immigration Data Pool - Data API

FastAPI application exposing immigration data for external systems.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from services.data_api.endpoints import reference, sync

# Import new classified data endpoints (with fallback for migration)
try:
    from services.data_api.endpoints import classified_data
    FLEXIBLE_SYSTEM_AVAILABLE = True
except ImportError:
    FLEXIBLE_SYSTEM_AVAILABLE = False

# Create FastAPI app
app = FastAPI(
    title="Immigration Data Pool API",
    description="""
    ## Immigration Data Pool - Data Exposure API

    This API provides access to structured immigration data for external systems.

    ### Features
    - **Classified Data**: Query visa programs, general content, and custom types
    - **Reference Data**: Countries, categories, document types
    - **Sync/Export**: Full and delta synchronization
    - **Search**: Full-text search across all data

    ### Endpoints

    #### Classified Data (`/classified-data`)
    - `GET /classified-data` - Query data with filters (type, country, bucket)
    - `GET /classified-data/{id}` - Get single item
    - `GET /classified-data/types` - List classification types
    - `GET /classified-data/templates` - List schema templates
    - `GET /classified-data/buckets` - List classification runs
    - `GET /classified-data/stats` - System statistics
    - `POST /classified-data/search` - Full-text search

    #### Reference Data (`/data`)
    - `GET /data/countries` - Available countries
    - `GET /data/categories` - Visa categories
    - `GET /data/document-types` - Document types
    - `GET /data/stats` - Database statistics

    #### Sync & Export (`/data`)
    - `GET /data/changes?since=...` - Delta sync (changes since timestamp)
    - `GET /data/export` - Full data export
    - `GET /data/schema/{type}` - Schema information

    ### Authentication
    All endpoints require an API key passed in the `X-API-Key` header.
    """,
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(reference.router)
app.include_router(sync.router)

# Include new classified data router if available
if FLEXIBLE_SYSTEM_AVAILABLE:
    app.include_router(classified_data.router)


@app.get("/", tags=["Health"])
async def root():
    """API root - basic info"""
    return {
        "name": "Immigration Data Pool API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint (no auth required)"""
    try:
        from shared.database import Database
        db = Database()
        stats = db.get_stats()
        
        # Include flexible system stats if available
        flexible_stats = {}
        if FLEXIBLE_SYSTEM_AVAILABLE:
            try:
                flexible_stats = db.get_flexible_stats()
            except:
                pass
        
        return {
            "status": "healthy",
            "database": "connected",
            "flexible_system": FLEXIBLE_SYSTEM_AVAILABLE,
            "data": {
                "visas": stats.get('visas_total', 0),
                "countries": stats.get('countries', 0),
                "pages_crawled": stats.get('pages_crawled', 0),
                "classified_data": flexible_stats.get('total_classified_data', 0) if flexible_stats else 0,
                "classification_types": flexible_stats.get('classification_types', 0) if flexible_stats else 0
            }
        }
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "status_code": exc.status_code,
            "detail": exc.detail
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "status_code": 500,
            "detail": "Internal server error"
        }
    )


# Run with: uvicorn services.data_api.main:app --host 0.0.0.0 --port 8001 --reload
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)
