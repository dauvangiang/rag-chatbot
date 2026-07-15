import io
import time

from fastapi import UploadFile
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnableLambda
from langchain_core.output_parsers import JsonOutputParser
from operator import itemgetter
from dotenv import load_dotenv
import os, logging, json

from unstructured.partition.html import partition_html
from unstructured.partition.md import partition_md
from unstructured.partition.auto import partition
from unstructured.documents.elements import ElementType
from pathlib import Path
from app.core.config import settings
from pdf2image import convert_from_path

from app.storage.storage_service import get_storage

log = logging.getLogger(__name__)

guide = '''
  {
    "titleId": f9c914bbe5fe7cce8avjfkdkdkdkdkd,
    "title": "Tài liệu ôn tập", //Tên tài liệu
    "content": "",
    "children": [
        {
            "titleId": "f9c914bbe5fe7cce8abde153f607eaea", //ID duy nhất
            "title": "Chương 1: Giới thiệu về Lập trình hướng đối tượng",
            "content": "",
            "children": [
                {
                    "titleId": "ab2c809cc6f2cd1f114dd9fddbdae7b2",
                    "title": "1.1. Khái niệm cơ bản",
                    "content": "",
                    "children": [
                        {
                            "titleId": "b733d164cde1383eb28bbe4c59316a52",
                            "title": "1.1.1. Tính đóng gói (Encapsulation)",
                            "content": "",
                            "children": []
                        },
                        {
                            "titleId": "b30dc5276f6ca1380c3b57c0102127ea",
                            "title": "1.1.2. Tính thừa kế (Inheritance)",
                            "content": "",
                            "children": []
                        }
                    ]
                },
                {
                    "titleId": "c1d5a4449713cf436eead4a8daa4dbd4",
                    "title": "1.2. Lợi ích của OOP",
                    "content": "",
                    "children": []
                }
            ]
        },
        {
            "titleId": "b6798fbfc64e0ae5d67b04cb44f3a15a",
            "title": "Chương 2: Các ngôn ngữ lập trình hỗ trợ OOP",
            "content": "",
            "children": [
                {
                    "titleId": "146b463d45027036347b0458e8145fa8",
                    "title": "2.2. C++",
                    "content": "",
                    "children": []
                }
            ]
        },
        {
            "titleId": "a689649acc0d84b53319f408cb8bce62",
            "title": "Chương 3: Kết luận",
            "content": "",
            "children": []
        }
    ]
  }
'''

guide_v2 = '''
  {
    "titleId": f9c914bbe5fe7cce8avjfkdkdkdkdkd,
    "title": "Tài liệu ôn tập", //Tên tài liệu
    "content": "",
    "page_number": -1, //Phần tử gốc nên để page_number là -1
    "children": [
        {
            "titleId": "f9c914bbe5fe7cce8abde153f607eaea", //ID duy nhất
            "title": "Chương 1: Giới thiệu về Lập trình hướng đối tượng",
            "content": "",
            "page_number": 1, //Trang hiện tại của titleId tương ứng
            "children": [
                {
                    "titleId": "ab2c809cc6f2cd1f114dd9fddbdae7b2",
                    "title": "1.1. Khái niệm cơ bản",
                    "content": "",
                    "page_number": 1, //page_number tương ứng
                    "children": [
                        {
                            "titleId": "b733d164cde1383eb28bbe4c59316a52",
                            "title": "1.1.1. Tính đóng gói (Encapsulation)",
                            "content": "",
                            "page_number": 1,
                            "children": []
                        },
                        {
                            "titleId": "b30dc5276f6ca1380c3b57c0102127ea",
                            "title": "1.1.2. Tính thừa kế (Inheritance)",
                            "content": "",
                            "page_number": 2, //page_number tương ứng
                            "children": []
                        }
                    ]
                },
                {
                    "titleId": "c1d5a4449713cf436eead4a8daa4dbd4",
                    "title": "1.2. Lợi ích của OOP",
                    "content": "",
                    "page_number": 3,
                    "children": []
                }
            ]
        },
        {
            "titleId": "b6798fbfc64e0ae5d67b04cb44f3a15a",
            "title": "Chương 2: Các ngôn ngữ lập trình hỗ trợ OOP",
            "content": "",
            "page": 3,
            "children": [
                {
                    "titleId": "146b463d45027036347b0458e8145fa8",
                    "title": "2.2. C++",
                    "content": "",
                    "page_number": 4,
                    "children": []
                }
            ]
        },
        {
            "titleId": "a689649acc0d84b53319f408cb8bce62",
            "title": "Chương 3: Kết luận",
            "content": "",
            "page_number": 5,
            "children": []
        }
    ]
  }
'''

