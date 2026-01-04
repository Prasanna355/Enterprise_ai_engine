"""
Task 2 & 3: Central AI Engine

Orchestrates the complete AI pipeline:
1. Department Classification
2. Intent Analysis
3. Action Recommendation
4. Confidence Aggregation
5. Human Approval Determination
6. Database Persistence
"""

import time
import uuid
from typing import Dict, Optional, Tuple
from datetime import datetime

from app.config import get_settings
from app.services.department_classifier import DepartmentClassifier, get_department_classifier
from app.services.intent_analyzer import IntentAnalyzer, get_intent_analyzer
from app.services.action_recommender import ActionRecommender, get_action_recommender
from app.data.validator import DataValidator
from app.models.schemas import EnterpriseAssistRequest, EnterpriseAssistResponse
from app.models.database import RequestLog, AIDecision, get_engine, Session
from app.utils.cache import get_cache_service
from app.utils.vector_store import get_vector_store
import hashlib


class AIEngine:
    """
    Central AI Engine for enterprise request processing.

    Pipeline:
    1. Validate input
    2. Classify department
    3. Analyze intent
    4. Recommend action
    5. Aggregate confidence
    6. Determine human approval
    7. Generate explanation
    """

    def __init__(self):
        self.settings = get_settings()
        self.classifier = get_department_classifier()
        self.intent_analyzer = get_intent_analyzer()
        self.action_recommender = get_action_recommender()
        self.validator = DataValidator()
        self.cache = get_cache_service()
        self.vector_store = get_vector_store()

    def _get_cache_key(self, request_text: str, current_stage: str) -> str:
        """Generate a cache key for the request"""
        key_data = f"{request_text}:{current_stage}"
        key_hash = hashlib.md5(key_data.encode()).hexdigest()
        return f"ai_response:{key_hash}"

    def _get_cached_response(self, request_text: str, current_stage: str) -> Optional[EnterpriseAssistResponse]:
        """Check for cached response"""
        try:
            cache_key = self._get_cache_key(request_text, current_stage)
            cached = self.cache.get(cache_key)
            if cached:
                # Reconstruct response from cached data
                return EnterpriseAssistResponse(**cached)
        except Exception:
            pass
        return None

    def _cache_response(self, request_text: str, current_stage: str, response: EnterpriseAssistResponse) -> None:
        """Cache the response"""
        try:
            cache_key = self._get_cache_key(request_text, current_stage)
            response_dict = response.model_dump()
            self.cache.set(cache_key, response_dict, ttl=3600)  # 1 hour TTL
        except Exception:
            pass

    def _store_embedding(self, request_id: str, request_text: str, department: str, intent: str) -> None:
        """Store request embedding in Milvus for future similarity search"""
        try:
            self.vector_store.insert(request_id, request_text, department, intent)
        except Exception as e:
            print(f"Warning: Failed to store embedding: {e}")

    def _aggregate_confidence(
        self,
        dept_confidence: float,
        intent_confidence: float,
        action_confidence: float
    ) -> float:
        """
        Aggregate confidence scores from different components.

        Uses weighted average with department classification
        having the highest weight as it influences subsequent steps.
        """
        weights = {
            "department": 0.4,
            "intent": 0.35,
            "action": 0.25
        }

        aggregated = (
            dept_confidence * weights["department"] +
            intent_confidence * weights["intent"] +
            action_confidence * weights["action"]
        )

        return round(aggregated, 3)

    def _generate_comprehensive_explanation(
        self,
        dept_explanation: str,
        intent_explanation: str,
        action_explanation: str,
        overall_confidence: float,
        requires_approval: bool
    ) -> str:
        """Generate a comprehensive explanation combining all components"""
        parts = []

        # Confidence summary
        confidence_level = self._get_confidence_level(overall_confidence)
        parts.append(f"Overall confidence: {overall_confidence:.1%} ({confidence_level}).")

        # Department reasoning
        parts.append(dept_explanation)

        # Intent reasoning
        parts.append(intent_explanation)

        # Action reasoning
        parts.append(action_explanation)

        # Human approval note
        if requires_approval:
            parts.append("This request requires human review before proceeding.")

        return " ".join(parts)

    def _get_confidence_level(self, confidence: float) -> str:
        """Get human-readable confidence level"""
        if confidence >= self.settings.high_confidence_threshold:
            return "high"
        elif confidence >= self.settings.confidence_threshold:
            return "medium"
        elif confidence >= self.settings.low_confidence_threshold:
            return "low"
        else:
            return "very low"

    def _save_request_log(
        self,
        request_id: str,
        request: EnterpriseAssistRequest,
        source_ip: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> None:
        """Save request to database for audit logging"""
        try:
            engine = get_engine()
            with Session(engine) as session:
                log = RequestLog(
                    request_id=request_id,
                    request_text=request.request_text,
                    current_stage=request.current_stage,
                    context=request.context,
                    source_ip=source_ip,
                    user_agent=user_agent
                )
                session.add(log)
                session.commit()
        except Exception as e:
            # Log error but don't fail the request
            print(f"Warning: Failed to save request log: {e}")

    def _save_ai_decision(
        self,
        request_id: str,
        response: EnterpriseAssistResponse,
        dept_confidence: float,
        intent_confidence: float,
        action_confidence: float
    ) -> None:
        """Save AI decision to database for audit and learning"""
        try:
            engine = get_engine()
            with Session(engine) as session:
                decision = AIDecision(
                    request_id=request_id,
                    department=response.department,
                    department_confidence=dept_confidence,
                    intent=response.intent,
                    intent_confidence=intent_confidence,
                    recommended_action=response.recommended_action,
                    action_confidence=action_confidence,
                    overall_confidence=response.confidence,
                    requires_human_approval=response.requires_human_approval,
                    explanation=response.explanation,
                    confidence_breakdown=response.confidence_breakdown,
                    alternative_actions=response.alternative_actions,
                    processing_time_ms=response.processing_time_ms,
                    model_version=self.settings.app_version
                )
                session.add(decision)
                session.commit()
        except Exception as e:
            # Log error but don't fail the request
            print(f"Warning: Failed to save AI decision: {e}")

    def process_request(
        self,
        request: EnterpriseAssistRequest
    ) -> EnterpriseAssistResponse:
        """
        Process an enterprise assist request through the AI pipeline.

        Args:
            request: The incoming request

        Returns:
            EnterpriseAssistResponse with AI predictions
        """
        start_time = time.time()

        # Check cache first
        cached_response = self._get_cached_response(
            request.request_text,
            request.current_stage or "Initial"
        )
        if cached_response:
            # Return cached response with updated processing time
            cached_response.processing_time_ms = round((time.time() - start_time) * 1000, 2)
            return cached_response

        # Generate request ID
        request_id = str(uuid.uuid4())

        # Validate input
        is_valid, errors = self.validator.validate_api_request(
            request.request_text,
            request.current_stage
        )

        if not is_valid:
            # Return low-confidence response for invalid requests
            return EnterpriseAssistResponse(
                request_id=request_id,
                department="Unknown",
                intent="Unknown",
                recommended_action="Please provide more details",
                confidence=0.0,
                requires_human_approval=True,
                explanation=f"Validation failed: {'; '.join(errors)}",
                confidence_breakdown=None,
                alternative_actions=None,
                processing_time_ms=round((time.time() - start_time) * 1000, 2)
            )

        # Step 1: Classify department
        department, dept_confidence, dept_scores, dept_explanation = self.classifier.classify(
            request.request_text
        )

        # Step 2: Analyze intent
        intent, intent_confidence, intent_explanation = self.intent_analyzer.analyze(
            request.request_text,
            department
        )

        # Step 3: Recommend action
        (
            recommended_action,
            action_confidence,
            requires_approval,
            action_explanation,
            alternatives
        ) = self.action_recommender.recommend(
            department=department,
            intent=intent,
            current_stage=request.current_stage,
            priority="Medium",  # Default priority
            confidence=dept_confidence
        )

        # Step 4: Aggregate confidence
        overall_confidence = self._aggregate_confidence(
            dept_confidence,
            intent_confidence,
            action_confidence
        )

        # Step 5: Determine final human approval requirement
        # Override based on overall confidence
        if overall_confidence < self.settings.confidence_threshold:
            requires_approval = True

        # Step 6: Generate comprehensive explanation
        explanation = self._generate_comprehensive_explanation(
            dept_explanation,
            intent_explanation,
            action_explanation,
            overall_confidence,
            requires_approval
        )

        # Calculate processing time
        processing_time_ms = round((time.time() - start_time) * 1000, 2)

        # Build response
        response = EnterpriseAssistResponse(
            request_id=request_id,
            department=department,
            intent=intent,
            recommended_action=recommended_action,
            confidence=overall_confidence,
            requires_human_approval=requires_approval,
            explanation=explanation,
            confidence_breakdown={
                "department": round(dept_confidence, 3),
                "intent": round(intent_confidence, 3),
                "action": round(action_confidence, 3)
            },
            alternative_actions=alternatives,
            processing_time_ms=processing_time_ms
        )

        # Step 7: Persist to database (non-blocking)
        self._save_request_log(request_id, request)
        self._save_ai_decision(
            request_id, response,
            dept_confidence, intent_confidence, action_confidence
        )

        # Step 8: Cache the response
        self._cache_response(
            request.request_text,
            request.current_stage or "Initial",
            response
        )

        # Step 9: Store embedding in Milvus for similarity search
        self._store_embedding(
            request_id,
            request.request_text,
            department,
            intent
        )

        return response

    async def process_request_async(
        self,
        request: EnterpriseAssistRequest
    ) -> EnterpriseAssistResponse:
        """
        Process request asynchronously (with LLM calls).

        Args:
            request: The incoming request

        Returns:
            EnterpriseAssistResponse with AI predictions
        """
        start_time = time.time()

        # Generate request ID
        request_id = str(uuid.uuid4())

        # Validate input
        is_valid, errors = self.validator.validate_api_request(
            request.request_text,
            request.current_stage
        )

        if not is_valid:
            return EnterpriseAssistResponse(
                request_id=request_id,
                department="Unknown",
                intent="Unknown",
                recommended_action="Please provide more details",
                confidence=0.0,
                requires_human_approval=True,
                explanation=f"Validation failed: {'; '.join(errors)}",
                confidence_breakdown=None,
                alternative_actions=None,
                processing_time_ms=round((time.time() - start_time) * 1000, 2)
            )

        # Step 1: Classify department
        department, dept_confidence, dept_scores, dept_explanation = self.classifier.classify(
            request.request_text
        )

        # Step 2: Analyze intent (async with LLM)
        intent, intent_confidence, intent_explanation = await self.intent_analyzer.analyze_async(
            request.request_text,
            department
        )

        # Step 3: Recommend action
        (
            recommended_action,
            action_confidence,
            requires_approval,
            action_explanation,
            alternatives
        ) = self.action_recommender.recommend(
            department=department,
            intent=intent,
            current_stage=request.current_stage,
            priority="Medium",
            confidence=dept_confidence
        )

        # Step 4: Aggregate confidence
        overall_confidence = self._aggregate_confidence(
            dept_confidence,
            intent_confidence,
            action_confidence
        )

        # Step 5: Determine final human approval requirement
        if overall_confidence < self.settings.confidence_threshold:
            requires_approval = True

        # Step 6: Generate comprehensive explanation
        explanation = self._generate_comprehensive_explanation(
            dept_explanation,
            intent_explanation,
            action_explanation,
            overall_confidence,
            requires_approval
        )

        processing_time_ms = round((time.time() - start_time) * 1000, 2)

        response = EnterpriseAssistResponse(
            request_id=request_id,
            department=department,
            intent=intent,
            recommended_action=recommended_action,
            confidence=overall_confidence,
            requires_human_approval=requires_approval,
            explanation=explanation,
            confidence_breakdown={
                "department": round(dept_confidence, 3),
                "intent": round(intent_confidence, 3),
                "action": round(action_confidence, 3)
            },
            alternative_actions=alternatives,
            processing_time_ms=processing_time_ms
        )

        # Step 7: Persist to database (non-blocking)
        self._save_request_log(request_id, request)
        self._save_ai_decision(
            request_id, response,
            dept_confidence, intent_confidence, action_confidence
        )

        return response


# Singleton instance
_engine_instance: Optional[AIEngine] = None


def get_ai_engine() -> AIEngine:
    """Get singleton instance of AIEngine"""
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = AIEngine()
    return _engine_instance
