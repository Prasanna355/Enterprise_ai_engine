"""
Pydantic schemas for API request/response validation
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# =============================================================================
# Task 3: Central AI Engine API Schemas
# =============================================================================

class EnterpriseAssistRequest(BaseModel):
    """Request schema for POST /ai/enterprise-assist"""
    request_text: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural language request from the user",
        examples=["I need to hire a senior developer for the backend team"]
    )
    current_stage: Optional[str] = Field(
        None,
        max_length=100,
        description="Current stage in the workflow (if applicable)",
        examples=["initial", "review", "approval"]
    )
    context: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional context for the request"
    )


class EnterpriseAssistResponse(BaseModel):
    """Response schema for POST /ai/enterprise-assist"""
    request_id: str = Field(
        ...,
        description="Unique identifier for this request"
    )
    department: str = Field(
        ...,
        description="Predicted department for the request"
    )
    intent: str = Field(
        ...,
        description="Identified intent/problem type"
    )
    recommended_action: str = Field(
        ...,
        description="AI-recommended next best action"
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Overall confidence score (0.0 - 1.0)"
    )
    requires_human_approval: bool = Field(
        ...,
        description="Flag indicating if human approval is required"
    )
    explanation: str = Field(
        ...,
        description="Explainable reasoning for the AI decision"
    )
    confidence_breakdown: Optional[Dict[str, float]] = Field(
        None,
        description="Confidence scores for individual components"
    )
    alternative_actions: Optional[List[str]] = Field(
        None,
        description="Alternative recommended actions"
    )
    processing_time_ms: Optional[float] = Field(
        None,
        description="Processing time in milliseconds"
    )


# =============================================================================
# Task 1: Data Normalization Schemas
# =============================================================================

class DataRecord(BaseModel):
    """Single data record from CSV"""
    request_id: Optional[str] = None
    department: Optional[str] = None
    request_text: str
    current_stage: Optional[str] = None
    priority: Optional[str] = None
    recommended_action: Optional[str] = None
    created_date: Optional[str] = None


class DataNormalizationRequest(BaseModel):
    """Request for data normalization"""
    records: List[DataRecord] = Field(
        ...,
        min_length=1,
        description="List of data records to normalize"
    )
    options: Optional[Dict[str, bool]] = Field(
        default={
            "normalize_departments": True,
            "remove_duplicates": True,
            "clean_text": True,
            "handle_missing": True
        },
        description="Normalization options"
    )


class NormalizedRecord(BaseModel):
    """Normalized data record"""
    request_id: str
    department: str
    department_confidence: float
    request_text: str
    current_stage: str
    priority: str
    recommended_action: Optional[str] = None
    created_date: str
    normalization_notes: List[str] = Field(
        default=[],
        description="Notes about normalization actions taken"
    )
    is_duplicate: bool = False
    duplicate_of: Optional[str] = None


class DataNormalizationResponse(BaseModel):
    """Response for data normalization"""
    total_records: int
    normalized_records: int
    duplicates_removed: int
    missing_values_handled: int
    records: List[NormalizedRecord]
    summary: Dict[str, Any]


# =============================================================================
# Error Response Schemas
# =============================================================================

class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")


class ValidationErrorResponse(BaseModel):
    """Validation error response"""
    error: str = "validation_error"
    message: str = "Request validation failed"
    details: List[Dict[str, Any]]


# =============================================================================
# Batch Processing Schemas
# =============================================================================

class BatchRequest(BaseModel):
    """Batch processing request"""
    requests: List[EnterpriseAssistRequest] = Field(
        ...,
        min_length=1,
        max_length=100,
        description="List of requests to process"
    )


class BatchResponse(BaseModel):
    """Batch processing response"""
    total: int
    successful: int
    failed: int
    results: List[EnterpriseAssistResponse]
    errors: Optional[List[Dict[str, Any]]] = None


# =============================================================================
# Analytics Schemas
# =============================================================================

class DepartmentStats(BaseModel):
    """Statistics for a department"""
    department: str
    total_requests: int
    avg_confidence: float
    human_approval_rate: float
    top_intents: List[Dict[str, Any]]


class AnalyticsResponse(BaseModel):
    """Analytics response"""
    period: str
    total_requests: int
    avg_confidence: float
    department_breakdown: List[DepartmentStats]
    human_approval_rate: float
