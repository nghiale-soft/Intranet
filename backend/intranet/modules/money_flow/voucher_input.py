from datetime import datetime
from io import BytesIO
import json
import re

from pypdf import PdfReader

MIN_DIGITAL_TEXT_CHARS = 60
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp")


def is_image_filename(filename: str) -> bool:
    return filename.lower().endswith(IMAGE_EXTENSIONS)

VOUCHER_NO_RE = re.compile(
    r"(?:Số\s*\(No\.\)|Số\s*\(Ref\)|Số/No|Số\s*/\s*No|Số chứng từ\s*\(Ref No\.\)):\s*(?P<no>[^\s|\n]+)"
)
ISSUE_DATE_RE = re.compile(
    r"(?:Ngày\s*\(Date\)|Ngày/Date|Ngày lập\s*\(Date\)):\s*(?P<date>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2})"
)
DEBIT_NAME_RE = re.compile(
    r"(?:Người/Đơn vị trả tiền\s*\(Applicant Name\)|TÊN TK GHI NỢ\s*\(Debit A/C name\)|Tên tài khoản trích nợ/Dr A/C name|Khách hàng trả tiền\s*\(Applicant\)):\s*(?P<val>[^|\n]+?)(?:\s+Điện thoại\s*\(Tel\):|$)",
    re.MULTILINE,
)
DEBIT_ACC_RE = re.compile(
    r"(?:Số TK ghi Nợ\s*\(Debit Account No\.\)|SỐ TK GHI NỢ\s*\(Debit A/C No\)|Số tài khoản trích nợ/Dr A/C No|Số tài khoản trả tiền\s*\(Debit Account No\)):\s*(?P<acc>[^\s|\n]+)"
)
DEBIT_BANK_RE = re.compile(
    r"(?:TẠI NH NỢ\s*\(Debit Bank\)|Tại Ngân hàng trích nợ/Dr Bank|Tại Agribank):\s*(?P<bank>[^\n]+)"
)
DEBIT_ADDR_RE = re.compile(
    r"(?:Địa chỉ bên trả\s*\(Debit Address\)|ĐỊA CHỈ NỢ\s*\(Debit Address\)|Địa chỉ trích nợ/Dr Address):\s*(?P<val>[^\n]+)"
)
CREDIT_NAME_RE = re.compile(
    r"(?:Người/Đơn vị hưởng\s*\(Beneficiary Name\)|TÊN TK GHI CÓ\s*\(Credit A/C name\)|Người hưởng/Beneficiary|Khách hàng thụ hưởng\s*\(Beneficiary\)):\s*(?P<val>[^|\n]+?)(?:\s+Điện thoại\s*\(Tel\):|$)",
    re.MULTILINE,
)
CREDIT_ACC_RE = re.compile(
    r"(?:Số TK ghi Có\s*\(Credit Account No\.\)|SỐ TK GHI CÓ\s*\(Credit A/C No\)|Số tài khoản/Ben's A/C No|Số tài khoản nhận\s*\(Credit Account No\)):\s*(?P<acc>[^\s|\n]+)"
)
CREDIT_BANK_RE = re.compile(
    r"(?:TẠI NH CÓ\s*\(Credit Bank\)|Tại Ngân hàng hưởng/Ben Bank|Tại ngân hàng\s*\(At bank\)):\s*(?P<bank>[^\n]+)"
)
VTB_WITH_BANK_RE = re.compile(r"Tại Ngân hàng\s*\(With bank\):\s*(?P<bank>[^\n]+)")
CREDIT_ADDR_RE = re.compile(
    r"(?:Địa chỉ bên hưởng\s*\(Credit Address\)|ĐỊA CHỈ CÓ\s*\(Credit Address\)|Địa chỉ người hưởng/Ben Address):\s*(?P<val>[^\n]+)"
)
CREDIT_ID_RE = re.compile(
    r"(?:Số CCCD/CMND/HC\s*\(ID/PP No\.\)|Số CCCD/HC/ID No|Số CMT/Hộ chiếu\s*\(ID/Passport No\)):\s*(?P<id>[0-9]{6,20})"
)
AMOUNT_RE = re.compile(
    r"(?:Số tiền bằng số\s*\(Amount in figures\)|Số tiền bằng số/Amount in figures|BẰNG SỐ\s*\(In figures\)):\s*(?P<amt>[\d.,]+)(?:\s+(?P<ccy>[A-Z]{3}))?"
)
WORDS_RE = re.compile(
    r"(?:Số tiền bằng chữ\s*\(Amount in words\)|Số tiền bằng chữ/Amount in words|BẰNG CHỮ\s*\(In words\)):\s*(?P<val>[^\n]+)"
)
REMARKS_RE = re.compile(
    r"(?:Nội dung\s*\(Remarks\)|NỘI DUNG\s*\(Details of Payment\)|Nội dung/Remarks|Nội dung\s*\(Details\)):\s*(?P<val>[^\n]+)"
)


