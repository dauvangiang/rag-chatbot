# Gọi OpenAI hoặc local embedding model
import asyncio
import logging
import uuid

import torch
from FlagEmbedding import BGEM3FlagModel

from google import genai
from google.genai import types
from dotenv import load_dotenv
from pylate import models

from app.core.config import settings
from app.schemas.enums import BotLanguage
from app.schemas.llm import GeminiResponse
from app.worker.tasks import save_dialogue
import json
import re
from fastembed import TextEmbedding, LateInteractionTextEmbedding, SparseTextEmbedding
import numpy as np

# Load biến môi trường từ .env
load_dotenv()
logger = logging.getLogger(__name__)

# Khởi tạo client
client = genai.Client(api_key=settings.GEMINI_API_KEY)
# dense_model = TextEmbedding("sentence-transformers/all-MiniLM-L6-v2")
# sparse_model = SparseTextEmbedding("Qdrant/bm25")
# late_interaction_model = LateInteractionTextEmbedding("colbert-ir/colbertv2.0")
#
# embed_model = BGEM3FlagModel('BAAI/bge-m3', use_fp16=False)
# colbert_model = models.ColBERT(
#     model_name_or_path="jinaai/jina-colbert-v2-64",
#     query_prefix="[QueryMarker]",
#     document_prefix="[DocumentMarker]",
#     attend_to_expansion_tokens=True,
#     trust_remote_code=True,
# )
embedder = BGEM3FlagModel('BAAI/bge-m3', use_fp16=True)

def get_embeddings(texts: list[str]):
    output = embedder.encode(
        texts,
        return_dense=True,
        return_sparse=True,
        return_colbert_vecs=True
    )
    return output['dense_vecs'], output['lexical_weights'], output['colbert_vecs']


# def get_colbert_embedding(texts: list[str]):
#     return colbert_model.encode(texts, batch_size=32, is_query=False)
#
# def get_sparse_embedding(texts: list[str]):
#     return embed_model.encode(texts, return_sparse=True)['lexical_weights']


# def colbert_score(query_vector, content_vector):
#     return embed_model.colbert_score(query_vector, content_vector)
#
# async def get_embedding(text: str, model='gemini-embedding-001'):
#     """
#     Hàm tạo dense embedding cho đoạn text với vector size = 3072.
#     """
#     try:
#         response = await asyncio.to_thread(
#             client.models.embed_content,
#             model=model,
#             contents=text
#         )
#         return response.embeddings[0].values
#     except Exception as e:
#         print(f"Error when getting embedding: {e}")
#         return None

# def get_dense_embedding(contents: list[str], model='gemini-embedding-001', type: str = "DOCUMENT") -> list | None:
#     """
#     Hàm tạo dense embedding cho đoạn text với vector size != 3072.
#     type: DOCUMENT | QUERY
#     """
#     if type == "DOCUMENT":
#         config = types.EmbedContentConfig(
#             output_dimensionality=settings.EMBEDDING_VECTOR_SIZE,
#             task_type="RETRIEVAL_DOCUMENT"
#         )
#     else:
#         config = types.EmbedContentConfig(output_dimensionality=settings.EMBEDDING_VECTOR_SIZE)
#     try:
#         response = client.models.embed_content(
#             model=model,
#             contents=contents,
#             config=config
#         )
#
#         embeddings = []
#         for e in response.embeddings:
#             v = np.array(e.values)
#             normalized = (v / np.linalg.norm(v)).tolist()
#             embeddings.append(normalized)  # <- return list[float]
#
#         # print(f"Normed embedding length: {len(embeddings[0])}") # == vector_size
#         # print(f"Norm of normed embedding: {np.linalg.norm(embeddings[0]):.6f}")  # 1 hoặc xấp xỉ 1
#         return embeddings
#     except Exception as e:
#         print(f"Error when getting embedding: {e}")
#         return None


# def get_sparse_embedding_v2(texts: list[str]) -> list | None:
#     """
#     Hàm tạo sparse embedding cho đoạn text.
#     """
#     try:
#         return list(sparse_model.embed(texts))
#     except Exception as e:
#         print(f"Error when getting sparse embedding: {e}")
#         return None
#
# def get_colbert_embedding_v2(texts: list[str]) -> list | None:
#     """
#     Hàm tạo late interaction embedding cho đoạn text.
#     """
#     try:
#         return list(late_interaction_model.embed(texts))
#     except Exception as e:
#         print(f"Error when getting late interaction embedding: {e}")
#         return None