load_dotenv()

def format_prompt(raw_data):
    prompt = (
        """
        Bạn là một trợ lý thông minh chuyên cấu trúc, phân cấp lại dữ liệu tiếng Việt.\n
        Bạn được cung cấp dữ liệu là tập các tiêu đề có trong tài liệu DOCX hoặc PDF với cấu trúc ban đầu giống như 1 dictionary trong python, trong đó:\n
            - Key: Mỗi key là một ID duy nhất giúp phân biệt các tiêu đề.\n
            - Value: Mỗi value là một danh sách gồm 2 phần tử. Trong đó phần tử thứ nhất là chuỗi nội dung tiêu đề, phần tử thứ 2 là trang (page_number) trong tài liệu chứa tiêu đề đó.\n
        Lưu ý rằng các tiêu đề có thể được đánh hoặc không đánh số đề mục, nếu được đánh đề mục thì có thể là số, chữ cái hoặc số la mã, ví dụ như '1', '1.2.1', 'a', 'II', 'A',...
        """
        f"Nhiệm vụ của bạn là phân tích, đánh giá tập dữ liệu được cung cấp và chuyển dữ liệu đó thành dữ liệu đầu ra có cấu trúc như sau: ```{guide_v2}```.\n"
        """
        Trong đó:\n
            - titleId: ID duy nhất của mỗi đề mục, với titleId đầu tiên thì title tương ứng là tên của tài liệu.
            - title: Tên/nội dung của đề mục.
            - content: Nội dung thuộc đề mục, luôn để giá trị trống.
            - page_number: Kiểu số nguyên, là trang trong tài liệu được cung cấp.
            - children: Danh sách các đề mục con, rỗng nếu không có đề mục con.
        """
        """
        Tiêu chí dùng để đánh giá và cấu trúc lại dữ liệu có thể gồm:\n
            - Số trang (page_number)
            - Cách phân cấp đề mục
            - Sự liên quan giữa các đề mục
        """
        f"Dữ liệu cần cấu trúc lại như sau: ```{raw_data}``` và định dạng đầu ra mong đợi là dạng json, không gồm bất kỳ giải thích hay mô tả nào khác ngoài kết quả chính xác: ```<Câu trả lời>```"
    )

    return {"prompt": prompt}


def build_chain() -> dict:
    api_key = settings.GEMINI_API_KEY
    model = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0, api_key=api_key)
    chain = (
            RunnableLambda(format_prompt)
            | itemgetter('prompt')
            | model
            | JsonOutputParser()  # Parse response thành kiểu DICT
    )
    return chain


def restructure(raw_data) -> dict:
    chain = build_chain()
    return chain.invoke(raw_data)


class Chunk:
    def __init__(self, title_id=None, title="", content="", image_paths=None, pages:set[int]=None):
        self.title_id = title_id
        self.title = title
        self.content = content
        self.image_paths: set = image_paths
        self.pages: set = pages

    def get_pages_list(self) -> list[int]:
        if self.pages is None:
            return []
        return list(self.pages)

    def get_image_paths_list(self) -> list[str]:
        if self.image_paths is None:
            return []
        return list(self.image_paths)

    def add_image_path(self, path):
        if path is None:
            return
        if self.image_paths is None:
            self.image_paths = set()
        self.image_paths.add(path)

    def add_page_ref(self, page):
        if page is None or page < 1:
            return
        if self.pages is None:
            self.pages = set()
        self.pages.add(page)

    def to_dict(self):
        """
        Chuyển đối tượng Chunk thành một dictionary để có thể JSON hóa.
        Set phải được chuyển thành list vì JSON không hỗ trợ kiểu set.
        """
        return {
            "title_id": self.title_id,
            "title": self.title,
            "content": self.content,
            "image_paths": [] if self.image_paths is None else list(self.image_paths),
            "pages": [] if self.pages is None else list(self.pages),
        }


