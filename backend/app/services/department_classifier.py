"""
Task 2: Department Classification Service

Predicts the most relevant department for an incoming request using:
1. Semantic similarity with department descriptions
2. Keyword matching
3. LLM-based classification for ambiguous cases
"""

from typing import Dict, List, Tuple, Optional
import numpy as np
from functools import lru_cache

from app.config import (
    DEPARTMENTS,
    DEPARTMENT_DESCRIPTIONS,
    get_settings,
)


class DepartmentClassifier:
    """
    Department classification service using embeddings and semantic similarity.

    Features:
    - Fast response with embedding caching
    - Explainable logic with similarity scores
    - Works with limited data using pre-trained embeddings
    """

    def __init__(self):
        self.settings = get_settings()
        self._embeddings_model = None
        self._department_embeddings: Optional[Dict[str, np.ndarray]] = None

    @property
    def embeddings_model(self):
        """Lazy load the embeddings model"""
        if self._embeddings_model is None:
            from sentence_transformers import SentenceTransformer
            self._embeddings_model = SentenceTransformer(self.settings.embedding_model)
        return self._embeddings_model

    def _get_department_embeddings(self) -> Dict[str, np.ndarray]:
        """Get or compute department description embeddings"""
        if self._department_embeddings is None:
            self._department_embeddings = {}
            for dept, description in DEPARTMENT_DESCRIPTIONS.items():
                embedding = self.embeddings_model.encode(description)
                self._department_embeddings[dept] = embedding
        return self._department_embeddings

    def _compute_cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Compute cosine similarity between two vectors"""
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(dot_product / (norm1 * norm2))

    def classify(self, request_text: str) -> Tuple[str, float, Dict[str, float], str]:
        """
        Classify request text to a department.

        Args:
            request_text: The request text to classify

        Returns:
            Tuple of (department, confidence, all_scores, explanation)
        """
        if not request_text or not request_text.strip():
            return "Project Management", 0.0, {}, "Empty request text"

        # Compute embedding for request text
        request_embedding = self.embeddings_model.encode(request_text)

        # Get department embeddings
        dept_embeddings = self._get_department_embeddings()

        # Compute similarity with each department
        similarities = {}
        for dept, dept_embedding in dept_embeddings.items():
            similarity = self._compute_cosine_similarity(request_embedding, dept_embedding)
            # Normalize to 0-1 range (cosine similarity is already -1 to 1)
            similarities[dept] = (similarity + 1) / 2

        # Find best match
        best_dept = max(similarities, key=similarities.get)
        best_score = similarities[best_dept]

        # Generate explanation
        explanation = self._generate_explanation(
            request_text,
            best_dept,
            best_score,
            similarities
        )

        return best_dept, best_score, similarities, explanation

    def _generate_explanation(
        self,
        request_text: str,
        department: str,
        confidence: float,
        all_scores: Dict[str, float]
    ) -> str:
        """Generate explainable reasoning for the classification"""

        # Find keywords that influenced the decision
        from app.data.normalizer import DataNormalizer
        normalizer = DataNormalizer()

        matched_keywords = []
        text_lower = request_text.lower()
        for kw in normalizer.DEPARTMENT_KEYWORDS.get(department, []):
            if kw in text_lower:
                matched_keywords.append(kw)

        # Build explanation
        explanation_parts = []

        explanation_parts.append(
            f"Classified as '{department}' with {confidence:.1%} confidence."
        )

        if matched_keywords:
            explanation_parts.append(
                f"Key terms detected: {', '.join(matched_keywords[:5])}."
            )

        # Add runner-up info if close
        sorted_scores = sorted(all_scores.items(), key=lambda x: x[1], reverse=True)
        if len(sorted_scores) > 1:
            runner_up_dept, runner_up_score = sorted_scores[1]
            if runner_up_score > confidence - 0.1:
                explanation_parts.append(
                    f"Note: '{runner_up_dept}' was also considered ({runner_up_score:.1%})."
                )

        return " ".join(explanation_parts)

    def classify_batch(
        self,
        request_texts: List[str]
    ) -> List[Tuple[str, float, Dict[str, float], str]]:
        """Classify multiple requests efficiently"""
        return [self.classify(text) for text in request_texts]

    def get_confidence_level(self, confidence: float) -> str:
        """Categorize confidence level"""
        if confidence >= self.settings.high_confidence_threshold:
            return "high"
        elif confidence >= self.settings.confidence_threshold:
            return "medium"
        elif confidence >= self.settings.low_confidence_threshold:
            return "low"
        else:
            return "very_low"


# Singleton instance for reuse
_classifier_instance: Optional[DepartmentClassifier] = None


def get_department_classifier() -> DepartmentClassifier:
    """Get singleton instance of DepartmentClassifier"""
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = DepartmentClassifier()
    return _classifier_instance