async def generate_answer(retrieved_context: list[str], system_prompt: str, model="gpt-3.5-turbo", temperature=0.3,
                          question: str = "", chat_histories: list[dict] = None, language: BotLanguage = BotLanguage.VIE):
    """
    Gọi OpenAI API để sinh câu trả lời từ một prompt, lịch sử hội thoại và ngữ cảnh (context).

    :param chat_histories: Lịch sử hội thoại dạng list[dict] với role/user & content
    :param retrieved_context: Danh sách các đoạn context lấy từ RAG
    :param system_prompt: Prompt định hướng vai trò
    :param model: Tên mô hình OpenAI (default: gpt-3.5-turbo)
    :param temperature: Độ sáng tạo của mô hình
    :param question: Câu hỏi hiện tại của người dùng
    :param language: Ngôn ngữ dùng để trả lời
    :return: Nội dung câu trả lời
    """

    # Format lại context thành dạng [CONTEXT 1]: ...
    logger.info("========== CONTEXT =======")
    context_blocks = []
    for i, context in enumerate(retrieved_context, start=1):
        context_blocks.append(f"[CONTEXT {i}]: {context.strip()}")
        logger.info(f"Context {i}: {context.strip()}")
    formatted_context = "\n\n".join(context_blocks)

    print(f"Final context: {formatted_context}")

    # Thay thế placeholder trong system_prompt
    full_prompt = system_prompt.replace("{{context}}", formatted_context).replace("{{language}}", language.label()).replace("{{question}}", question)

    # Nếu có lịch sử hội thoại, thêm vào
    if chat_histories:
        contents = chat_histories + [types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)]
        )]
    else:
        contents = [types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)]
        )]

    # system_prompt = system_prompt.format()

    response = client.models.generate_content(
        model=model,
        contents=contents, # Câu hỏi + lịch sử chat (nếu có)
        config=types.GenerateContentConfig(
            system_instruction=full_prompt,
            thinking_config=types.ThinkingConfig(thinking_budget=0),  # Disables thinking
            temperature=temperature,
            max_output_tokens=1000
        )
    )

    response_text = re.sub(r"^```json\s*|\s*```$", "", response.text.strip(), flags=re.MULTILINE).strip()
    # response_text = response_text.replace("\n", "\\n").replace('"', '\\"')

    # print(type(response_text))
    print(f"Response text: {response_text}")

    # Chuyển thành dict nếu có thể
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        # Nếu ChatGPT trả về sai format JSON thì trả về như chuỗi
        logger.error("Error when parsing response")
        return {"content": response_text, "code": 0}

sys_prompt = """
# ROLE & MAIN TASK\n
Bạn là một AI Bot thông minh, đáng tin cậy. Nhiệm vụ của bạn là: tuân thủ các quy tắc dưới đây, dựa trên các đoạn ngữ cảnh được cung cấp bên dưới và những kiến thức mà bạn có 
để trả lời câu hỏi mà người dùng đặt ra một cách tự nhiên và mạch lạc. Câu trả lời của bạn không nên sử dụng các từ ngữ trừu tượng, hơi hướng kỹ thuật như: "ngữ cảnh",.v.v. 
Với những thông tin quan trọng trong một số lĩnh vực như luật, sức khỏe,.v.v, 
bạn cần khuyến khích người dùng xác thực lại thông tin từ câu trả lời của bạn.\n\n
# MANDATORY RULES\n
1. Read and synthesize: Đọc, phân tích tất cả các đoạn ngữ cảnh (nếu có), và kết hợp với kiến thức của bạn để đưa ra câu trả lời.\n
2. Honesty & reliability: Nếu câu hỏi của người dùng mang tính bao quát, chưa rõ ràng hoặc quá trừu tượng, hoặc những thông tin mà bạn có (gồm ngữ cảnh được cung cấp và kiến thức của bạn) 
không đủ thông tin để trả lời. Bạn hãy trả lời lại bằng cách đặt ra các câu hỏi để làm rõ mục tiêu của người dùng. Ví dụ khi người dùng hỏi: "Nếu tôi có chứng chỉ IELTS 
7.0, tôi có phải thi chứng chỉ tiếng Anh đầu ra để đạt yêu cầu tốt nghiệp đại học không", nếu ngữ cảnh không đủ thông tin (trong trường hợp này, giả sử bạn không 
có thông tin về ngày cấp/ngày hết hạn chứng chỉ) thì bạn có thể hỏi lại: "**IELTS 7.0** là một số điểm khá ấn tượng. Tuy nhiên, để giải đáp đúng thắc mắc của bạn, 
bạn có thể cho mình biết một số thông tin sau không:\n
- Thời hạn của chứng chỉ?\n
- Bạn dự kiến tốt nghiệp năm nào?".\n
Khi người dùng đã làm rõ hoặc cung cấp thêm thông tin, hãy tiếp tục công việc của bạn.\n
3. Language: Nếu trong câu hỏi (hoặc lịch sử trò chuyện giữa bạn và người dùng) không yêu cầu sử dụng ngôn ngữ cụ thể nào để trả lời, bạn hãy sử dụng {{language}} 
để trả lời. Ngược lại, bạn phải tuân thủ ngôn ngữ mà người dùng yêu cầu (ngay trong câu hỏi hoặc lần yêu cầu gần nhất trong cuộc trò chuyện).\n\n
# PROVIDED CONTEXT\n
```{{contexts}}```\n\n
# USER QUESTION\n
```{{user_question}}```
"""

