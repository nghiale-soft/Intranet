"""Công cụ tra cứu dữ liệu thật trên PostgreSQL và Safe Read-Only SQL cho Trợ lý AI Intranet."""

from decimal import Decimal
import json
import re
from datetime import date, datetime

from sqlalchemy import select, text

from ..money_flow import tables as t
from .knowledge import search_knowledge

MAX_TOOL_ROWS = 50
MAX_SQL_ROWS = 100

FORBIDDEN_SQL_RE = re.compile(
    r"\b(insert|update|delete|drop|alter|truncate|create|grant|revoke|copy|call|do|execute|vacuum|analyze|cluster|reindex|lock|set|reset|pg_sleep|pg_read_file|pg_ls_dir|lo_import|lo_export)\b",
    re.IGNORECASE,
)
COMMENT_RE = re.compile(r"(--|/\*|\*/)")

DB_SCHEMA_SUMMARY = """
Các bảng PostgreSQL (lọc theo case_id = :case_id với các bảng hồ sơ):
- accounts(id, case_id, bank_code, account_code, display_name)
- transfers(id, case_id, sender, receiver, amount, currency, occurred_at, reference, status)
  [sender/receiver là FK tới accounts.id; amount là VND integer]
- payment_vouchers(id, case_id, doc_type, voucher_no, issue_date, debit_bank_code, debit_bank_name, debit_account, debit_name, credit_bank_code, credit_bank_name, credit_account, credit_name, amount, currency, remarks)
- alerts(id, case_id, account_id, rule_id, window_start, window_end, incoming, outgoing, counterparty_count, status)
- bank_mappings(source_bank_code, bank_code, template_code, branch_name, account_prefix)
""".strip()

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "search_vouchers",
            "description": "Tìm kiếm chứng từ Ủy nhiệm chi (payment_vouchers) trong hồ sơ theo từ khóa (mã CT, tên, số TK, nội dung), ngân hàng Big 4 hoặc khoảng số tiền VND.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "Từ khóa tên công ty/cá nhân, số TK, mã chứng từ hoặc nội dung chuyển khoản"},
                    "bank_code": {"type": "string", "description": "Mã ngân hàng: VTB, VCB, BIDV, AGRIBANK"},
                    "min_amount": {"type": "integer", "description": "Số tiền tối thiểu (VND)"},
                    "max_amount": {"type": "integer", "description": "Số tiền tối đa (VND)"},
                    "limit": {"type": "integer", "description": "Số dòng tối đa (mặc định 20, tối đa 50)"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_account_summary",
            "description": "Tra cứu tổng hợp dòng tiền vào/ra và danh sách đối tác chuyển tiền của một tài khoản theo tên hoặc số tài khoản.",
            "parameters": {
                "type": "object",
                "properties": {
                    "account_query": {"type": "string", "description": "Tên chủ tài khoản hoặc số tài khoản cần kiểm tra"},
                },
                "required": ["account_query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_alert_details",
            "description": "Lấy kết quả chấm điểm chi tiết 7 tiêu chí AML/gian lận (Positive/Negative, điểm rủi ro, điều luật) của các tài khoản cảnh báo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "account_query": {"type": "string", "description": "Tên hoặc số TK cần lọc (bỏ trống để lấy tất cả cảnh báo)"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_legal_docs",
            "description": "Tìm kiếm điều luật, Thông tư NHNN, quy trình đối chiếu Big 4 hoặc mẫu STR trong kho tri thức pgvector.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Nội dung pháp lý hoặc từ khóa cần tra cứu"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_readonly_sql",
            "description": (
                "Chạy câu lệnh SQL SELECT chỉ đọc trên PostgreSQL để trả lời các câu hỏi tổng hợp/lọc phức tạp ngoài kịch bản có sẵn. "
                "LUÔN dùng tham số :case_id để lọc hồ sơ hiện tại. " + DB_SCHEMA_SUMMARY
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": "Câu lệnh SELECT (hoặc WITH ... SELECT) hợp lệ trên PostgreSQL, có lọc case_id = :case_id khi truy vấn bảng hồ sơ.",
                    },
                },
                "required": ["sql"],
            },
        },
    },
]


def _json_safe(val):
    if isinstance(val, (datetime, date)):
        return val.isoformat()
    if isinstance(val, Decimal):
        return float(val)
    return val


def validate_readonly_sql(sql: str) -> str:
    """Kiểm tra chặt chẽ câu SQL chỉ cho phép 1 lệnh SELECT/WITH an toàn."""
    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("Câu SQL không được rỗng.")
    cleaned = sql.strip().rstrip(";").strip()
    if ";" in cleaned:
        raise ValueError("Chỉ cho phép một câu lệnh SELECT duy nhất.")
    if COMMENT_RE.search(cleaned):
        raise ValueError("Không cho phép comment SQL (-- hoặc /* */).")
    if not re.match(r"^(select|with)\b", cleaned, re.IGNORECASE):
        raise ValueError("Chỉ cho phép câu lệnh SELECT hoặc WITH ... SELECT.")
    if FORBIDDEN_SQL_RE.search(cleaned):
        raise ValueError("Câu SQL chứa từ khóa không được phép ở chế độ chỉ đọc.")
    return cleaned


def run_readonly_sql(engine, case_id: str, sql: str) -> dict:
    """Thực thi SELECT trong transaction READ ONLY với statement_timeout = 3s."""
    cleaned = validate_readonly_sql(sql)
    wrapped = f"SELECT * FROM ({cleaned}) AS _ai_q LIMIT {MAX_SQL_ROWS}"
    with engine.connect() as conn:
        try:
            conn.execute(text("BEGIN"))
            conn.execute(text("SET TRANSACTION READ ONLY"))
            conn.execute(text("SET LOCAL statement_timeout = '3000ms'"))
            rows = conn.execute(text(wrapped), {"case_id": case_id}).mappings().all()
            return {
                "rowCount": len(rows),
                "rows": [{k: _json_safe(v) for k, v in dict(r).items()} for r in rows],
            }
        finally:
            conn.rollback()


