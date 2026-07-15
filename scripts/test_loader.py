from qdrant_client.http.models import Filter, FieldCondition, MatchValue
from app.rag.loader import load_file
from app.rag.chunker import chunk_text
from app.rag.embedder import get_embedding
from app.rag.qdrant_client_custom import QdrantClientWrapper
from app.rag.retriever import Retriever
from app.rag.rag_pipeline import RAGPipeline
import uuid
from app.core.security import get_password_hash

# if __name__ == "__main__":
    # file_path = "samples/document_sample.pdf"
    # text = load_file(file_path)
    # print("✅ Nội dung trích xuất:")
    #
    # print(text)  # In thử 500 ký tự đầu
    #
    # chunks = chunk_text(text, model_name="gpt-3.5-turbo", top_k=3, overlap=50)
    # print(f"✅ Số chunk tạo ra: {len(chunks)}")
    #
    # client = QdrantClientWrapper()
    #
    # for i, chunk in enumerate(chunks):
    #     print(f"\n--- Chunk {i + 1} (khoảng {len(chunk)} ký tự) ---")
    #     # print(chunk)  # in 300 ký tự đầu của chunk
    #     # Gọi embedding -> save vào qdrant
    #     vector = get_embedding(chunk)
    #
    #     client.create_collection(vector_size=3072)
    #
    #     sample_vectors = [
    #         {
    #             "id": str(uuid.uuid4()),  # UUID hợp lệ
    #             "vector": vector,
    #             "payload": {
    #                 "bot_id": "bot-123",
    #                 "content": chunk
    #             }
    #         }
    #     ]
    #
    #     client.upsert_vectors(sample_vectors)



    # sample_text = "Đây là đoạn văn bản mẫu cần tạo embedding."
    # vector = get_embedding(sample_text)
    # print(f"Embedding vector: {vector}")
    # print(f"Embedding vector length: {len(vector)}")
    #
    # client = QdrantClientWrapper()
    # client.create_collection(vector_size=3072)
    #
    # sample_vectors = [
    #     {
    #         "id": str(uuid.uuid4()),  # UUID hợp lệ
    #         "vector": vector,
    #         "payload": {
    #             "bot_id": "bot-123",
    #             "content": "Example chunk 1"
    #         }
    #     }
    # ]

    # client.upsert_vectors(sample_vectors)

    # ✅ Tạo Filter đúng chuẩn Qdrant
    # filter_obj = Filter(
    #     must=[
    #         FieldCondition(
    #             key="bot_id",
    #             match=MatchValue(value="bot-123")
    #         )
    #     ]
    # )
    #
    # results = client.search_vectors(query_vector=vector, top_k=3, filter_obj=filter_obj)
    # print("✅ Search results:")
    # for r in results:
    #     print(r)

#     Từ câu hỏi -> embedding
#     pipeline = RAGPipeline()
#     question = ("API POST /api/home-screen-wallpaper-commands/ dùng để làm gì")
#     answer = pipeline.run(question, "b4c5b39d-aad1-4017-be0a-6603131eed5c", 12)
#     print(answer)