def merge_content(node, chunks, depth=0):
    """
    Sau khi nhận respone cấu trúc lại đề mục từ ChatGPT, gọi hàm này để set lại content ứng với từng đề mục
    Tham số:
    - node: Dạng { 'title': <title>, 'content': <Nội dung của node hiện tại>, 'pages': <List các trang trong tài liệu liên quan đến content>, 'image_paths': <danh sách các đường dẫn ảnh liên quan>, 'childen': <List các node con> } //Xem cấu trúc của `GUIDE` ở trên
    - chunks: DICT với key (title_id) và value (Chunk)
    """
    # fallback nếu là gốc và không có node con => tạo children từ list chunks
    if depth == 0 and not node.get("children"):
        node["children"] = []
        for title_id, chunk in chunks.items():
            # Tránh lặp lại chính node gốc nếu titleId trùng
            if title_id == node.get("titleId"):
                continue

            new_node = {
                "titleId": title_id,
                "title": chunk.title if hasattr(chunk, 'title') else "",
                "content": chunk.content,
                "pages": chunk.get_pages_list(),
                "image_paths": chunk.get_image_paths_list(),
                "children": []
            }
            node["children"].append(new_node)
        return  # Xử lý xong fallback thì dừng

    if depth != 0:  # Không xét đề mục đầu tiên (tên file/đề mục level 0)
        chunk = chunks.get(node["titleId"])
        if chunk:
            node["content"] = chunk.content
            node["image_paths"] = chunk.get_image_paths_list()
            node["pages"] = chunk.get_pages_list()

    children = node.get("children", [])
    if not children:  # Dừng khi children rỗng (duyệt đến đề mục cấp thấp nhất)
        return

    depth += 1
    for child in children:
        merge_content(child, chunks, depth)


def handle_crop_image(file_path, element, des_path):
    coordinates = getattr(element.metadata, "coordinates", None)
    if coordinates:
        crop_and_save_image(
            file_path, des_path,
            points=coordinates.points,
            layout_w=coordinates.system.width, layout_h=coordinates.system.height,
            page_number=getattr(element.metadata, "page_number", None)
        )
        return des_path
    return None

def crop_and_save_image(pdf_path, des_path, *, points, layout_w, layout_h, page_number, image_format="JPEG", is_save_page=False, page_path=None):
    """
    Hàm cát ảnh theo tọa đọ cho trước từ 1 trang trong file pdf
    Args:
        pdf_path: Đường dẫn file pdf
        des_path: Nơi lưu ảnh kết quả
        points: Danh sách chứa tọa độ 4 điểm theo px: top-left, bottom-left, bottom-right, top-right
        layout_w: Chiều rộng bố cục page
        layout_h: Chiều cao bố cục page
        page_number: Trang dùng dể cắt ảnh
        image_format: Định dạng ảnh sẽ lưu
        is_save_page: Cho biết có lưu lại ảnh của trang này không
        page_path: Đường dẫn lưu ảnh của trang này nếu cho phép lưu
    """
    dpi = min(round(layout_w/8.27), round(layout_h/11.69))
    pages = convert_from_path(
        pdf_path,
        dpi=dpi,
        first_page=page_number,
        last_page=page_number
    )
    image = pages[0] # Nếu cần lưu ảnh của page thì thêm dòng: image.save(path, "JPEG")
    if is_save_page and page_path:
        image.save(page_path, format=image_format)
        log.info(f"Page image save success: {page_path}")

    # Đảm bảo point là một list các list
    if isinstance(points, tuple):
        points = list(points)
    if isinstance(points[0], tuple):
        points = [list(p) for p in points]

    # Tăng/giảm các cạnh 30px
    padding = 20
    points[0][0] -= padding
    points[0][1] -= padding
    points[1][0] -= padding
    points[1][1] += padding
    points[2][0] += padding
    points[2][1] += padding
    points[3][0] += padding
    points[3][1] -= padding

    # Tách danh sách x và y
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]

    # Crop box: (left, top, right, bottom)
    left = min(xs)
    top = min(ys)
    right = max(xs)
    bottom = max(ys)

    # Crop vùng ảnh và lưu
    cropped = image.crop((left, top, right, bottom))

    byte_arr = io.BytesIO()
    cropped.save(byte_arr, format=image_format)
    byte_arr.seek(0)  # Quay lại đầu luồng dữ liệu
    file = UploadFile(
        file=byte_arr,
        filename=str(des_path)
    )
    result_path = get_storage().upload(path=des_path, file=file)
    if result_path:
        log.info(f"Crop image upload success: {result_path}")
    else:
        log.error(f"Crop image upload failed: {des_path}")


