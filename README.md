# Chatbot & RAG Engine Backend

Hệ thống Backend cho ứng dụng Chatbot AI sử dụng kiến trúc **RAG (Retrieval-Augmented Generation)**. Dự án kết hợp Hybrid Search, Re-ranking và Vector Database nhằm nâng cao chất lượng truy xuất và sinh câu trả lời.

Dự án được xây dựng với mục tiêu cung cấp nền tảng có khả năng:
- Phân tích và lập chỉ mục tài liệu từ nhiều định dạng
- Truy xuất ngữ cảnh bằng Hybrid Search kết hợp Dense, Sparse và ColBERT
- Sinh câu trả lời dựa trên LLM với dữ liệu nội bộ
- Trực quan hóa kết quả bằng hình ảnh
- Hỗ trợ nhiều tổ chức, nhiều bot và xử lý bất đồng bộ

---

## Kiến trúc hệ thống

### 1. Quy trình upload và xử lý dữ liệu
![Quy trình upload và xử lý dữ liệu](images/data_ingestion_processing_flow.png)

### 2. Quy trình xử lý truy vấn
![Quy trình xử lý truy vấn](images/retrieval_gen_flow.png)

---

## Demo
![Demo 1](images/response_1.png)
![Demo 2](images/response_2.png)

## Lĩnh vực ứng dụng
`FastAPI` | `Retrieval-Augmented Generation (RAG)` | `Hybrid Search (Dense/Sparse/ColBERT)` | `Vector Database (Qdrant)` | `Re-ranking` | `Celery Background Tasks` | `Large Language Models (LLM)` | `Gemini AI` | `Multi-tenancy`

---

## Công nghệ sử dụng

| Tầng công nghệ | Công nghệ / Thư viện tiêu biểu |
| :--- | :--- |
| **Web Framework** | FastAPI (ASGI, Async/Await), Uvicorn |
| **Cơ sở dữ liệu** | PostgreSQL (SQLAlchemy 2.0 ORM, Alembic Migrations) |
| **Vector Database** | Qdrant (qdrant-client) |
| **Tác vụ nền & Cache** | Celery, Redis |
| **AI / NLP & RAG** | FlagEmbedding (BGE-M3), FastEmbed, PyLate, Tiktoken |
| **Xử lý tài liệu** | Unstructured, pdfplumber, pdf2image, python-docx |
| **Deep Learning Engine** | PyTorch, Transformers |
| **Lưu trữ đám mây** | AWS S3 / Compatible (boto3) |

---

## Tính năng chính

### 1. Hệ thống RAG
- **Độc lập và linh hoạt**: Quy trình RAG được thiết kế và quản lý thủ công (custom pipeline) giúp tối ưu hóa hiệu năng và khả năng kiểm soát luồng xử lý.
- **Tải lên & Phân tích tài liệu**: Phân tách văn bản từ nhiều định dạng như PDF, DOCX, Markdown, Text thông qua thư viện **Unstructured**.
- **Phân đoạn văn bản**: Hỗ trợ chunking động theo kích thước và độ trùng lặp (overlap) tùy chỉnh nhằm bảo toàn ngữ cảnh tốt nhất.
- **Local Embedding**: Sử dụng mô hình cục bộ **BGE-M3** (`BAAI/bge-m3`) để sinh đồng thời cả dense, sparse và late-interaction vectors.

### 2. Tìm kiếm Kết hợp & Tái sắp xếp (Hybrid Search & Re-rank)
- **Qdrant Vector DB**: Tích hợp cơ chế tìm kiếm lai (Hybrid Search) nâng cao chạy trực tiếp trên Qdrant:
  - **Dense Search**: So khớp độ tương đồng ngữ cảnh (Dense Vector).
  - **Sparse Search**: Tìm kiếm từ khóa hiệu năng cao (Sparse Vector).
  - **Reciprocal Rank Fusion (RRF)**: Kết hợp kết quả từ Dense và Sparse Search.
  - **Late-Interaction Re-ranking**: Sử dụng biểu diễn **ColBERT** từ BGE-M3 để chấm điểm và tái sắp xếp (Re-rank) kết quả, tăng tối đa độ chính xác của ngữ cảnh truy vấn.
- **Relational DB**: Sử dụng PostgreSQL quản lý thông tin tổ chức, người dùng, cấu hình bot, lịch sử hội thoại và tin nhắn.

### 3. Tương tác AI & Trò chuyện thời gian thực
- **Quản lý đa Bot (Multi-bot)**: Khởi tạo nhiều trợ lý ảo với các prompt hướng dẫn (instruction) khác nhau, phục vụ riêng cho từng phòng ban hoặc khách hàng.
- **Phản hồi dạng Streaming**: Tích hợp luồng phản hồi thời gian thực qua **SSE (Server-Sent Events)** giúp tạo trải nghiệm trò chuyện mượt mà.
- **Tích hợp LLM**: Hỗ trợ tương tác trực tiếp với mô hình Gemini AI để sinh câu trả lời dựa trên ngữ cảnh đã qua Re-rank.

### 4. Quản trị hệ thống
- **Phân cấp Tổ chức**: Hỗ trợ mô hình công ty (companies) - người dùng (users) - bots giúp dễ dàng tích hợp và mở rộng.
- **Bảo mật**: Xác thực và phân quyền dựa trên JSON Web Token (JWT).
- **Rate Limiting & Middleware**: Hệ thống tự động giới hạn tần suất yêu cầu (Rate Limiting) bằng Redis và ghi log chi tiết (Logging Middleware).

### 5. Xử lý tác vụ bất đồng bộ
- Chuyển các tác vụ tiêu tốn tài nguyên như đọc file, phân tích tài liệu, sinh vector embeddings và đồng bộ dữ liệu vào **Celery Worker**.

---

## Hướng dẫn khởi chạy nhanh


### 1. Cài đặt môi trường
Tạo file cấu hình môi trường từ file `env` mẫu trong dự án:
```bash
# Cài đặt các thư viện lõi
pip install -r requirements.txt

# Cài đặt các thư viện AI/ML & OCR
pip install -r requirements-ml.txt
```

### 2. Khởi tạo Cơ sở dữ liệu
Sử dụng Alembic để cập nhật hoặc tạo cấu trúc bảng trên Database:
```bash
# Tạo bản Migration mới
alembic revision --autogenerate -m "Initial migration"

# Nâng cấp cấu trúc Database lên phiên bản mới nhất
alembic upgrade head

# Khởi tạo dữ liệu mẫu / Tài khoản quản trị ban đầu
python -m scripts.init_db
```

### 3. Chạy Celery Worker
Mở một terminal riêng và chạy worker để xử lý các tiến trình nền:
```bash
celery -A app.core.celery.celery_app worker --queues=default --pool=threads --concurrency=4 --loglevel=INFO
```

### 4. Khởi chạy API Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Sau khi chạy, có thể truy cập tài liệu API tự động tại:
- Swagger UI: `http://localhost:8000/api/v1/docs`
