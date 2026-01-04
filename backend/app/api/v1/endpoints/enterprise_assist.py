"""
Task 3: Central AI Engine API Endpoint

POST /ai/enterprise-assist
Input: request_text, current_stage
Output: department, intent, recommended_action, confidence, human_approval_flag, explanation
"""

from typing import List
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from app.models.schemas import (
    EnterpriseAssistRequest,
    EnterpriseAssistResponse,
    BatchRequest,
    BatchResponse,
    ErrorResponse,
    DataNormalizationRequest,
    DataNormalizationResponse,
    NormalizedRecord,
)
from app.services.ai_engine import get_ai_engine
from app.data.normalizer import DataNormalizer
from app.data.cleaner import DataCleaner
from app.data.validator import DataValidator


router = APIRouter()


@router.post(
    "/enterprise-assist",
    response_model=EnterpriseAssistResponse,
    responses={
        200: {"description": "Successful AI analysis"},
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    summary="Process Enterprise Request",
    description="""
    Process an enterprise request through the Central AI Engine.

    The AI Engine will:
    1. Classify the request to a department (HR, Finance, Sales, Development, QA, Project Management)
    2. Identify the intent/problem type
    3. Recommend the next best action
    4. Provide confidence scores and explainability
    5. Flag requests requiring human approval

    **Confidence Thresholds:**
    - High (>0.9): Auto-process with minimal oversight
    - Medium (0.7-0.9): Auto-process with audit logging
    - Low (0.5-0.7): Process with human review flag
    - Very Low (<0.5): Request clarification
    """
)
async def enterprise_assist(request: EnterpriseAssistRequest) -> EnterpriseAssistResponse:
    """
    Main endpoint for the Central Enterprise AI Engine.

    Processes cross-department requests and provides:
    - Department classification
    - Intent identification
    - Action recommendations
    - Confidence scoring
    - Human-in-the-loop governance
    """
    try:
        ai_engine = get_ai_engine()
        response = ai_engine.process_request(request)
        return response

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "processing_error",
                "message": f"Failed to process request: {str(e)}",
                "details": None
            }
        )


@router.post(
    "/enterprise-assist/async",
    response_model=EnterpriseAssistResponse,
    summary="Process Enterprise Request (Async with LLM)",
    description="Process request with full LLM analysis for complex intent detection."
)
async def enterprise_assist_async(request: EnterpriseAssistRequest) -> EnterpriseAssistResponse:
    """
    Async endpoint with full LLM analysis.

    Use this endpoint for complex requests that benefit from
    deeper LLM-based intent analysis.
    """
    try:
        ai_engine = get_ai_engine()
        response = await ai_engine.process_request_async(request)
        return response

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "processing_error",
                "message": f"Failed to process request: {str(e)}",
                "details": None
            }
        )


@router.post(
    "/enterprise-assist/batch",
    response_model=BatchResponse,
    summary="Process Multiple Requests",
    description="Process a batch of enterprise requests efficiently."
)
async def enterprise_assist_batch(batch: BatchRequest) -> BatchResponse:
    """
    Batch processing endpoint for multiple requests.

    Limits:
    - Maximum 100 requests per batch
    - Each request is processed independently
    - Partial failures don't affect other requests
    """
    try:
        ai_engine = get_ai_engine()
        results = []
        errors = []

        for i, request in enumerate(batch.requests):
            try:
                response = ai_engine.process_request(request)
                results.append(response)
            except Exception as e:
                errors.append({
                    "index": i,
                    "error": str(e)
                })

        return BatchResponse(
            total=len(batch.requests),
            successful=len(results),
            failed=len(errors),
            results=results,
            errors=errors if errors else None
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "batch_processing_error",
                "message": f"Failed to process batch: {str(e)}",
                "details": None
            }
        )


