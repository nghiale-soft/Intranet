from datetime import date, datetime
from io import BytesIO
import re

from pypdf import PdfReader

MIN_DIGITAL_TEXT_CHARS = 60

HEADER_ID_RE = re.compile(r"^Mã sao kê:\s*(.+)$", re.MULTILINE)
ACCOUNT_RE = re.compile(
    r"^Ngân hàng:\s*(?P<bank>[^|]+?)\s*\|\s*Số tài khoản:\s*(?P<id>[^|]+?)\s*\|\s*Chủ tài khoản:\s*(?P<name>.*)$",
    re.MULTILINE,
)
PERIOD_RE = re.compile(
    r"^Kỳ sao kê:\s*(?P<from>\d{4}-\d{2}-\d{2})\s+đến\s+(?P<to>\d{4}-\d{2}-\d{2})\s*\|\s*Loại tiền:\s*(?P<ccy>[A-Z]{3})$",
    re.MULTILINE,
)
BALANCE_RE = re.compile(
    r"^Số dư đầu kỳ:\s*(?P<opening>-?\d+|N/A)\s*\|\s*Số dư cuối kỳ:\s*(?P<closing>-?\d+|N/A)$",
    re.MULTILINE,
)
TX_LINE_RE = re.compile(
    r"^\[TX\]\s*(?P<id>[^|]+?)\s*\|\s*(?P<ts>[^|]+?)\s*\|\s*(?P<dir>IN|OUT)\s*\|\s*(?P<kind>[A-Z_]+)\s*\|\s*(?P<status>[A-Z_]+)\s*\|\s*(?P<amt>\d+)\s+(?P<ccy>[A-Z]{3})\s*\|\s*BAL:(?P<bal>-?\d+|N/A)\s*\|\s*REF:(?P<ref>[^|]*?)\s*\|\s*REV:(?P<rev>.*)$"
)
CP_LINE_RE = re.compile(
    r"^\[CP\]\s*(?P<bank>[^|]*?)\s*\|\s*(?P<id>[^|]*?)\s*\|\s*(?P<name>[^|]*?)\s*\|\s*(?P<status>.*)$"
)


def _int_or_none(value: str) -> int | None:
    value = value.strip()
    if not value or value == "N/A":
        return None
    number = int(value)
    if not -(2**63) <= number < 2**63:
        raise ValueError("Số tiền vượt phạm vi lưu trữ.")
    return number


def extract_pdf_text(content: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(content))
    except Exception as exc:
        raise ValueError("File PDF không hợp lệ hoặc bị hỏng.") from exc

    pages = [(page.extract_text() or "") for page in reader.pages]
    raw_text = "\n".join(pages).strip()
    if len(raw_text) < MIN_DIGITAL_TEXT_CHARS:
        raise ValueError(
            f"File PDF có quá ít văn bản ({len(raw_text)} ký tự — nghi bản scan), cần xử lý OCR trước khi nạp."
        )
    return raw_text


def parse_pdf_statement(content: bytes) -> dict:
    raw_text = extract_pdf_text(content)

    id_match = HEADER_ID_RE.search(raw_text)
    acc_match = ACCOUNT_RE.search(raw_text)
    period_match = PERIOD_RE.search(raw_text)
    bal_match = BALANCE_RE.search(raw_text)
    if not (id_match and acc_match and period_match and bal_match):
        raise ValueError("Không nhận diện được cấu trúc tiêu đề sao kê trong PDF.")

    source_id = id_match.group(1).strip()
    owner = (
        acc_match.group("bank").strip(),
        acc_match.group("id").strip(),
        acc_match.group("name").strip() or None,
    )
    start = date.fromisoformat(period_match.group("from"))
    end = date.fromisoformat(period_match.group("to"))
    if start > end:
        raise ValueError("Kỳ sao kê trong PDF không hợp lệ.")

    stmt_currency = period_match.group("ccy").strip()
    opening = _int_or_none(bal_match.group("opening"))
    closing = _int_or_none(bal_match.group("closing"))
    running = opening

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    entries: list[dict] = []
    seen: set[str] = set()
    i = 0
    while i < len(lines):
        tx_match = TX_LINE_RE.match(lines[i])
        if not tx_match:
            i += 1
            continue

        row_id = tx_match.group("id").strip()
        if row_id in seen:
            raise ValueError(f"Trùng mã dòng {row_id} trong sao kê PDF.")
        seen.add(row_id)

        ts_str = tx_match.group("ts").strip()
        when = datetime.fromisoformat(ts_str)
        if when.utcoffset() is None or not start <= when.date() <= end:
            raise ValueError(f"Thời điểm dòng {row_id} không nằm trong kỳ sao kê.")

        direction = tx_match.group("dir")
        kind = tx_match.group("kind")
        status = tx_match.group("status")
        if kind not in {"TRANSFER", "BANK_FEE", "CASH_WITHDRAWAL", "REVERSAL"} or status != "POSTED":
            raise ValueError(f"Loại hoặc trạng thái giao dịch không hỗ trợ tại dòng {row_id}.")

        amount = _int_or_none(tx_match.group("amt"))
        if amount is None or amount <= 0:
            raise ValueError(f"Số tiền không hợp lệ tại dòng {row_id}.")
        currency = tx_match.group("ccy")
        if currency != stmt_currency:
            raise ValueError(f"Loại tiền không khớp tại dòng {row_id}.")

        balance = _int_or_none(tx_match.group("bal"))
        if running is not None:
            running += amount if direction == "IN" else -amount
            if balance is not None and running != balance:
                raise ValueError(f"Số dư không khớp tại dòng {row_id}.")

        reference = tx_match.group("ref").strip() or None
        rev_ref = tx_match.group("rev").strip() or None

        counterparty = None
        counter_identity = None
        description = None

        j = i + 1
        while j < len(lines) and not lines[j].startswith("[TX]"):
            if lines[j].startswith("[CP]"):
                cp_match = CP_LINE_RE.match(lines[j])
                if cp_match:
                    cp_bank = cp_match.group("bank").strip()
                    cp_id = cp_match.group("id").strip()
                    cp_name = cp_match.group("name").strip()
                    cp_status = cp_match.group("status").strip()
                    attrs: dict[str, str] = {}
                    if cp_bank:
                        attrs["bankCode"] = cp_bank
                    if cp_id:
                        attrs["accountId"] = cp_id
                    if cp_name:
                        attrs["displayName"] = cp_name
                    if cp_status:
                        attrs["identityStatus"] = cp_status
                    if attrs:
                        counterparty = attrs
                    if cp_id and cp_bank and cp_status != "UNRESOLVED":
                        counter_identity = (cp_bank, cp_id, cp_name or None)
            elif lines[j].startswith("[DESC]"):
                desc_text = lines[j][6:].strip()
                description = desc_text or None
            j += 1

        entries.append(
            dict(
                source_id=row_id,
                occurred_at=when,
                source_timestamp=ts_str,
                direction=direction,
                kind=kind,
                status=status,
                amount=amount,
                currency=currency,
                reference=reference,
                reversal_reference=rev_ref,
                description=description,
                counterparty=counterparty,
                counter_identity=counter_identity,
                balance_after=balance,
            )
        )
        i = j

    if not entries or (closing is not None and running != closing):
        raise ValueError("Sao kê PDF trống hoặc số dư cuối kỳ không khớp.")

    return dict(
        source_id=source_id,
        period_from=start,
        period_to=end,
        opening_balance=opening,
        closing_balance=closing,
        currency=stmt_currency,
        owner=owner,
        entries=entries,
    )
