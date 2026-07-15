import logging
from qdrant_client import QdrantClient
from qdrant_client.http.models import Filter, FieldCondition, MatchValue, MatchAny
from qdrant_client.models import models
from app.core.config import settings
from typing import Optional, List

COLLECTION_NAME = settings.COLLECTION_NAME
DENSE_VECTOR_NAME = "dense"
SPARSE_VECTOR_NAME = "sparse"
LATE_VECTOR_NAME = "late"


class QdrantClientWrapper:
    """
    Wrapper class for interacting with Qdrant vector database.
    Provides methods to create collection, upsert vectors, search and delete.
    """

    def __init__(self, url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY):
        self.client = QdrantClient(url=url, api_key=api_key)

    def create_collection(self, vector_size: int):
        try:
            if not self.client.collection_exists(COLLECTION_NAME):
                self.client.create_collection(
                    collection_name=COLLECTION_NAME,
                    vectors_config={
                        DENSE_VECTOR_NAME: models.VectorParams(
                            size=vector_size, distance=models.Distance.COSINE,
                            quantization_config=models.ScalarQuantization(
                                scalar=models.ScalarQuantizationConfig(
                                    type=models.ScalarType.INT8,
                                    quantile=0.99,
                                    always_ram=True
                                )
                            )
                        ),
                        LATE_VECTOR_NAME: models.VectorParams(
                            # size=64,
                            size=1024,
                            distance=models.Distance.COSINE,
                            multivector_config=models.MultiVectorConfig(comparator=models.MultiVectorComparator.MAX_SIM),
                            hnsw_config=models.HnswConfigDiff(m=0),  # Tắt HNSW do không search trực tiếp, chỉ rerank
                            quantization_config=models.ScalarQuantization(
                                scalar=models.ScalarQuantizationConfig(
                                    type=models.ScalarType.INT8,
                                    quantile=0.99,
                                    always_ram=True
                                )
                            )
                        )
                    },
                    sparse_vectors_config={
                        SPARSE_VECTOR_NAME: models.SparseVectorParams(modifier=models.Modifier.IDF)
                    },
                    # quantization_config=models.ScalarQuantizationConfig(
                    #     type=models.ScalarType.INT8,
                    #     quantile=0.99,
                    #     always_ram=True,
                    # )
                )
                logging.info(f"[Qdrant] Created collection: {COLLECTION_NAME}")
            else:
                logging.info(f"[Qdrant] Collection already exists: {COLLECTION_NAME}")
        except Exception as e:
            logging.error(f"Error creating collection: {e}")

    def upsert_vectors(self, vectors: list) -> bool:
        try:
            points = [models.PointStruct(**v) for v in vectors]
            self.client.upsert(collection_name=COLLECTION_NAME, points=points)
            return True
        except Exception as e:
            logging.exception(f"Error upserting vectors")
            return False

    def search_vectors(self, query_vector: list, top_k: int = 3, filter_obj: Optional[models.Filter] = None):
        """
        Search vectors by similarity using Qdrant.

        :param query_vector: List of floats representing the vector.
        :param top_k: Number of top results to return.
        :param filter_obj: Optional Qdrant Filter object for payload filtering.
        :return: List of search results (with payloads).
        """
        try:
            results = self.client.search(
                collection_name=COLLECTION_NAME,
                query_vector=query_vector,
                limit=top_k,
                query_filter=filter_obj,
                with_payload=True
            )
            return results
        except Exception as e:
            logging.error(f"Error searching vectors with top_k={top_k}, filter={filter_obj}: {e}")
            return []

    def delete_vectors(self, ids: list) -> bool:
        """
        Delete vectors by list of ids.
        Returns True if success, False if error.
        """
        try:
            self.client.delete(
                collection_name=COLLECTION_NAME,
                points_selector=ids
            )
            return True
        except Exception as e:
            logging.error(f"Error deleting vectors: {e}")
            return False

    def delete_vectors_by_bot_ids(self, bot_ids: list) -> bool:
        try:
            condition = models.Filter(
                must=[
                    models.FieldCondition(key="bot_id", match=models.MatchAny(any=bot_ids))
                ]
            )

            self.client.delete(
                collection_name=COLLECTION_NAME,
                points_selector=models.FilterSelector(filter=condition)
            )

            return True
        except Exception as e:
            logging.error(f"Error deleting vectors by bot_id and document_ids: {e}")
            return False

    def search_by_id(self, point_id: str):
        points = self.client.retrieve(
            collection_name=COLLECTION_NAME,
            ids=[point_id],
            with_vectors=True
        )

        return points[0] if points else None


qdrant_client = QdrantClientWrapper()