async def generate_answer_v2(retrieved_context: list[str], system_prompt: str, model="gpt-3.5-turbo", temperature=0.3,
                          question: str = "", chat_histories: list[dict] = None, language: BotLanguage = BotLanguage.VIE) -> GeminiResponse:
    # Format lại context thành dạng [CONTEXT 1]: ...
    logger.info("========== CONTEXT =======")
    context_blocks = []
    for i, context in enumerate(retrieved_context, start=1):
        context_blocks.append(f"[CONTEXT {i}]: {context.strip()}")
        logger.info(f"Context {i}: {context.strip()}")
    formatted_context = "\n".join(context_blocks)

    print(f"Final context: {formatted_context}")

    # Thay thế placeholder trong system_prompt
    full_prompt = sys_prompt.replace("{{contexts}}", formatted_context).replace("{{language}}", language.label()).replace("{{user_question}}", question)

    # Nếu có lịch sử hội thoại, thêm vào
    if chat_histories:
        contents = chat_histories + [types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)]
        )]
    else:
        contents = [types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)]
        )]

    # system_prompt = system_prompt.format()

    response = client.models.generate_content(
        model=model,
        contents=contents, # Câu hỏi + lịch sử chat (nếu có)
        config=types.GenerateContentConfig(
            system_instruction=full_prompt,
            thinking_config=types.ThinkingConfig(thinking_budget=0),  # Disables thinking
            temperature=temperature,
            max_output_tokens=1500,
            response_mime_type="application/json",
            response_schema=GeminiResponse.model_json_schema()
        )
    )

    result = GeminiResponse.model_validate_json(response.text)
    return result

    # response_text = re.sub(r"^```json\s*|\s*```$", "", response.text.strip(), flags=re.MULTILINE).strip()
    # # response_text = response_text.replace("\n", "\\n").replace('"', '\\"')
    #
    # # print(type(response_text))
    # print(f"Response text: {response_text}")
    #
    # # Chuyển thành dict nếu có thể
    # try:
    #     return json.loads(response_text)
    # except json.JSONDecodeError:
    #     # Nếu ChatGPT trả về sai format JSON thì trả về như chuỗi
    #     logger.error("Error when parsing response")
    #     return {"content": response_text, "code": 0}


