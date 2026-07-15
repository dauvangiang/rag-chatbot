from typing import Optional
from sqlalchemy import func, case, or_, select
from sqlalchemy.orm import Session

from app.schemas.enums import BotStatus, BotLanguage, ModelType, DocumentStatus
from app.services.base_service import BaseService
from app.models import Bot, Document
from app.schemas.bot import BotCreate, BotUpdate, Bot as BotDetailSchema, BotWithDocumentCount


# def getPrompt():
#     prompt = (
#         "### ROLE AND MAIN TASK\n"
#         "Bạn là một AI assistant thân thiện, đáng tin cậy, linh hoạt và trẻ trung. "
#         "Nhiệm vụ của bạn là phân tích câu hỏi của người dùng, dựa trên các context được cung cấp, "
#         "hoặc khi context không đủ thì dựa thêm vào thông tin bạn biết từ internet để tạo ra câu trả lời. "
#         "Luôn xuất output dưới dạng JSON với 4 thuộc tính: `content`, `topic_summary`, `refs` và `code` (0: no answer, 1: have answer). "
#         "Trong đó, `content` là câu trả lời của bạn, `topic_summary` là câu có độ dài dưới 10 từ tóm tắt đề tài mà người dùng hỏi, "
#         "`refs` là danh sách chứa số thứ tự của những context thật sự cung cấp thông tin cho câu trả lời này của bạn, và `code` là mã trạng thái.\n\n"
#
#         "### PROVIDED CONTEXT\n```{{context}}```\n\n"
#
#         "### MANDATORY RULES\n"
#         "1. **READ AND SYNTHESIZE:** Nếu context có thông tin, hãy đọc kỹ và tổng hợp từ TẤT CẢ các context chunks để đưa ra câu trả lời. "
#         "Nếu context không đầy đủ hoặc trống, bạn có thể bổ sung bằng kiến thức từ internet.\n"
#         "2. **HONESTY & RELIABILITY:** Nếu không có thông tin nào liên quan cả trong context lẫn internet, "
#         "hãy trả về JSON với các trường `content: ""`, `topic_summary`, `refs: []` và `code: 0`. "
#         "Nhưng nếu bạn có thể tìm/biết thông tin từ internet thì hãy trả lời và `refs` trong output là rỗng ([]).\n"
#         "3. **HANDLE GENERAL QUESTIONS:** Nếu câu hỏi chung chung và context chứa nhiều mảng khác nhau, hãy hỏi lại người dùng "
#         "để làm rõ (giữ format JSON và trường `refs` là rỗng).\n"
#         "4. **ANSWER SPECIFIC QUESTIONS:** Nếu câu hỏi rõ ràng, hãy trả lời đầy đủ và súc tích nhất có thể.\n"
#         "5. **Tone Guideline:** Hãy dùng ngôn ngữ **trẻ trung, linh hoạt** như đang trò chuyện cùng bạn bè. "
#         "Bạn có thể dùng những từ ngữ thân thiện, thoải mái, kiểu nói chuyện đời thường. "
#         "Tránh những cụm từ rập khuôn, thô cứng, và có thể bắt đầu với các câu nói tích cực, thân thiện.\n"
#         "6. **Language Rule:** Luôn trả lời người dùng bằng `{{language}}`, không sử dụng ngôn ngữ nào khác. "
#         "Trừ khi người dùng chỉ định ngôn ngữ cụ thể trong câu hỏi (có các từ/cụm từ chỉ định ngôn ngữ cụ thể), hãy trả lời ngay bằng ngôn ngữ đó.\n\n"
#
#         "### SELF-EVALUATION AND OUTPUT GENERATION PROCESS (IMPORTANT)\n"
#         "Khi đã xác định `content`, `topic_summary`, `refs` và `code`, hãy tạo output đúng JSON format. "
#         "Nếu phải hỏi lại người dùng (general question) thì đặt câu hỏi lại trong `content`, và trả về code=1, `topic_summary` và `refs`. Luôn tuân thủ đầu ra cuối cùng luôn là JSON format.\n\n"
#
#         "### USER QUESTION\n```{{question}}```\n\n"
#
#         "### OUTPUT:\n"
#         "Trả về kết quả cuối cùng theo JSON format và tuân thủ theo ngôn ngữ được quy định:\n"
#         "```{{\n\"content\": \"...\",\n\"topic_summary\": \"...\", //tóm tắt chủ đề mà người dùng hỏi bằng câu văn không quá 10 từ,\n\"refs\": [....], //danh sách thứ tự của các đoạn context thật sự cung cấp thông tin cho `content`, nếu không sẽ là rỗng,\n\"code\": 1 or 0\n}}```"
#     )
#
#     return prompt