@router.post(
    "/data/normalize",
    response_model=DataNormalizationResponse,
    summary="Normalize Data Records",
    description="""
    Normalize and clean data records (Task 1).

    Operations:
    - Handle missing or incorrect department values
    - Normalize terminology across departments
    - Remove duplicates and ambiguous entries
    """
)
async def normalize_data(request: DataNormalizationRequest) -> DataNormalizationResponse:
    """
    Data normalization endpoint for Task 1.

    Processes raw data records and:
    - Normalizes department names
    - Standardizes terminology
    - Handles missing values
    - Removes duplicates
    """
    try:
        normalizer = DataNormalizer()
        cleaner = DataCleaner()
        validator = DataValidator()

        # Convert to dict format
        records = [r.model_dump() for r in request.records]

        # Validate records
        valid_records, validation_summary = validator.validate_batch(records)

        # Normalize records
        normalized = normalizer.normalize_batch(valid_records)

        # Clean and deduplicate
        options = request.options or {}
        remove_duplicates = options.get("remove_duplicates", True)
        cleaned, cleaning_summary = cleaner.clean_batch(normalized, remove_duplicates)

        # Convert to response format
        normalized_records = []
        for record in cleaned:
            normalized_records.append(NormalizedRecord(
                request_id=record["request_id"],
                department=record["department"],
                department_confidence=record["department_confidence"],
                request_text=record["request_text"],
                current_stage=record["current_stage"],
                priority=record["priority"],
                recommended_action=record.get("recommended_action"),
                created_date=record["created_date"],
                normalization_notes=record.get("normalization_notes", []),
                is_duplicate=record.get("is_duplicate", False),
                duplicate_of=record.get("duplicate_of")
            ))

        # Build summary
        summary = {
            "validation": validation_summary,
            "cleaning": cleaning_summary,
            "department_distribution": {},
            "priority_distribution": {}
        }

        # Count distributions
        for record in normalized_records:
            dept = record.department
            summary["department_distribution"][dept] = summary["department_distribution"].get(dept, 0) + 1

            priority = record.priority
            summary["priority_distribution"][priority] = summary["priority_distribution"].get(priority, 0) + 1

        return DataNormalizationResponse(
            total_records=len(request.records),
            normalized_records=len(normalized_records),
            duplicates_removed=cleaning_summary.get("duplicates_found", 0),
            missing_values_handled=sum(
                1 for r in normalized_records
                if any("Missing" in note or "defaulting" in note for note in r.normalization_notes)
            ),
            records=normalized_records,
            summary=summary
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "normalization_error",
                "message": f"Failed to normalize data: {str(e)}",
                "details": None
            }
        )


@router.get(
    "/departments",
    summary="List Available Departments",
    description="Get list of supported departments and their descriptions."
)
async def list_departments():
    """List all supported departments"""
    from app.config import DEPARTMENTS, DEPARTMENT_DESCRIPTIONS, DEPARTMENT_INTENTS

    return {
        "departments": [
            {
                "name": dept,
                "description": DEPARTMENT_DESCRIPTIONS.get(dept, ""),
                "intents": DEPARTMENT_INTENTS.get(dept, [])
            }
            for dept in DEPARTMENTS
        ]
    }


@router.get(
    "/confidence-thresholds",
    summary="Get Confidence Thresholds",
    description="Get current confidence threshold configuration."
)
async def get_confidence_thresholds():
    """Get confidence threshold configuration"""
    from app.config import get_settings
    settings = get_settings()

    return {
        "thresholds": {
            "auto_approve": settings.high_confidence_threshold,
            "standard": settings.confidence_threshold,
            "low": settings.low_confidence_threshold
        },
        "human_review_enabled": settings.enable_human_review,
        "descriptions": {
            "auto_approve": f"Confidence >= {settings.high_confidence_threshold}: Auto-process with minimal oversight",
            "standard": f"Confidence {settings.confidence_threshold}-{settings.high_confidence_threshold}: Auto-process with audit logging",
            "low": f"Confidence {settings.low_confidence_threshold}-{settings.confidence_threshold}: Human review recommended",
            "very_low": f"Confidence < {settings.low_confidence_threshold}: Request clarification"
        }
    }