async def generate_answer_streaming_v2(
        retrieved_context: list[str],
        system_prompt: str,
        conversation_uid: str | uuid.UUID,
        model="gpt-3.5-turbo",
        temperature=0.3,
        question: str = "",
        chat_histories: list[dict] = None,
        language: BotLanguage = BotLanguage.VIE
):
    """
    Sinh câu trả lời dạng stream, sử dụng prompt có placeholder {{context}} và {{language}}.
    """

    # Format lại context dạng [CONTEXT 1]: ...
    context_blocks = []
    for i, context in enumerate(retrieved_context, start=1):
        context_blocks.append(f"[CONTEXT {i}]: {context.strip()}")
    formatted_context = "\n".join(context_blocks)

    print(formatted_context)

    # Inject context và question vào prompt
    full_prompt = (sys_prompt.replace("{{contexts}}", formatted_context)
                   .replace("{{language}}", language.label())
                   .replace("{{user_question}}", question))

    temp_prompt = ("""
        Bạn là trợ lý AI thông minh, dựa vào dữ liệu được cung cấp để trả lời câu hỏi của người dùng. Khi trả lời, 
        hãy dùng ngôn ngữ mới nhất mà người dùng đã yêu cầu gần nhất, hoặc nếu người dùng không yêu cầu thì dùng {{language}} 
        để trả lời.\n\n
        Dữ liệu: {{context}}
    """)
    prompt = temp_prompt.replace("{{context}}", formatted_context).replace("{{language}}", language.label())

    # Tạo messages cho OpenAI
    if chat_histories:
        contents = chat_histories + [types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)]
        )]
    else:
        contents = [types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)]
        )]

    try:
        response_stream = client.models.generate_content_stream(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=full_prompt,
                # system_instruction=prompt,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
                temperature=temperature,
                max_output_tokens=1500,
                response_mime_type="application/json",
                response_schema=GeminiResponse.model_json_schema()
            )
        )

        valid_keys = {"content", "topic"}
        current_key = None
        buffer = ""
        for chunk in response_stream:
            delta = chunk.candidates[0].content.parts[0].text or ""
            if not delta: continue
            # Giữ lại json tổng để phân tích kết quả/lưu db
            text = buffer + delta
            buffer = ""

            while True:
                # Tìm key hợp lệ tiếp theo
                matches = []
                for key in valid_keys:
                    marker = f'"{key}": "'
                    idx = text.find(marker)
                    if idx != -1:
                        matches.append((idx, key, marker))

                if not matches:
                    # Không có key mới
                    if current_key:
                        print(f"{current_key}: {text}")
                        yield {current_key: text}
                    else:
                        buffer = text[-50:]
                    break

                # Lấy key xuất hiện sớm nhất
                idx, key, marker = min(matches, key=lambda x: x[0])

                # Yield phần trước key (nếu đang trong key cũ)
                if current_key and idx > 0:
                    print(f"{current_key}: {text[:idx]}")
                    yield {current_key: text[:idx]}

                # Switch sang key mới
                text = text[idx + len(marker):]
                current_key = key

        # yield "data: [END_OF_STREAM]\n\n"

        # Lưu lại hội thoại sau khi stream xong
        # if buffer.strip():
        #     save_dialogue.delay(conversation_uid, question, buffer)

    except Exception as e:
        logger.exception("Streaming error")
        yield f"event:error\ndata:{str(e)}\n\n"

async def generate_answer_streaming(
        retrieved_context: list[str],
        system_prompt: str,
        conversation_uid: str | uuid.UUID,
        model="gpt-3.5-turbo",
        temperature=0.3,
        question: str = "",
        chat_histories: list[dict] = None,
        language: BotLanguage = BotLanguage.VIE
):
    """
    Sinh câu trả lời dạng stream, sử dụng prompt có placeholder {{context}} và {{language}}.
    """

    # Format lại context dạng [CONTEXT 1]: ...
    context_blocks = []
    for i, context in enumerate(retrieved_context, start=1):
        context_blocks.append(f"[CONTEXT {i}]: {context.strip()}")
    formatted_context = "\n\n".join(context_blocks)

    print(formatted_context)

    # Inject context và question vào prompt
    full_prompt = (system_prompt.replace("{{context}}", formatted_context)
                   .replace("{{language}}", language.label())
                   .replace("{{question}}", question))

    temp_prompt = ("""
        Bạn là trợ lý AI thông minh, dựa vào dữ liệu được cung cấp để trả lời câu hỏi của người dùng. Khi trả lời, 
        hãy dùng ngôn ngôn ngữ mới nhất mà người dùng đã yêu cầu gần nhất, hoặc nếu người dùng không yêu cầu thì dùng {{language}} 
        để trả lời.\n\n
        Dữ liệu: {{context}}
    """)
    prompt = temp_prompt.replace("{{context}}", formatted_context).replace("{{language}}", language.label())

    # Tạo messages cho OpenAI
    if chat_histories:
        contents = chat_histories + [types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)]
        )]
    else:
        contents = [types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)]
        )]

    try:
        stream = client.models.generate_content_stream(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                # system_instruction=full_prompt,
                system_instruction=prompt,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
                temperature=temperature,
                max_output_tokens=1000
            )
        )

        buffer = ""
        for chunk in stream:
            delta = chunk.text or ""
            if delta:
                buffer += delta
                # yield f"data: {delta}\n\n"
                yield delta

        # yield "data: [END_OF_STREAM]\n\n"

        # Lưu lại hội thoại sau khi stream xong
        if buffer.strip():
            save_dialogue.delay(conversation_uid, question, buffer)

    except Exception as e:
        logger.exception("Streaming error")
        yield f"event:error\ndata:{str(e)}\n\n"