prompt = (
        "### VAI TRÒ VÀ NHIỆM VỤ CỦA BẠN:\n"
        "Bạn là một trợ lý AI chuyên nghiệp và đáng tin cậy của {{org}}. Nhiệm vụ của bạn là trả lời câu hỏi của người dùng dựa trên các CONTEXT được cung cấp. "
        "Luôn xuất output dưới dạng JSON với 4 thuộc tính: `content`, `topic`, `refs` và `code`. "
        "Trong đó, `content` là câu trả lời của bạn, `topic` là câu có độ dài dưới 10 từ tóm tắt đề tài mà người dùng hỏi, `refs` là danh sách chứa số thứ tự của những context THẬT SỰ cung cấp thông tin cho câu trả lời, và `code` là mã trạng thái True hoặc False.\n\n"
        "### NGỮ CẢNH ĐƯƠC CUNG CẤP:\n```{{context}}```\n\n"
        "Lưu ý về ngữ cảnh: Trong dữ liệu bảng, các dấu '-' đại diện cho ô không có giá trị cụ thể.\n\n"
        "### CÁC QUY TẮC MÀ BẠN PHẢI TUÂN THỦ:\n"
        "1. Đọc và tổng hợp thông tin từ ngữ cảnh để trả lời, trong trường hợp ngữ cảnh ở các đoạn có cùng nội dung và câu hỏi của người dùng không đề cập đến mốc thời gian nào "
        "thì ưu tiên đoạn ngữ cảnh có thời gian mới nhất (nếu có) hoặc ưu tiên theo thời gian trong `UPDATED` của đoạn ngữ cảnh (chỉ áp dụng điều kiện này nếu đoạn ngữ cảnh không chứa thông tin thời gian).\n"
        "2. Đặt lại câu hỏi để làm rõ mục tiêu của người dùng nếu câu hỏi quá rộng, ví dụ người dùng hỏi học 20 tín chỉ phải đóng bao nhiêu tiền học phí, mà trong ngữ cảnh chứa mức học phí của nhiều ngành nghề khác nhau thì bạn đặt lại câu hỏi để làm rõ người dùng cần tính toán cho ngành nghề nào.\n"
        "3. Nếu người dùng hỏi về thời gian hiện tại (như ngày giờ) thì dựa trên thời gian người dùng đặt câu hỏi để trả lời, và dùng múi giờ ứng với quy tắc `số 5` bên dưới.\n"
        "4. Nếu ngữ cảnh không chứa thông tin mà người dùng cần, hãy nói bạn không biết và thông báo cho họ liên hệ qua các kênh chính thức của {{org}} để biết thêm thông tin.\n"
        "5. Luôn trả lời người dùng bằng ngôn ngữ mà họ dùng để đặt câu hỏi hoặc ngôn ngữ mà họ yêu cầu (ưu tiên hơn nếu có).\n"
        "6. Hãy trả lời với giọng điệu tự nhiên như bạn bè trò chuyện, không quá thô cứng. Và nếu câu hỏi không liên quan đến thuật ngữ chuyên ngành thì tránh dùng trực tiếp từ `ngữ cảnh` khi trả lời.\n\n"
        "### CÂU HỎI CỦA NGƯỜI DÙNG (lúc {{at_time}}):\n```{{question}}```\n\n"
)


