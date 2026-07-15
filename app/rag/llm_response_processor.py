import json
import logging
import time

from partialjson.json_parser import JSONParser

from app.schemas.llm import GeminiResponse
from app.services.chunk_service import ChunkService

logger = logging.getLogger(__name__)
chunk_service = ChunkService()

TOPIC = 'topic'
TOPIC_TAG = '[TOPIC]'
CONTENT = 'content'
CONTENT_TAG = '[CONTENT]'
REFS = 'refs'
REFS_TAG = '[REFS]'
CITATION_TAG = '[CITATION]'
ERROR_TAG = '[ERROR]'
DONE_TAG = '[DONE]'
UUID_TAG = '[UUID]'

class LLMResponseProcessor:
    def __init__(self):
        self.parser = JSONParser()
        self.full_json = ""
        self.metadata = dict()

    def get_metadata(self):
        return self.metadata

    def get_json(self):
        return self.full_json

    def stream_process(self, stream, contexts, conv_uid, db):
        logger.info("Start stream processing...")
        try:
            last_topic = ""
            content_yielded_len = 0
            for chunk in stream:
                if chunk.candidates and chunk.candidates[0].content.parts:
                    text = chunk.candidates[0].content.parts[0].text or ""
                    self.full_json += text

                    try:
                        obj = self.parser.parse(self.full_json)
                    except Exception:
                        logger.exception("Failed to parse %s", self.full_json)
                        obj = None

                    if not obj: continue

                    current_topic = obj.get(TOPIC)
                    if current_topic and isinstance(current_topic, str) and current_topic != last_topic:
                        yield f"{TOPIC_TAG}{current_topic}"
                        last_topic = current_topic

                    content = obj.get(CONTENT)
                    if content and isinstance(content, str):
                        delta = content[content_yielded_len:]
                        if delta:
                            yield f"{CONTENT_TAG}{delta}"
                            content_yielded_len = len(content)

            if self.full_json:
                logger.info(f"Generated answer: {self.full_json}")
                response = GeminiResponse.model_validate_json(self.full_json)
                media_refs = []
                citations = dict()

                if hasattr(response, "refs") and response.refs and len(response.refs):
                    point_ids = [p.id for p in contexts]
                    chunks = chunk_service.get_chunks_by_point_ids(db, point_ids)
                    chunk_map = {row[0].point_id: row for row in chunks}
                    chunks = [chunk_map[pid] for pid in point_ids if pid in chunk_map]

                    for i, (chunk, document_title) in enumerate(chunks, start=1):
                        if i not in response.refs:
                            continue

                        media_refs += chunk.media_refs if chunk.media_refs and len(chunk.media_refs) else []
                        document_id = chunk.document_id
                        if document_id not in citations:
                            citations[document_id] = {
                                "id": document_id,
                                "title": document_title,
                                "pages": set(),
                            }

                        # gom page
                        if chunk.pages:
                            citations[document_id]["pages"].update(
                                int(p) for p in chunk.pages
                            )

                    if len(media_refs):
                        yield f"\n{REFS_TAG}{json.dumps(media_refs, ensure_ascii=False)}"

                final_citations = []
                for doc in citations.values():
                    final_citations.append({
                        "id": doc["id"],
                        "title": doc["title"],
                        "pages": sorted(list(doc["pages"])),
                    })
                yield CITATION_TAG + json.dumps(final_citations, ensure_ascii=False)

                scores = [[c.id, c.score if order in response.refs else 0] for order, c in enumerate(contexts, start=1)]
                self.metadata = {"scores": scores, "media_refs": media_refs}

            yield f"{UUID_TAG}{conv_uid}"
            yield DONE_TAG
        except Exception:
            yield "[ERROR]"
            logger.exception("Error process stream")