def _detect_bank_template(raw_text: str) -> str:
    upper = raw_text.upper()
    if "MẪU SỐ 01GTGTKT2/027" in upper or "NGÂN HÀNG TMCP CÔNG THƯƠNG VIỆT NAM" in upper:
        return "VIETINBANK"
    if "FORM NHBL 04" in upper or "NGOẠI THƯƠNG VN" in upper or "ĐỀ NGHỊ GHI NỢ TÀI KHOẢN" in upper:
        return "VIETCOMBANK"
    if "MẪU SỐ: C014" in upper or "ĐẦU TƯ VÀ PHÁT TRIỂN VIỆT NAM" in upper:
        return "BIDV"
    if "WWW.AGRIBANK.COM.VN" in upper or "NÔNG NGHIỆP VÀ PTNT" in upper or "TẠI AGRIBANK:" in upper:
        return "AGRIBANK"
    return "VIETINBANK"


def _parse_bank(raw: str) -> tuple[str, str]:
    text = raw.strip()
    if " - " in text:
        code, name = text.split(" - ", 1)
        return code.strip(), name.strip()
    return text, text


def _parse_int(raw: str) -> int:
    digits = re.sub(r"[^\d]", "", raw)
    if not digits:
        raise ValueError(f"Số tiền không hợp lệ: {raw}")
    number = int(digits)
    if not 0 <= number < 2**63:
        raise ValueError("Số tiền vượt phạm vi lưu trữ.")
    return number


def is_voucher_pdf(content: bytes) -> bool:
    try:
        reader = PdfReader(BytesIO(content))
        first = (reader.pages[0].extract_text() or "") if reader.pages else ""
    except Exception:
        return False
    if len(first.strip()) < MIN_DIGITAL_TEXT_CHARS:
        return True
    upper = first.upper()
    return "ỦY NHIỆM CHI" in upper or "PAYMENT ORDER" in upper


def parse_voucher_page_text(raw_text: str) -> dict:
    if len(raw_text.strip()) < MIN_DIGITAL_TEXT_CHARS:
        raise ValueError(
            f"Trang PDF có quá ít văn bản ({len(raw_text.strip())} ký tự — nghi bản scan), cần xử lý OCR."
        )
    template_bank = _detect_bank_template(raw_text)
    no_m = VOUCHER_NO_RE.search(raw_text)
    date_m = ISSUE_DATE_RE.search(raw_text)
    d_name = DEBIT_NAME_RE.search(raw_text)
    d_acc = DEBIT_ACC_RE.search(raw_text)
    c_name = CREDIT_NAME_RE.search(raw_text)
    c_acc = CREDIT_ACC_RE.search(raw_text)
    amt_m = AMOUNT_RE.search(raw_text)

    if template_bank == "VIETINBANK":
        vtb_banks = VTB_WITH_BANK_RE.findall(raw_text)
        if len(vtb_banks) >= 2:
            d_bank_raw, c_bank_raw = vtb_banks[0], vtb_banks[1]
        else:
            db_m = DEBIT_BANK_RE.search(raw_text)
            cb_m = CREDIT_BANK_RE.search(raw_text)
            d_bank_raw = db_m.group("bank") if db_m else (vtb_banks[0] if len(vtb_banks) >= 1 else None)
            c_bank_raw = cb_m.group("bank") if cb_m else None
    else:
        db_m = DEBIT_BANK_RE.search(raw_text)
        cb_m = CREDIT_BANK_RE.search(raw_text)
        d_bank_raw = db_m.group("bank") if db_m else None
        c_bank_raw = cb_m.group("bank") if cb_m else None

    if not (no_m and date_m and d_name and d_acc and c_name and c_acc and amt_m and d_bank_raw and c_bank_raw):
        raise ValueError(f"Không bóc tách đủ các trường bắt buộc của Ủy nhiệm chi ({template_bank}).")

    voucher_no = no_m.group("no").strip()
    issue_date_str = date_m.group("date").strip()
    when = datetime.fromisoformat(issue_date_str)
    if when.utcoffset() is None:
        raise ValueError("Ngày chứng từ phải có múi giờ.")

    d_bank_code, d_bank_name = _parse_bank(d_bank_raw)
    c_bank_code, c_bank_name = _parse_bank(c_bank_raw)
    amount = _parse_int(amt_m.group("amt"))
    if amount <= 0:
        raise ValueError("Số tiền giao dịch phải lớn hơn 0.")
    currency = (amt_m.group("ccy") or "VND").strip()

    d_addr = DEBIT_ADDR_RE.search(raw_text)
    c_addr = CREDIT_ADDR_RE.search(raw_text)
    c_id = CREDIT_ID_RE.search(raw_text)
    words = WORDS_RE.search(raw_text)
    remarks_m = REMARKS_RE.search(raw_text)

    canonical = {
        "docType": "PAYMENT_ORDER",
        "templateBank": template_bank,
        "voucherNo": voucher_no,
        "issueDate": issue_date_str,
        "debit": {
            "bankCode": d_bank_code,
            "bankName": d_bank_name,
            "accountCode": d_acc.group("acc").strip(),
            "holderName": d_name.group("val").strip(),
            "address": d_addr.group("val").strip() if d_addr else None,
        },
        "credit": {
            "bankCode": c_bank_code,
            "bankName": c_bank_name,
            "accountCode": c_acc.group("acc").strip(),
            "holderName": c_name.group("val").strip(),
            "address": c_addr.group("val").strip() if c_addr else None,
            "idNumber": c_id.group("id").strip() if c_id else None,
        },
        "amount": amount,
        "currency": currency,
        "amountInWords": words.group("val").strip() if words else None,
        "feeType": "EXCLUDING",
        "feeAmount": 5500,
        "remarks": remarks_m.group("val").strip() if remarks_m else None,
    }
    return {"canonical": canonical, "rawText": raw_text.strip(), "occurredAt": when}


