import uuid
from typing import List
import asyncio

from sqlalchemy.orm import Session

from app.core.database import get_db, SessionLocal
from app.rag import embedder
from qdrant_client.http.models import Filter, FieldCondition, MatchValue, ScoredPoint, models, SparseVector
import logging
from app.core.config import settings
from app.services.chunk_service import ChunkService

logger = logging.getLogger(__name__)
chunk_service = ChunkService()

def _get_db() -> Session:
    return SessionLocal()


class Retriever:
    def __init__(self, client, async_client=None):
        self.client = client  # sync
        self.async_client = async_client  # optional async


    async def retrieve_v3(self, query: str, bot_id: int):
        """
        Hybrid search: Lấy các chunk phù hợp nhất trong Qdrant cho truy vấn `query` của bot `bot_id`.
        """
        # ----- embedding câu truy vấn để so sánh với data trong qdrant -----
        # db = _get_db()
        logger.info("Embedding...")
        dense_, sparse_, colbert_ = embedder.get_embeddings([query])

        dense_query = dense_[0].tolist()
        if dense_query is None or len(dense_query) == 0:
            logger.warning("Embedding dense failed, return empty list")
            return []

        if sparse_[0] is None or len(sparse_[0]) == 0:
            logger.warning("Embedding sparse failed, return empty list")
            return []

        late_query = colbert_[0].tolist()
        if late_query is None or len(late_query) == 0:
            logger.warning("Embedding late interaction failed, return empty list")
            return []

        filter_obj = Filter(must=[FieldCondition(key="bot_id", match=MatchValue(value=bot_id))])

        # ----- Truy vấn qdrant -----
        candidate_prefetch = [
            models.Prefetch(
                query=dense_query,
                using="dense",
                limit=100,
                filter=filter_obj,
                score_threshold=settings.SCORE_THRESHOLD
            ),
            models.Prefetch(
                query=models.SparseVector(
                    indices=[int(k) for k in sparse_[0].keys()],
                    values=[float(v) for v in sparse_[0].values()]
                ),
                using="sparse",
                limit=100,
                filter=filter_obj,
            ),
        ]

        try:
            if self.async_client:
                logger.info("Trying to retrieve from async client")
                result = await self.async_client.query_points(
                    collection_name=settings.COLLECTION_NAME,
                    prefetch=[
                        models.Prefetch(
                            prefetch=candidate_prefetch,
                            query=models.FusionQuery(fusion=models.Fusion.RRF),
                            limit=100,
                        )
                    ],
                    query=late_query,
                    using="late",
                    with_payload=True,
                    limit=settings.TOP_K,
                    query_filter=filter_obj,
                )

                # point_ids = [p.id for p in result.points]
                # return chunk_service.get_chunks_by_point_ids(db, point_ids)
                return result.points

                # TODO: Phần này cho rerank thủ công
                # chunk_contents = [chunk.content for chunk in chunks]
                #
                # query_colbert = query_out['colbert_vecs'][0]
                # chunk_colberts = embedding(chunk_contents, dense=False, sparse=False, colbert=True)['colbert_vecs']
                #
                # hits = []
                # for i, hit in enumerate(result.points):
                #     score = colbert_score(query_colbert, chunk_colberts[i]).item()
                #     hit.score = score
                #     hits.append(hit)
                #
                # # Sắp xếp lại danh sách các đối tượng 'hit' dựa trên score mới
                # hits.sort(key=lambda x: x.score, reverse=True)
                #
                # chunk_map = {chunk.point_id: chunk for chunk in chunks}
                # final = []
                # for hit in hits[:top_k]:
                #     if hit.id in chunk_map:
                #         chunk = chunk_map[hit.id]
                #         setattr(chunk, 'rerank_score', hit.score)
                #         final.append(chunk)
                #
                # return final

            else:
                logger.info("Trying to retrieve from client")
                loop = asyncio.get_running_loop()
                results = await loop.run_in_executor(
                    None,
                    self.client.search_vectors,
                    dense_query[0],
                    settings.TOP_K,
                    filter_obj,
                )
                return results
        except Exception as e:
            logger.exception("Qdrant search failed: %s", e)
            return []
