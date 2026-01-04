"""
Enterprise AI Engine - FastAPI Application Entry Point
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from app.config import get_settings
from app.api.v1.router import api_router
from app.models.database import init_db, check_db_connection
from app.utils.cache import get_cache_service
from app.utils.vector_store import get_vector_store


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events"""
    # Startup
    print(f"Starting {settings.app_name} v{settings.app_version}")

    # Initialize database
    try:
        print("Initializing database connection...")
        init_db()
        print("Database initialized successfully")
    except Exception as e:
        print(f"Warning: Database initialization failed: {e}")
        print("API will continue without database persistence")

    yield
    # Shutdown
    print(f"Shutting down {settings.app_name}")


app = FastAPI(
    title=settings.app_name,
    description="""
    Central Enterprise AI Engine for Cross-Department Intelligence.

    This API provides AI-powered assistance for:
    - Department classification
    - Intent identification
    - Action recommendations
    - Confidence scoring
    - Human-in-the-loop governance
    """,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include API router
app.include_router(api_router, prefix=settings.api_v1_prefix)

# Serve static frontend files
frontend_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint - Serve frontend or API info"""
    frontend_index = os.path.join(frontend_path, "index.html") if 'frontend_path' in dir() else None
    if frontend_index and os.path.exists(frontend_index):
        return FileResponse(frontend_index)
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "healthy",
        "docs": "/docs"
    }


@app.get("/app", tags=["Frontend"])
async def serve_frontend():
    """Serve the frontend application"""
    frontend_index = os.path.join(frontend_path, "index.html")
    if os.path.exists(frontend_index):
        return FileResponse(frontend_index)
    return {"error": "Frontend not found"}


@app.get("/api", tags=["Health"])
async def api_info():
    """API info endpoint"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "healthy",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check endpoint"""
    db_status = "operational" if check_db_connection() else "unavailable"

    # Check Redis
    cache = get_cache_service()
    redis_status = "unavailable"
    try:
        if cache.client and cache.client.ping():
            redis_status = "operational"
    except Exception:
        pass

    # Check Milvus
    vector_store = get_vector_store()
    milvus_status = "operational" if vector_store.is_connected() else "unavailable"
    milvus_count = vector_store.count() if vector_store.is_connected() else 0

    # Overall status
    if db_status == "operational" and redis_status == "operational":
        overall_status = "healthy"
    elif db_status == "operational":
        overall_status = "degraded"
    else:
        overall_status = "unhealthy"

    return {
        "status": overall_status,
        "version": settings.app_version,
        "services": {
            "api": "operational",
            "ai_engine": "operational",
            "database": db_status,
            "redis": redis_status,
            "milvus": milvus_status,
            "milvus_vectors": milvus_count
        }
    }
