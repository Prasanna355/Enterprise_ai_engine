"""
Milvus Vector Store Integration

Provides semantic search and similarity matching for enterprise requests.
"""

from typing import List, Dict, Optional, Tuple
import numpy as np

from app.config import get_settings
from app.utils.embeddings import get_embedding_service


class VectorStore:
    """
    Milvus-based vector store for semantic search.

    Features:
    - Store embeddings of enterprise requests
    - Find similar historical requests
    - Improve classification with semantic similarity
    """

    def __init__(self):
        self.settings = get_settings()
        self.embedding_service = get_embedding_service()
        self._client = None
        self._collection = None
        self.collection_name = self.settings.milvus_collection
        self.dimension = 384  # all-MiniLM-L6-v2 dimension

    @property
    def client(self):
        """Lazy initialize Milvus client"""
        if self._client is None:
            try:
                from pymilvus import connections, Collection, utility, FieldSchema, CollectionSchema, DataType

                # Connect to Milvus
                connections.connect(
                    alias="default",
                    host=self.settings.milvus_host,
                    port=self.settings.milvus_port
                )

                # Create collection if it doesn't exist
                if not utility.has_collection(self.collection_name):
                    self._create_collection()

                self._collection = Collection(self.collection_name)
                self._collection.load()
                self._client = True  # Mark as connected

            except Exception as e:
                print(f"Milvus connection failed: {e}")
                self._client = None

        return self._client

    def _create_collection(self):
        """Create the Milvus collection"""
        from pymilvus import Collection, FieldSchema, CollectionSchema, DataType

        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            FieldSchema(name="request_id", dtype=DataType.VARCHAR, max_length=100),
            FieldSchema(name="department", dtype=DataType.VARCHAR, max_length=50),
            FieldSchema(name="intent", dtype=DataType.VARCHAR, max_length=100),
            FieldSchema(name="request_text", dtype=DataType.VARCHAR, max_length=2000),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=self.dimension)
        ]

        schema = CollectionSchema(fields, description="Enterprise request embeddings")
        collection = Collection(self.collection_name, schema)

        # Create index for similarity search
        index_params = {
            "metric_type": "COSINE",
            "index_type": "IVF_FLAT",
            "params": {"nlist": 128}
        }
        collection.create_index("embedding", index_params)

        print(f"Created Milvus collection: {self.collection_name}")

    def insert(
        self,
        request_id: str,
        request_text: str,
        department: str,
        intent: str
    ) -> bool:
        """
        Insert a request embedding into the vector store.

        Args:
            request_id: Unique request identifier
            request_text: The request text
            department: Classified department
            intent: Detected intent

        Returns:
            Success status
        """
        if self.client is None:
            return False

        try:
            # Generate embedding using encode method
            embedding = self.embedding_service.encode(request_text)
            if embedding is None:
                return False
            # Convert to list if numpy array
            if hasattr(embedding, 'tolist'):
                embedding = embedding[0].tolist() if len(embedding.shape) > 1 else embedding.tolist()

            # Insert into Milvus
            data = [
                [request_id],
                [department],
                [intent],
                [request_text[:2000]],  # Truncate if needed
                [embedding]
            ]

            self._collection.insert(data)
            self._collection.flush()
            return True

        except Exception as e:
            print(f"Milvus insert error: {e}")
            return False

    def search_similar(
        self,
        request_text: str,
        top_k: int = 5
    ) -> List[Dict]:
        """
        Search for similar requests.

        Args:
            request_text: The query text
            top_k: Number of results to return

        Returns:
            List of similar requests with scores
        """
        if self.client is None:
            return []

        try:
            # Generate embedding using encode method
            embedding = self.embedding_service.encode(request_text)
            if embedding is None:
                return []
            # Convert to list if numpy array
            if hasattr(embedding, 'tolist'):
                embedding = embedding[0].tolist() if len(embedding.shape) > 1 else embedding.tolist()

            # Search
            search_params = {"metric_type": "COSINE", "params": {"nprobe": 10}}

            results = self._collection.search(
                data=[embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                output_fields=["request_id", "department", "intent", "request_text"]
            )

            # Format results
            similar = []
            for hits in results:
                for hit in hits:
                    similar.append({
                        "request_id": hit.entity.get("request_id"),
                        "department": hit.entity.get("department"),
                        "intent": hit.entity.get("intent"),
                        "request_text": hit.entity.get("request_text"),
                        "similarity": hit.score
                    })

            return similar

        except Exception as e:
            print(f"Milvus search error: {e}")
            return []

    def get_department_suggestion(
        self,
        request_text: str,
        threshold: float = 0.8
    ) -> Tuple[Optional[str], float]:
        """
        Get department suggestion based on similar historical requests.

        Args:
            request_text: The query text
            threshold: Minimum similarity threshold

        Returns:
            Tuple of (suggested_department, confidence)
        """
        similar = self.search_similar(request_text, top_k=3)

        if not similar:
            return None, 0.0

        # Get the most similar result above threshold
        for result in similar:
            if result["similarity"] >= threshold:
                return result["department"], result["similarity"]

        # If no results above threshold, return the best match with lower confidence
        best = similar[0]
        if best["similarity"] >= 0.6:
            return best["department"], best["similarity"] * 0.8

        return None, 0.0

    def count(self) -> int:
        """Get number of vectors in the store"""
        if self.client is None:
            return 0

        try:
            return self._collection.num_entities
        except Exception:
            return 0

    def is_connected(self) -> bool:
        """Check if connected to Milvus"""
        return self.client is not None


# Singleton instance
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """Get singleton instance of VectorStore"""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