def _search_vouchers(engine, case_id: str, args: dict) -> dict:
    keyword = (args.get("keyword") or "").strip()
    bank_code = (args.get("bank_code") or "").strip().upper()
    min_amount = args.get("min_amount")
    max_amount = args.get("max_amount")
    limit = min(MAX_TOOL_ROWS, max(1, int(args.get("limit") or 20)))

    q = select(
        t.vouchers.c.voucher_no,
        t.vouchers.c.issue_date,
        t.vouchers.c.debit_bank_code,
        t.vouchers.c.debit_account,
        t.vouchers.c.debit_name,
        t.vouchers.c.credit_bank_code,
        t.vouchers.c.credit_account,
        t.vouchers.c.credit_name,
        t.vouchers.c.amount,
        t.vouchers.c.currency,
        t.vouchers.c.remarks,
    ).where(t.vouchers.c.case_id == case_id)

    if bank_code:
        q = q.where(
            (t.vouchers.c.debit_bank_code == bank_code) | (t.vouchers.c.credit_bank_code == bank_code)
        )
    if keyword:
        like = f"%{keyword}%"
        q = q.where(
            t.vouchers.c.voucher_no.ilike(like)
            | t.vouchers.c.debit_name.ilike(like)
            | t.vouchers.c.credit_name.ilike(like)
            | t.vouchers.c.debit_account.ilike(like)
            | t.vouchers.c.credit_account.ilike(like)
            | t.vouchers.c.remarks.ilike(like)
        )
    if min_amount is not None:
        q = q.where(t.vouchers.c.amount >= int(min_amount))
    if max_amount is not None:
        q = q.where(t.vouchers.c.amount <= int(max_amount))

    q = q.order_by(t.vouchers.c.amount.desc()).limit(limit)
    with engine.connect() as conn:
        rows = conn.execute(q).mappings().all()
    return {
        "count": len(rows),
        "vouchers": [{k: _json_safe(v) for k, v in dict(r).items()} for r in rows],
    }


def _get_account_summary(engine, case_id: str, args: dict) -> dict:
    query = (args.get("account_query") or "").strip()
    if not query:
        return {"error": "Thiếu account_query."}
    like = f"%{query}%"
    with engine.connect() as conn:
        accs = conn.execute(
            select(t.accounts.c.id, t.accounts.c.bank_code, t.accounts.c.account_code, t.accounts.c.display_name)
            .where(
                t.accounts.c.case_id == case_id,
                t.accounts.c.display_name.ilike(like) | t.accounts.c.account_code.ilike(like),
            )
            .limit(5)
        ).mappings().all()
        if not accs:
            return {"accounts": [], "message": f"Không tìm thấy tài khoản khớp '{query}'."}

        summaries = []
        for acc in accs:
            acc_id = acc["id"]
            in_row = conn.execute(
                text(
                    "SELECT count(*) AS cnt, COALESCE(sum(amount), 0) AS total "
                    "FROM transfers WHERE case_id = :cid AND receiver = :aid"
                ),
                {"cid": case_id, "aid": acc_id},
            ).mappings().one()
            out_row = conn.execute(
                text(
                    "SELECT count(*) AS cnt, COALESCE(sum(amount), 0) AS total "
                    "FROM transfers WHERE case_id = :cid AND sender = :aid"
                ),
                {"cid": case_id, "aid": acc_id},
            ).mappings().one()
            summaries.append({
                "displayName": acc["display_name"],
                "accountCode": acc["account_code"],
                "bankCode": acc["bank_code"],
                "incomingCount": int(in_row["cnt"]),
                "incomingVnd": int(in_row["total"]),
                "outgoingCount": int(out_row["cnt"]),
                "outgoingVnd": int(out_row["total"]),
            })
        return {"accounts": summaries}


def _get_alert_details(repo, case_id: str, args: dict) -> dict:
    query = (args.get("account_query") or "").strip().lower()
    alerts = repo.alerts(case_id)
    if query:
        alerts = [
            a for a in alerts
            if query in (a.get("accountLabel") or "").lower() or query in (a.get("accountCode") or "").lower()
        ]
    return {"count": len(alerts), "alerts": alerts[:10]}


def execute_tool(repo, case_id: str, name: str, raw_args: str) -> str:
    """Điều phối và thực thi tool an toàn, trả về JSON string cho LLM."""
    try:
        args = json.loads(raw_args) if raw_args else {}
        if not isinstance(args, dict):
            args = {}
    except json.JSONDecodeError:
        args = {}

    engine = getattr(repo, "engine", None)
    try:
        if name == "get_alert_details":
            result = _get_alert_details(repo, case_id, args)
        elif engine is None:
            result = {"error": "Cơ sở dữ liệu không khả dụng cho công cụ này."}
        elif name == "search_vouchers":
            result = _search_vouchers(engine, case_id, args)
        elif name == "get_account_summary":
            result = _get_account_summary(engine, case_id, args)
        elif name == "search_legal_docs":
            result = {"docs": search_knowledge(engine, str(args.get("query") or ""), limit=3)}
        elif name == "run_readonly_sql":
            result = run_readonly_sql(engine, case_id, str(args.get("sql") or ""))
        else:
            result = {"error": f"Tool không tồn tại: {name}"}
    except Exception as exc:
        result = {"error": str(exc)}

    return json.dumps(result, ensure_ascii=False, default=_json_safe)
