"""Kho tri thức nghiệp vụ QLTT & Phòng, chống rửa tiền lưu trên PostgreSQL pgvector."""

import hashlib
import math
import re
import unicodedata
import uuid

from sqlalchemy import text

VECTOR_DIM = 384

DEFAULT_KNOWLEDGE_DOCS = [
    {
        "doc_code": "LUAT-PCRT-2022",
        "title": "Luật Phòng, chống rửa tiền số 14/2022/QH15",
        "article_ref": "Điều 25 · Giao dịch có giá trị lớn phải báo cáo",
        "content": (
            "Điều 25 Luật Phòng, chống rửa tiền 2022 quy định đối tượng báo cáo (ngân hàng thương mại) "
            "có trách nhiệm báo cáo Ngân hàng Nhà nước Việt Nam đối với các giao dịch tiền mặt hoặc "
            "chuyển khoản có giá trị lớn vượt mức quy định của Thủ tướng Chính phủ (hiện hành từ 400 triệu đồng trở lên). "
            "Nếu khách hàng chia nhỏ nhiều giao dịch trong ngày nhằm né tránh ngưỡng báo cáo vẫn phải tổng hợp để xem xét."
        ),
    },
    {
        "doc_code": "LUAT-PCRT-2022",
        "title": "Luật Phòng, chống rửa tiền số 14/2022/QH15",
        "article_ref": "Điều 26 & Điều 27 · Dấu hiệu giao dịch đáng ngờ",
        "content": (
            "Theo Điều 26 và Điều 27 Luật PCRT 2022, các dấu hiệu đáng ngờ cơ bản trong lĩnh vực ngân hàng gồm: "
            "(1) Tài khoản nhận tiền từ nhiều tài khoản khác nhau rồi nhanh chóng chuyển tiếp đi nơi khác (vào nhanh - ra nhanh, số dư cuối ngày thấp); "
            "(2) Khách hàng thực hiện nhiều giao dịch chuyển tiền giá trị lớn qua nhiều ngân hàng (VietinBank, Vietcombank, BIDV, Agribank) nhưng nội dung thanh toán chung chung, không tương xứng quy mô kinh doanh; "
            "(3) Giao dịch chuyển tiền vòng tròn giữa cá nhân và doanh nghiệp liên quan mà không có cơ sở kinh tế rõ ràng."
        ),
    },
    {
        "doc_code": "LUAT-PCRT-2022",
        "title": "Luật Phòng, chống rửa tiền số 14/2022/QH15",
        "article_ref": "Điều 37 · Thời hạn báo cáo giao dịch đáng ngờ (STR)",
        "content": (
            "Điều 37 Luật PCRT 2022 quy định: Đối tượng báo cáo phải gửi Báo cáo giao dịch đáng ngờ (STR) "
            "trong thời hạn tối đa 03 ngày làm việc kể từ ngày phát sinh giao dịch hoặc 01 ngày làm việc kể từ ngày "
            "phát hiện giao dịch đáng ngờ. Trường hợp có dấu hiệu liên quan tội phạm, phải báo cáo ngay cho cơ quan công an và NHNN."
        ),
    },
    {
        "doc_code": "TT-09-2023-NHNN",
        "title": "Thông tư 09/2023/TT-NHNN hướng dẫn Luật PCRT",
        "article_ref": "Điều 6 & Điều 7 · Ngưỡng 400 triệu & Nội dung STR",
        "content": (
            "Thông tư 09/2023/TT-NHNN và Quyết định 11/2023/QĐ-TTg quy định mức giao dịch giá trị lớn phải báo cáo là từ 400.000.000 VND trở lên. "
            "Hồ sơ Báo cáo Giao dịch Đáng ngờ (STR) phải nêu rõ: thông tin định danh chủ tài khoản/cá nhân/doanh nghiệp, "
            "số tài khoản tại từng ngân hàng, tổng giá trị dòng tiền vào/ra, mã chứng từ (Ủy nhiệm chi/sao kê), "
            "mô tả dấu hiệu bất thường và biện pháp rà soát đề xuất."
        ),
    },
    {
        "doc_code": "QT-VTB-UNC",
        "title": "Quy trình Rà soát Chứng từ Ủy nhiệm chi liên ngân hàng Big 4",
        "article_ref": "Mục 3 · Đối chiếu 3 lớp & nhận diện mẫu Big 4",
        "content": (
            "Khi kiểm tra dòng tiền liên ngân hàng Big 4, cán bộ QLTT phải đối chiếu 3 lớp dữ liệu: "
            "(1) Chứng từ PDF gốc (Ủy nhiệm chi VietinBank mẫu 01GTGTKT2/027, Vietcombank Form NHBL 04, BIDV Mẫu số C014, Agribank mẫu UNC); "
            "(2) Raw Text bóc tách từ PDF; (3) Dữ liệu chuẩn hóa JSON lưu PostgreSQL. "
            "Đặc biệt lưu ý các chứng từ chi cho đầu mút chưa xác định tài khoản (chỉ có số CCCD/chi tiền mặt) và các lệnh chuyển tiền lặp nhiều lần trong cùng khung thời gian ngắn."
        ),
    },
    {
        "doc_code": "MAU-STR-QLTT",
        "title": "Mẫu Chuẩn Dự thảo Báo cáo Giao dịch Đáng ngờ (STR)",
        "article_ref": "Mẫu biểu STR · Cấu trúc 5 phần trình lãnh đạo",
        "content": (
            "Khi người dùng yêu cầu soạn dự thảo Báo cáo Giao dịch Đáng ngờ (STR), trình bày đúng 5 phần súc tích: "
            "1. Thông tin đối tượng trọng tâm (Họ tên/Tổ chức, Số TK, Ngân hàng mở TK); "
            "2. Diễn biến & Quy mô dòng tiền (Tổng tiền vào, Tổng tiền ra, chênh lệch, khung thời gian); "
            "3. Bảng kê chứng từ Ủy nhiệm chi trọng yếu (Mã CT, Bên chuyển, Bên nhận, Số tiền, Nội dung); "
            "4. Phân tích dấu hiệu bất thường & Căn cứ pháp lý (Luật PCRT 2022 Điều 25-27, TT 09/2023/TT-NHNN); "
            "5. Kiến nghị xử lý (rà soát bổ sung chứng từ gốc, đối chiếu hóa đơn/hợp đồng, trình báo cáo STR đúng hạn)."
        ),
    },
]