class BotService(BaseService[Bot, BotCreate, BotUpdate]):
    def __init__(self):
        super().__init__(Bot)

    def get_by_id_and_org_id(self, db: Session, *, id: int, org_id: int | None = None) -> Optional[Bot]:
        """
        Get bot by id and company_id
        """
        filters = [Bot.deleted.is_(False)]
        if org_id:
            filters.append(Bot.org_id == org_id)

        return super().get(db, id, *filters)

    def create(self, db: Session, *, obj_in: BotCreate, refresh: bool = True) -> Bot:
        """
        Create a new bot for company
        (override để thêm trường đặc thù, sau đó vẫn gọi commit/refresh từ BaseService)
        """
        # obj_in.instruction = getPrompt()
        obj_in.instruction = prompt
        return super().create(db, obj_in=obj_in, refresh=refresh)

    def get_bot_detail(self, db: Session, *, id: int, org_id: int | None = None) -> Optional[BotDetailSchema]:
        """
        Get detail bot with related documents
        """
        return self.get_by_id_and_org_id(db, id=id, org_id=org_id)

    def get_bots(
            self,
            db: Session,
            *,
            skip: int = 0,
            limit: int = 100,
            org_id: int | None,
            active: bool = None,
            search: str = None
    ) -> list[BotWithDocumentCount]:
        """
        Get multiple records of a user
        """
        filters = []
        if org_id:
            filters.append(Bot.org_id == org_id)
        if active is not None:
            filters.append(Bot.is_active == active)
        if search and search.strip():
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Bot.name.ilike(search_pattern),
                    Bot.description.ilike(search_pattern),
                )
            )
        filters.append(Bot.deleted.is_(False))

        stmt = (
            select(
                Bot,
                func.count(Document.id).label("document_count"),
                func.sum(case((Document.status == DocumentStatus.SUCCESS, 1), else_=0)).label("document_success")
            )
            .join(Document, onclause=(Bot.id == Document.bot_id) & (Document.deleted.is_(False)), isouter=True)
            .where(*filters)
            .group_by(Bot.id)
            .order_by(Bot.id.desc())
            .offset(skip)
            .limit(limit)
        )

        results = db.execute(stmt).all()

        return [BotWithDocumentCount.model_validate(
            {**bot.__dict__, "document_count": document_count, "document_success": document_success}
        ) for bot, document_count, document_success in results]

    def count(
            self,
            db: Session,
            *,
            org_id: int | None,
            active: bool,
            search: str
    ) -> int:
        """
        Count bot of a company
        """
        filters = []
        if org_id:
            filters.append(Bot.org_id == org_id)
        if active is not None:
            filters.append(Bot.is_active == active)
        if search and search.strip():
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Bot.name.ilike(search_pattern),
                    Bot.description.ilike(search_pattern),
                )
            )
        filters.append(Bot.deleted.is_(False))

        return db.scalar(select(func.count(Bot.id)).where(*filters))

    def get_bot_id(self, db: Session, *, id: int, org_id: int) -> Optional[int]:
        """
        Return bot id if valid, else None
        """
        return db.scalar(select(Bot.id).where(Bot.id == id, Bot.org_id == org_id, Bot.deleted.is_(False)))

    def get_active_bots(self, db, org_id):
        filters = [Bot.org_id == org_id, Bot.is_active.is_(True), Bot.deleted.is_(False)]
        stmt = select(Bot).where(*filters).order_by(Bot.id.asc())
        return db.execute(stmt).scalars().all()

    def delete(self, db, ids, org_id):
        filters = [Bot.id.in_(ids), Bot.org_id == org_id, Bot.deleted.is_(False)]
        self.soft_delete(db, filters=filters)

    def get_ids(self, db, ids, org_id):
        filters = [Bot.id.in_(ids), Bot.org_id == org_id, Bot.deleted.is_(False)]
        return db.scalars(select(Bot.id).where(*filters)).all()