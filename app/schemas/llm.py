from pydantic import BaseModel, Field


# class GeminiResponse(BaseModel):
#     topic: str = Field(description="Độ dài không quá 10 từ cho biết chủ đề mà người dùng đã hỏi")
#     content: str = Field(description="Trả lời cho câu hỏi mà người dùng đặt ra, câu trả lời có thể chứa các ký tự markdown để đánh dấu các từ/cụm từ quan trọng, nổi bật")
#     refs: list[int] = Field(description="Danh sách số thứ tự xác định đoạn ngữ cảnh thật sự cung cấp thông tin cho câu trả lời")
#     code: bool = Field(
#         description="Cho biết ngữ cảnh được cung cấp có thông tin hữu ích cho câu trả lời không. Trong đó, True - hữu ích, False - không hữu ích"
#     )

class GeminiResponse(BaseModel):
    topic: str = Field(description="Độ dài không quá 10 từ cho biết chủ đề mà người dùng đã hỏi")
    content: str = Field(description="Nội dung câu trả lời/câu hỏi mà bạn đưa ra, nội dung có thể chứa các ký tự markdown để đánh dấu các từ/cụm từ quan trọng, nổi bật. Với nội dung là biểu thức toán học thì viết ở dạng LaTeX, dùng công thức inline hoặc xuống dòng sao cho phù hợp.")
    refs: list[int] = Field(description="Danh sách số thứ tự xác định đoạn ngữ cảnh THẬT SỰ cung cấp thông tin cho câu trả lời.")
    code: bool = Field(
        description="Cho biết nội dung mà bạn phản hồi có dựa vào ngữ cảnh không. Trong đó, True - Có, False - Không"
    )
