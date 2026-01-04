"""
API v1 Router

Combines all API endpoints under the v1 prefix.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import enterprise_assist
from app.api.v1.endpoints import data_upload

api_router = APIRouter()

# Include enterprise assist endpoints
api_router.include_router(
    enterprise_assist.router,
    prefix="/ai",
    tags=["AI Engine"]
)

# Include data upload endpoints
api_router.include_router(
    data_upload.router,
    prefix="/data",
    tags=["Data Management"]
)