def parse_voucher_ocr_result(raw_text: str, fields: dict) -> dict:
    try:
        return parse_voucher_page_text(raw_text)
    except ValueError:
        pass
    voucher_no = (fields.get("voucher_no") or "").strip()
    issue_date_str = (fields.get("issue_date") or "").strip()
    d_name = (fields.get("debit_name") or "").strip()
    d_acc = (fields.get("debit_account") or "").strip()
    d_bank_raw = (fields.get("debit_bank") or fields.get("debit_bank_code") or "").strip()
    c_name = (fields.get("credit_name") or "").strip()
    c_acc = (fields.get("credit_account") or "").strip()
    c_bank_raw = (fields.get("credit_bank") or fields.get("credit_bank_code") or "").strip()
    amt_raw = str(fields.get("amount") or "").strip()
    if not (voucher_no and issue_date_str and d_name and d_acc and d_bank_raw and c_name and c_acc and c_bank_raw and amt_raw):
        raise ValueError("OCR MCP không bóc tách đủ các trường bắt buộc của Ủy nhiệm chi.")
    when = datetime.fromisoformat(issue_date_str)
    if when.utcoffset() is None:
        raise ValueError("Ngày chứng từ OCR phải có múi giờ.")
    d_bank_code, d_bank_name = _parse_bank(d_bank_raw)
    c_bank_code, c_bank_name = _parse_bank(c_bank_raw)
    amount = _parse_int(amt_raw)
    canonical = {
        "docType": "PAYMENT_ORDER",
        "templateBank": _detect_bank_template(raw_text),
        "voucherNo": voucher_no,
        "issueDate": issue_date_str,
        "debit": {
            "bankCode": d_bank_code,
            "bankName": d_bank_name,
            "accountCode": d_acc,
            "holderName": d_name,
            "address": None,
        },
        "credit": {
            "bankCode": c_bank_code,
            "bankName": c_bank_name,
            "accountCode": c_acc,
            "holderName": c_name,
            "address": None,
            "idNumber": None,
        },
        "amount": amount,
        "currency": "VND",
        "amountInWords": fields.get("amount_in_words"),
        "feeType": "EXCLUDING",
        "feeAmount": 5500,
        "remarks": fields.get("remarks"),
    }
    return {"canonical": canonical, "rawText": raw_text.strip(), "occurredAt": when}


def parse_voucher_image(filename: str, content: bytes) -> list[dict]:
    from .ocr_mcp import OcrMcpClient

    ocr_res = OcrMcpClient.from_env().extract_unc(filename, content)
    return [parse_voucher_ocr_result(ocr_res["rawText"], ocr_res["fields"])]


def parse_voucher_pdf(content: bytes, filename: str = "voucher.pdf") -> list[dict]:
    try:
        reader = PdfReader(BytesIO(content))
    except Exception as exc:
        raise ValueError("File PDF chứng từ không hợp lệ hoặc bị hỏng.") from exc
    if not reader.pages:
        raise ValueError("File PDF không có trang nào.")
    texts = [(page.extract_text() or "") for page in reader.pages]
    if any(len(t.strip()) < MIN_DIGITAL_TEXT_CHARS for t in texts):
        from .ocr_mcp import OcrMcpClient

        ocr_res = OcrMcpClient.from_env().extract_unc(filename, content)
        return [parse_voucher_ocr_result(ocr_res["rawText"], ocr_res["fields"])]
    return [parse_voucher_page_text(t) for t in texts]


def parse_voucher_json(content: bytes) -> list[dict]:
    try:
        payload = json.loads(content.decode("utf-8"))
    except Exception as exc:
        raise ValueError("File JSON không hợp lệ.") from exc
    docs = payload.get("documents") if isinstance(payload, dict) and "documents" in payload else (
        payload if isinstance(payload, list) else [payload]
    )
    if not docs or not isinstance(docs, list):
        raise ValueError("JSON không chứa danh sách chứng từ hợp lệ.")
    results = []
    for item in docs:
        if not isinstance(item, dict):
            raise ValueError("Phần tử chứng từ trong JSON không hợp lệ.")
        when = datetime.fromisoformat(str(item["issueDate"]))
        if when.utcoffset() is None:
            raise ValueError("Ngày chứng từ trong JSON phải có múi giờ.")
        amount = int(item["amount"])
        if amount <= 0:
            raise ValueError("Số tiền trong JSON phải lớn hơn 0.")
        results.append({
            "canonical": item,
            "rawText": json.dumps(item, ensure_ascii=False, indent=2),
            "occurredAt": when,
        })
    return results