def _strip_accents(value: str) -> str:
    nfkd = unicodedata.normalize("NFKD", value.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def embed_text(value: str) -> list[float]:
    """Tạo vector 384 chiều chuẩn hóa L2 từ văn bản tiếng Việt (không dấu + có dấu + n-gram)."""
    vec = [0.0] * VECTOR_DIM
    cleaned = re.sub(r"[^\w\s]", " ", (value or "").lower())
    ascii_cleaned = re.sub(r"[^\w\s]", " ", _strip_accents(value or "").lower())
    tokens = [t for t in cleaned.split() if len(t) >= 2]
    ascii_tokens = [t for t in ascii_cleaned.split() if len(t) >= 2]

    features: list[tuple[str, float]] = []
    for tok in tokens:
        features.append((f"w:{tok}", 1.5))
    for tok in ascii_tokens:
        features.append((f"a:{tok}", 1.5))
    for i in range(len(ascii_tokens) - 1):
        features.append((f"b:{ascii_tokens[i]}_{ascii_tokens[i + 1]}", 2.0))
    compact = " ".join(ascii_tokens)
    for i in range(max(0, len(compact) - 2)):
        features.append((f"c:{compact[i:i + 3]}", 0.35))

    if not features:
        vec[0] = 1.0
        return vec

    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "big") % VECTOR_DIM
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec


def _vector_literal(vec: list[float]) -> str:
    return "[" + ",".join(f"{v:.6f}" for v in vec) + "]"


def ensure_knowledge_seeded(engine) -> int:
    """Nạp idempotent bộ tri thức nghiệp vụ vào bảng knowledge_chunks trên pgvector."""
    with engine.begin() as conn:
        for doc in DEFAULT_KNOWLEDGE_DOCS:
            chunk_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{doc['doc_code']}:{doc['article_ref']}"))
            vec_str = _vector_literal(embed_text(f"{doc['title']} {doc['article_ref']} {doc['content']}"))
            conn.execute(
                text(
                    """
                    INSERT INTO knowledge_chunks (id, doc_code, title, article_ref, content, embedding)
                    VALUES (:id, :doc_code, :title, :article_ref, :content, CAST(:embedding AS vector))
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        article_ref = EXCLUDED.article_ref,
                        content = EXCLUDED.content,
                        embedding = EXCLUDED.embedding
                    """
                ),
                {
                    "id": chunk_id,
                    "doc_code": doc["doc_code"],
                    "title": doc["title"],
                    "article_ref": doc["article_ref"],
                    "content": doc["content"],
                    "embedding": vec_str,
                },
            )
        count = conn.execute(text("SELECT count(*) FROM knowledge_chunks")).scalar_one()
    return int(count)


def search_knowledge(engine, query: str, limit: int = 3) -> list[dict]:
    """Tìm các đoạn tri thức nghiệp vụ liên quan nhất bằng pgvector cosine similarity."""
    ensure_knowledge_seeded(engine)
    q_vec = _vector_literal(embed_text(query))
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT doc_code, title, article_ref, content,
                       1 - (embedding <=> CAST(:q_vec AS vector)) AS score
                FROM knowledge_chunks
                ORDER BY embedding <=> CAST(:q_vec AS vector)
                LIMIT :limit
                """
            ),
            {"q_vec": q_vec, "limit": limit},
        ).mappings().all()
    return [
        {
            "docCode": r["doc_code"],
            "title": r["title"],
            "articleRef": r["article_ref"],
            "content": r["content"],
            "score": round(float(r["score"]), 4),
        }
        for r in rows
    ]


def list_knowledge(engine) -> list[dict]:
    ensure_knowledge_seeded(engine)
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT id, doc_code, title, article_ref, content FROM knowledge_chunks ORDER BY doc_code, article_ref")
        ).mappings().all()
    return [dict(r) for r in rows]
