"""
Immigration Data Pool - Data API

FastAPI application exposing immigration data for external systems.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from services.data_api.endpoints import visas, reference, sync

# Create FastAPI app
app = FastAPI(
    title="Immigration Data Pool API",
    description="""
    ## Immigration Data Pool - Data Exposure API

    This API provides access to structured immigration data for external systems.

    ### Features
    - **Visa Data**: Query visa programs, requirements, fees
    - **Reference Data**: Countries, categories, document types
    - **Sync/Export**: Full and delta synchronization
    - **Search**: Search visas by keyword

    ### Authentication
    All endpoints require an API key passed in the `X-API-Key` header.

    ### Rate Limiting
    Rate limits apply based on your API key tier.
    """,
    version="1.0.0",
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
app.include_router(visas.router)
app.include_router(reference.router)
app.include_router(sync.router)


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
        return {
            "status": "healthy",
            "database": "connected",
            "data": {
                "visas": stats.get('visas_total', 0),
                "countries": stats.get('countries', 0),
                "pages_crawled": stats.get('pages_crawled', 0)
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
    uvicorn.run(app, host="0.0.0.0", port=8001)