def chunk_by_title(file_path: str | Path) -> dict:
    """
    Phân tích một file Markdown hoặc HTML và chia nhỏ nội dung dựa trên các tiêu đề (Title).

    Args:
        file_path: Đường dẫn đến file .pdf, .docx hoặc .html.

    Returns:
        Một DICT với cấu trúc như phần guide ở trên (https://colab.research.google.com/drive/1qQAXI8RxxfFm7CPXYkMs--7X8szsAj6Z#scrollTo=TbJHvXkfd5FG&line=3&uniqifier=1)
        Nội dung bảng sẽ được lưu dưới dạng HTML để giữ nguyên cấu trúc.
    """
    footers_ignore = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx"]

    file_path = Path(file_path).expanduser().resolve()
    if not file_path.exists():
        raise FileNotFoundError(file_path)

    file_ext = file_path.suffix.lower()

    common_kwargs = {
        "strategy": "hi_res",
        "infer_table_structure": True,
        "languages": ["vie", "eng"],
    }

    elements = []
    match file_ext:
        case ".pdf":
            elements = partition(filename=str(file_path), content_type="application/pdf", **common_kwargs)
        case ".html":
            elements = partition_html(filename=str(file_path))
        case ".md":
            elements = partition_md(filename=str(file_path), **common_kwargs)
        case _:
            raise ValueError(f"Định dạng file không được hỗ trợ: {file_ext}. Vui lòng cung cấp file Markdown (.md) hoặc HTML (.html).")

    chunks = dict()
    current_chunk: Chunk | None = None
    titles: dict[str, list] = {"1": [file_path.stem, -1]}

    # unstructured đọc tài liệu => Trả về các element: https://docs.unstructured.io/open-source/concepts/document-elements
    for el in elements:
        txt = el.text.strip()
        page_number = int(getattr(el.metadata, "page_number", -1))
        match el.category:
            case ElementType.UNCATEGORIZED_TEXT:
                if len(txt) < 2 or txt.lower() in footers_ignore:
                    continue  # Bỏ qua do có thể là số trang, hoặc thông tin quá ngắn (dưới 2 ký tự)
                if not current_chunk:
                    current_chunk = Chunk(el.id)
                current_chunk.content += txt + "\n"
            case ElementType.NARRATIVE_TEXT:
                if not current_chunk:
                    current_chunk = Chunk(el.id)
                current_chunk.content += txt + "\n"
            case ElementType.TITLE | ElementType.HEADER:
                if len(txt) < 2 or txt.lower() in footers_ignore:
                    continue
                titles[el.id] = [txt, page_number]
                if current_chunk:
                    chunks[current_chunk.title_id] = current_chunk
                current_chunk = Chunk(el.id, txt)
            case ElementType.LIST_ITEM:
                if not current_chunk:
                    current_chunk = Chunk(el.id)
                current_chunk.content += f"{txt}\n"
            case ElementType.TABLE:
                if not current_chunk:
                    current_chunk = Chunk(el.id)
                current_chunk.content += f"\n{txt}\n"
                # table_html = getattr(el.metadata, "text_as_html", None)
                # if table_html:
                #     current_chunk.content += f"\n{table_html}\n"

                # Cắt ảnh + lưu lại
                image_path = handle_crop_image(file_path, el, f"extracted/tables/{round(time.time() * 1000)}.jpg")
                current_chunk.add_image_path(image_path)
            case ElementType.IMAGE:
                log.info(f"Image element: {el}")
                if not current_chunk:
                    current_chunk = Chunk(el.id)
                current_chunk.content += txt + "\n"
                image_path = handle_crop_image(file_path, el, f"extracted/images/{round(time.time() * 1000)}.jpg")
                current_chunk.add_image_path(image_path)
            case ElementType.FIGURE_CAPTION:
                if not current_chunk:
                    current_chunk = Chunk(el.id)
                current_chunk.content += txt + "\n"
            case ElementType.FORMULA:
                log.info(f"Formula element: {el}")
                if not current_chunk:
                    current_chunk = Chunk(el.id)
                current_chunk.content += txt + "\n"
                # cắt ảnh theo `coordinates` trong `metadata`
                image_path = handle_crop_image(file_path, el, f"extracted/formulas/{round(time.time() * 1000)}.jpg")
                current_chunk.add_image_path(image_path)
            # case ElementType.CODE_SNIPPET:
            #     break
            case ElementType.FOOTER:
                continue  # Bỏ qua footer: số trang,...
            case _:
                log.info(f"Unstructured element type unsupported: {el}")
        if current_chunk:
            current_chunk.add_page_ref(page_number)

    if current_chunk and current_chunk.title_id:
        chunks[current_chunk.title_id] = current_chunk

    node = restructure(titles)
    merge_content(node, chunks)

    return node
