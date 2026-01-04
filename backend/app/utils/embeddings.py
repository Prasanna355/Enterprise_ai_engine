"""
Embedding Service using Sentence Transformers

Provides text embedding functionality for semantic similarity
and classification tasks.
"""

from typing import List, Optional, Union
import numpy as np

from app.config import get_settings


class EmbeddingService:
    """
    Service for generating text embeddings using Sentence Transformers.

    Features:
    - Lazy loading of model
    - Batch encoding support
    - Caching support
    """

    def __init__(self):
        self.settings = get_settings()
        self._model = None

    @property
    def model(self):
        """Lazy load the embedding model"""
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.settings.embedding_model)
        return self._model

    def encode(
        self,
        texts: Union[str, List[str]],
        normalize: bool = True
    ) -> np.ndarray:
        """
        Encode text(s) to embeddings.

        Args:
            texts: Single text or list of texts
            normalize: Whether to L2 normalize embeddings

        Returns:
            Numpy array of embeddings
        """
        if isinstance(texts, str):
            texts = [texts]

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=normalize,
            show_progress_bar=False
        )

        return embeddings

    def similarity(
        self,
        text1: str,
        text2: str
    ) -> float:
        """
        Compute cosine similarity between two texts.

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity score (0-1)
        """
        embeddings = self.encode([text1, text2])
        similarity = np.dot(embeddings[0], embeddings[1])
        return float(similarity)

    def find_most_similar(
        self,
        query: str,
        candidates: List[str],
        top_k: int = 1
    ) -> List[tuple]:
        """
        Find most similar candidates to a query.

        Args:
            query: Query text
            candidates: List of candidate texts
            top_k: Number of top results to return

        Returns:
            List of (index, score, text) tuples
        """
        query_embedding = self.encode(query)
        candidate_embeddings = self.encode(candidates)

        # Compute similarities
        similarities = np.dot(candidate_embeddings, query_embedding.T).flatten()

        # Get top-k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = [
            (int(idx), float(similarities[idx]), candidates[idx])
            for idx in top_indices
        ]

        return results

    def get_embedding_dimension(self) -> int:
        """Get the dimension of the embeddings"""
        return self.model.get_sentence_embedding_dimension()


# Singleton instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """Get singleton instance of EmbeddingService"""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
