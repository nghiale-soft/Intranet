import json
from pathlib import Path
import sys

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import create_engine

from intranet.config import database_url  # noqa: E402
from intranet.modules.money_flow.repository import PostgresRepository  # noqa: E402
from intranet.modules.money_flow.xml_input import parse_statement  # noqa: E402

FONT_PATH = "/Library/Fonts/Arial Unicode.ttf"
LOGO_DIR = ROOT / "backend" / "scripts" / "_logos"
OUT_DIR = ROOT / "mock" / "vouchers" / "big4"


def load_bank_map_from_db() -> dict[str, tuple[str, str, str, str]]:
    """Đọc bảng bank_mappings trực tiếp từ PostgreSQL (SSOT, không hardcode)."""
    engine = create_engine(database_url())
    rows = PostgresRepository(engine).bank_mappings()
    if not rows:
        raise RuntimeError("Bảng bank_mappings trong PostgreSQL đang rỗng.")
    return {
        r["sourceBankCode"]: (r["bankCode"], r["templateCode"], r["branchName"], r["accountPrefix"])
        for r in rows
    }


_BANK_MAP_CACHE: dict[str, tuple[str, str, str, str]] | None = None


def get_bank_map() -> dict[str, tuple[str, str, str, str]]:
    global _BANK_MAP_CACHE
    if _BANK_MAP_CACHE is None:
        _BANK_MAP_CACHE = load_bank_map_from_db()
    return _BANK_MAP_CACHE

ADDRESSES = [
    "128 Bạch Đằng, Quận Hải Châu, TP. Đà Nẵng",
    "45 Nguyễn Văn Linh, Quận Thanh Khê, TP. Đà Nẵng",
    "18 Phạm Văn Đồng, Quận Sơn Trà, TP. Đà Nẵng",
    "88 Võ Nguyên Giáp, Quận Ngũ Hành Sơn, TP. Đà Nẵng",
    "210 Tôn Đức Thắng, Quận Liên Chiểu, TP. Đà Nẵng",
    "62 Cách Mạng Tháng 8, Quận Cẩm Lệ, TP. Đà Nẵng",
]


def load_logos() -> dict[str, Path]:
    paths = {
        "VIETINBANK": LOGO_DIR / "logo_vtb.png",
        "VIETCOMBANK": LOGO_DIR / "logo_vcb.png",
        "BIDV": LOGO_DIR / "logo_bidv.png",
        "AGRIBANK": LOGO_DIR / "logo_agr.png",
    }
    for k, p in paths.items():
        if not p.is_file():
            raise FileNotFoundError(f"Thiếu logo chính thức cho {k}: {p}")
    return paths


def fmt_vnd(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def amount_words_vi(n: int) -> str:
    if n >= 1_000_000_000:
        ty = n / 1_000_000_000
        return f"Khoảng {ty:,.3f} tỷ đồng Việt Nam".replace(",", ".")
    if n >= 1_000_000:
        tr = n / 1_000_000
        return f"Khoảng {tr:,.2f} triệu đồng Việt Nam".replace(",", ".")
    return f"{fmt_vnd(n)} đồng Việt Nam"


def map_acc(old_bank: str, old_acc: str) -> tuple[str, str, str, str]:
    bank_map = get_bank_map()
    if old_bank not in bank_map:
        return ("UNRESOLVED", "VIETINBANK", "Chưa xác định", "CHUA-XAC-DINH")
    code, tmpl, bname, prefix = bank_map[old_bank]
    suffix = old_acc.split("-")[-1]
    return (code, tmpl, bname, f"{prefix}{suffix}")


def draw_checkbox(pdf: FPDF, x: float, y: float, checked: bool, size: float = 3.6) -> None:
    pdf.set_draw_color(60, 80, 100)
    pdf.rect(x, y, size, size)
    if checked:
        pdf.set_draw_color(10, 46, 92)
        pdf.line(x + 0.6, y + 0.6, x + size - 0.6, y + size - 0.6)
        pdf.line(x + size - 0.6, y + 0.6, x + 0.6, y + size - 0.6)


def render_vtb(pdf: FPDF, v: dict, logos: dict[str, Path]) -> None:
    pdf.add_page(orientation="L")
    d, c = v["debit"], v["credit"]
    pdf.set_draw_color(200, 215, 230)
    pdf.rect(10, 10, 277, 190)

    pdf.set_xy(16, 15)
    pdf.set_text_color(10, 46, 92)
    pdf.set_font("ArialUni", "", 11)
    pdf.cell(140, 7, "Ngân Hàng TMCP Công Thương Việt Nam")
    pdf.image(str(logos["VIETINBANK"]), x=235, y=12, h=14)

    pdf.set_xy(16, 25)
    pdf.set_text_color(60, 78, 96)
    pdf.set_font("ArialUni", "", 10.5)
    pdf.cell(265, 6, "Chứng từ giao dịch", align="C")
    pdf.set_xy(16, 31)
    pdf.set_text_color(10, 46, 92)
    pdf.set_font("ArialUni", "", 16)
    pdf.cell(265, 8, "Ủy nhiệm chi  Payment order", align="C")

    pdf.set_xy(16, 40)
    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 9.2)
    pdf.cell(265, 6, f"Số (No.): {v['voucherNo']}   |   Ngày (Date): {v['issueDate']}", align="R")

    pdf.set_xy(16, 47)
    pdf.set_fill_color(196, 224, 245)
    pdf.set_text_color(10, 46, 92)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(62, 6.5, f"  Ký hiệu (Invoice sign): {v['invoiceSign']}", fill=True)
    pdf.cell(62, 6.5, f"Số HĐ (Invoice No): {v['invoiceNo']}", fill=True)
    pdf.cell(71, 6.5, "Mẫu số 01GTGTKT2/027", fill=True)
    pdf.cell(70, 6.5, "Liên 1: Lưu - Copy 1: Bank's copy  ", align="R", fill=True)

    y = 57
    pdf.set_text_color(26, 42, 58)
    pdf.set_draw_color(210, 220, 232)
    pdf.set_font("ArialUni", "", 9.3)

    def row_line(left: str, right: str = "") -> None:
        nonlocal y
        pdf.set_xy(16, y)
        if right:
            pdf.cell(142, 7.5, left, border="B")
            pdf.cell(123, 7.5, right, border="B")
        else:
            pdf.cell(265, 7.5, left, border="B")
        y += 8.2

    row_line(f"Người/Đơn vị trả tiền (Applicant Name): {d['holderName']}")
    row_line(f"Số TK ghi Nợ (Debit Account No.): {d['accountCode']}", f"Tại Ngân hàng (With bank): {d['bankCode']} - {d['bankName']}")
    row_line(f"Địa chỉ bên trả (Debit Address): {d['address']}")
    row_line(f"Người/Đơn vị hưởng (Beneficiary Name): {c['holderName']}")
    row_line(f"Số TK ghi Có (Credit Account No.): {c['accountCode']}", f"Tại Ngân hàng (With bank): {c['bankCode']} - {c['bankName']}")
    row_line(f"Địa chỉ bên hưởng (Credit Address): {c['address']}")
    row_line(f"Số CCCD/CMND/HC (ID/PP No.): {c.get('idNumber') or ''}", "Ngày cấp:              Nơi cấp:")
    row_line(f"Số tiền bằng số (Amount in figures): {fmt_vnd(v['amount'])} {v['currency']}")
    row_line(f"Số tiền bằng chữ (Amount in words): {v['amountInWords']}")

    pdf.set_xy(16, y)
    pdf.cell(90, 7.5, f"Phí ngân hàng (Fee): {fmt_vnd(v['feeAmount'])} {v['currency']}", border="B")
    inc = v["feeType"] == "INCLUDING"
    draw_checkbox(pdf, 112, y + 2, inc)
    pdf.set_xy(118, y)
    pdf.cell(65, 7.5, "Phí trong (Including)", border="B")
    draw_checkbox(pdf, 188, y + 2, not inc)
    pdf.set_xy(194, y)
    pdf.cell(87, 7.5, "Phí ngoài (Excluding)", border="B")
    y += 8.2

    row_line(f"Nội dung (Remarks): {v['remarks']}")

    y += 5
    pdf.set_xy(16, y)
    pdf.set_fill_color(200, 16, 46)
    pdf.cell(265, 2.2, "", fill=True)
    y += 2.2
    pdf.set_xy(16, y)
    pdf.set_fill_color(196, 224, 245)
    pdf.set_text_color(10, 46, 92)
    pdf.set_font("ArialUni", "", 9.5)
    cw = 265 / 4
    for title in ("Kế toán trưởng", "Chủ tài khoản", "Giao dịch viên", "Kiểm soát viên"):
        pdf.cell(cw, 7, title, align="C", fill=True)
    pdf.set_xy(16, y + 7)
    pdf.set_font("ArialUni", "", 8)
    for sub in ("Chữ ký, họ tên (Chief Accountant)", "Chữ ký, họ tên và dấu (Acc. Holder)", "Teller", "Supervisor"):
        pdf.cell(cw, 24, sub, align="C", fill=True)


def render_vcb(pdf: FPDF, v: dict, logos: dict[str, Path]) -> None:
    pdf.add_page(orientation="L")
    d, c = v["debit"], v["credit"]
    pdf.set_draw_color(40, 60, 50)
    pdf.set_line_width(0.4)
    pdf.rect(14, 12, 271, 186)

    pdf.set_xy(14, 199)
    pdf.set_text_color(90, 100, 95)
    pdf.set_font("ArialUni", "", 7)
    pdf.cell(140, 4, "Form NHBL 04 - 06/99 · Liên 1: Lưu · Liên 2: Khách hàng")

    pdf.image(str(logos["VIETCOMBANK"]), x=18, y=15, h=13)
    pdf.set_xy(60, 15)
    pdf.set_text_color(40, 58, 48)
    pdf.set_font("ArialUni", "", 7.2)
    pdf.multi_cell(72, 3.6, "CHI NHÁNH ĐÀ NẴNG\nNGÂN HÀNG TMCP NGOẠI THƯƠNG VN\nMã VAT: 0100112437-004")

    pdf.set_xy(135, 14)
    pdf.set_text_color(20, 35, 28)
    pdf.set_font("ArialUni", "", 9.5)
    pdf.cell(140, 5, "CHỨNG TỪ GIAO ĐỊCH", align="C")
    pdf.set_xy(135, 19.5)
    pdf.set_text_color(0, 104, 56)
    pdf.set_font("ArialUni", "", 13.5)
    pdf.cell(140, 6.5, "ỦY NHIỆM CHI - PAYMENT ORDER", align="C")
    pdf.set_xy(135, 26)
    pdf.set_text_color(30, 40, 35)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(140, 5, f"Số (Ref): {v['voucherNo']}   |   Ngày (Date): {v['issueDate']}", align="C")
    pdf.line(14, 33, 285, 33)

    pdf.set_text_color(20, 35, 28)
    pdf.set_draw_color(70, 95, 80)
    pdf.set_line_width(0.25)

    pdf.set_xy(18, 36)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(126, 5.5, "ĐỀ NGHỊ GHI NỢ TÀI KHOẢN (Please Debit account):")
    pdf.rect(18, 42, 126, 42)
    pdf.set_xy(20, 43)
    pdf.cell(122, 8.5, f"SỐ TK GHI NỢ (Debit A/C No): {d['accountCode']}", border="B")
    pdf.set_xy(20, 52)
    pdf.cell(122, 8.5, f"TÊN TK GHI NỢ (Debit A/C name): {d['holderName']}", border="B")
    pdf.set_xy(20, 61)
    pdf.cell(122, 10, f"ĐỊA CHỈ NỢ (Debit Address): {d['address']}", border="B")
    pdf.set_xy(20, 72)
    pdf.cell(122, 10, f"TẠI NH NỢ (Debit Bank): {d['bankCode']} - {d['bankName']}")

    pdf.set_xy(18, 89)
    pdf.cell(126, 5.5, "& GHI CÓ TÀI KHOẢN (& Credit account):")
    pdf.rect(18, 95, 126, 44)
    pdf.set_xy(20, 96)
    pdf.cell(122, 9, f"SỐ TK GHI CÓ (Credit A/C No): {c['accountCode']}", border="B")
    pdf.set_xy(20, 105.5)
    pdf.cell(122, 9, f"TÊN TK GHI CÓ (Credit A/C name): {c['holderName']}", border="B")
    pdf.set_xy(20, 115)
    pdf.cell(122, 10, f"ĐỊA CHỈ CÓ (Credit Address): {c['address']}", border="B")
    pdf.set_xy(20, 126)
    pdf.cell(122, 10, f"TẠI NH CÓ (Credit Bank): {c['bankCode']} - {c['bankName']}")

    pdf.set_xy(150, 36)
    pdf.cell(90, 5.5, "SỐ TIỀN (With amount):")
    pdf.set_xy(242, 36)
    pdf.cell(39, 5.5, "PHÍ NH (Bank charges)", align="C")

    pdf.rect(150, 42, 90, 34)
    pdf.set_xy(152, 43)
    pdf.cell(64, 10, f"BẰNG SỐ (In figures): {fmt_vnd(v['amount'])}", border="B")
    pdf.set_xy(216, 43)
    pdf.cell(24, 10, v["currency"], align="C", border="LB")
    pdf.set_xy(152, 54)
    pdf.multi_cell(86, 5.2, f"BẰNG CHỮ (In words): {v['amountInWords']}")

    inc = v["feeType"] == "INCLUDING"
    pdf.set_xy(244, 43)
    pdf.set_font("ArialUni", "", 7.5)
    pdf.multi_cell(26, 3.8, "Phí trong\nIncluding")
    draw_checkbox(pdf, 273, 44.5, inc, 4.2)
    pdf.set_xy(244, 56)
    pdf.multi_cell(26, 3.8, "Phí ngoài\nExcluding")
    draw_checkbox(pdf, 273, 57.5, not inc, 4.2)

    pdf.set_xy(150, 82)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.multi_cell(131, 6, f"NỘI DUNG (Details of Payment): {v['remarks']}")

    pdf.set_xy(150, 108)
    pdf.cell(60, 5, "KẾ TOÁN TRƯỞNG KÝ", align="C")
    pdf.cell(71, 5, "CHỦ TÀI KHOẢN KÝ VÀ ĐÓNG DẤU", align="C")
    pdf.set_xy(150, 113)
    pdf.set_font("ArialUni", "", 7.5)
    pdf.cell(60, 4.5, "Chief Accountant", align="C")
    pdf.cell(71, 4.5, "Acc. Holder & Stamp", align="C")

    pdf.line(14, 144, 285, 144)
    pdf.set_xy(18, 146)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(95, 5.5, "DÀNH CHO NGÂN HÀNG (for Bank's Use only)")
    pdf.cell(80, 5.5, "MÃ VAT: 0100112437-004")

    pdf.set_xy(115, 160)
    pdf.cell(55, 6, "Thanh toán viên", align="C")
    pdf.cell(55, 6, "Kiểm soát", align="C")
    pdf.cell(55, 6, "Giám đốc", align="C")


def render_bidv(pdf: FPDF, v: dict, logos: dict[str, Path]) -> None:
    pdf.add_page(orientation="P")
    d, c = v["debit"], v["credit"]
    pdf.image(str(logos["BIDV"]), x=14, y=14, h=12)
    pdf.set_text_color(0, 107, 104)
    pdf.set_xy(65, 14)
    pdf.set_font("ArialUni", "", 15)
    pdf.cell(125, 7, "ỦY NHIỆM CHI", align="C")
    pdf.set_xy(65, 21)
    pdf.set_font("ArialUni", "", 11)
    pdf.cell(125, 6, "PAYMENT ORDER", align="C")

    pdf.set_xy(14, 30)
    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 9)
    pdf.cell(182, 6, f"Số/No: {v['voucherNo']}   |   Ngày/Date: {v['issueDate']}", align="R")

    y = 38
    pdf.set_draw_color(0, 107, 104)
    pdf.set_line_width(0.3)

    pdf.set_xy(14, y)
    pdf.set_fill_color(216, 238, 237)
    pdf.set_text_color(0, 84, 82)
    pdf.set_font("ArialUni", "", 9.5)
    pdf.cell(182, 9, f"  Tên tài khoản trích nợ/Dr A/C name: {d['holderName']}", border=1, fill=True)
    y += 9

    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 9)
    pdf.rect(14, y, 182, 24)
    pdf.set_xy(16, y + 1.5)
    pdf.cell(178, 7, f"Địa chỉ trích nợ/Dr Address: {d['address']}")
    pdf.set_xy(16, y + 9)
    pdf.cell(178, 7, f"Số tài khoản trích nợ/Dr A/C No: {d['accountCode']}")
    pdf.set_xy(16, y + 16.5)
    pdf.cell(178, 7, f"Tại Ngân hàng trích nợ/Dr Bank: {d['bankCode']} - {d['bankName']}")
    y += 24

    pdf.rect(14, y, 182, 19)
    pdf.set_xy(16, y + 1.5)
    pdf.cell(178, 7.5, f"Số tiền bằng số/Amount in figures: {fmt_vnd(v['amount'])} {v['currency']}")
    pdf.set_xy(16, y + 10)
    pdf.cell(178, 7.5, f"Số tiền bằng chữ/Amount in words: {v['amountInWords']}")
    y += 19

    inc = v["feeType"] == "INCLUDING"
    pdf.rect(14, y, 182, 22)
    pdf.set_xy(16, y + 2)
    pdf.cell(85, 6.5, f"Đề nghị quy đổi ra/Request for changing into: {v['currency']}")
    pdf.set_xy(16, y + 11)
    pdf.cell(85, 6.5, "Tỷ giá/Ex. rate: 1.0")
    pdf.line(103, y, 103, y + 22)
    draw_checkbox(pdf, 106, y + 2.5, inc, 3.4)
    pdf.set_xy(111, y + 1.5)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(82, 5.5, "Phí trong số tiền chuyển/Deduct")
    draw_checkbox(pdf, 106, y + 9, False, 3.4)
    pdf.set_xy(111, y + 8)
    pdf.cell(82, 5.5, "Phí thu từ tiền mặt/Fee in cash")
    draw_checkbox(pdf, 106, y + 15.5, not inc, 3.4)
    pdf.set_xy(111, y + 14.5)
    pdf.cell(82, 5.5, f"Phí thu từ tài khoản/Fee collected from A/C: {fmt_vnd(v['feeAmount'])} {v['currency']}")
    y += 22

    pdf.set_font("ArialUni", "", 9)
    pdf.set_xy(14, y)
    pdf.set_fill_color(242, 249, 249)
    pdf.cell(182, 8.5, f"  Người hưởng/Beneficiary: {c['holderName']}", border=1, fill=True)
    y += 8.5

    pdf.rect(14, y, 182, 28)
    pdf.set_xy(16, y + 1.5)
    pdf.cell(178, 6.5, f"Số CCCD/HC/ID No: {c.get('idNumber') or ''}   |   Ngày cấp/Date:   |   Nơi cấp/Place:")
    pdf.set_xy(16, y + 8)
    pdf.cell(178, 6.5, f"Địa chỉ người hưởng/Ben Address: {c['address']}")
    pdf.set_xy(16, y + 14.5)
    pdf.cell(178, 6.5, f"Số tài khoản/Ben's A/C No: {c['accountCode']}")
    pdf.set_xy(16, y + 21)
    pdf.cell(178, 6.5, f"Tại Ngân hàng hưởng/Ben Bank: {c['bankCode']} - {c['bankName']}")
    y += 28

    pdf.rect(14, y, 182, 16)
    pdf.set_xy(16, y + 2)
    pdf.multi_cell(178, 6, f"Nội dung/Remarks: {v['remarks']}")
    y += 20

    pdf.set_xy(14, y)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(182, 5, "Khách hàng xác nhận các thông tin trên là chính xác. / Please sign to confirm the above information is accurate.", align="C")
    y += 8
    pdf.set_xy(14, y)
    pdf.set_font("ArialUni", "", 8.5)
    cw = 182 / 4
    for title in ("Kế toán trưởng\nChief Accountant", "Chủ tài khoản\nAccount holder", "Giao dịch viên\nTeller", "Kiểm soát viên\nSupervisor"):
        x_cur = pdf.get_x()
        pdf.multi_cell(cw, 4.5, title, align="C")
        pdf.set_xy(x_cur + cw, y)

    pdf.set_xy(14, 260)
    pdf.set_text_color(0, 107, 104)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(140, 5, "Cảm ơn Quý khách đã sử dụng dịch vụ của BIDV!")
    pdf.cell(42, 5, "Mẫu số: C014", align="R")
    pdf.set_xy(14, 267)
    pdf.set_fill_color(0, 107, 104)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(182, 7, "  Ngân hàng TMCP Đầu tư và Phát triển Việt Nam   |   Website: www.bidv.com.vn   |   Hotline: 1900 9247", fill=True)


def render_agr(pdf: FPDF, v: dict, logos: dict[str, Path]) -> None:
    pdf.add_page(orientation="L")
    d, c = v["debit"], v["credit"]
    pdf.set_fill_color(158, 27, 50)
    pdf.rect(14, 12, 269, 2.2, style="F")

    pdf.image(str(logos["AGRIBANK"]), x=16, y=16, h=10.5)
    pdf.set_xy(17, 27.5)
    pdf.set_text_color(80, 40, 45)
    pdf.set_font("ArialUni", "", 7)
    pdf.cell(90, 3.8, "NGÂN HÀNG NÔNG NGHIỆP VÀ PTNT VIỆT NAM · CHI NHÁNH TP. ĐÀ NẴNG")

    pdf.set_xy(115, 17)
    pdf.set_text_color(158, 27, 50)
    pdf.set_font("ArialUni", "", 14.5)
    pdf.cell(85, 6.5, "ỦY NHIỆM CHI", align="C")
    pdf.set_xy(115, 23.5)
    pdf.set_text_color(40, 40, 40)
    pdf.set_font("ArialUni", "", 10)
    pdf.cell(85, 5, "Payment Order", align="C")
    pdf.set_xy(115, 28.5)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(85, 5, f"Ngày/Date: {v['issueDate']}", align="C")

    pdf.set_xy(210, 17)
    pdf.set_font("ArialUni", "", 8.2)
    pdf.multi_cell(71, 4.5, f"Số / No: {v['voucherNo']}\nLiên 1: Ngân hàng (Original Bank)\nLoại tiền tệ / Currency: {v['currency']}", align="R")

    pdf.set_draw_color(120, 60, 70)
    pdf.set_line_width(0.35)
    pdf.rect(14, 36, 269, 98)

    y = 38
    pdf.set_text_color(26, 42, 58)
    pdf.set_draw_color(210, 195, 198)
    pdf.set_font("ArialUni", "", 9)

    def agr_row(left: str, right: str) -> None:
        nonlocal y
        pdf.set_xy(17, y)
        pdf.cell(165, 7.5, left, border="B")
        pdf.cell(98, 7.5, right, border="B")
        y += 8.2

    agr_row(f"Khách hàng trả tiền (Applicant): {d['holderName']}", "Điện thoại (Tel): 0905123456")
    agr_row(f"Số tài khoản trả tiền (Debit Account No): {d['accountCode']}", f"Tại Agribank: {d['bankCode']} - {d['bankName']}")
    agr_row(f"Khách hàng thụ hưởng (Beneficiary): {c['holderName']}", "Điện thoại (Tel): 0913987654")
    agr_row(f"Số CMT/Hộ chiếu (ID/Passport No): {c.get('idNumber') or ''}", "Nơi cấp (Place of issue):")
    agr_row(f"Số tài khoản nhận (Credit Account No): {c['accountCode']}", f"Tại ngân hàng (At bank): {c['bankCode']} - {c['bankName']}")

    pdf.set_xy(17, y + 2)
    pdf.multi_cell(162, 5.5, f"Số tiền bằng chữ (Amount in words): {v['amountInWords']}")
    pdf.set_xy(17, y + 15)
    pdf.multi_cell(162, 5.5, f"Nội dung (Details): {v['remarks']}")

    pdf.line(182, y, 182, 134)
    pdf.set_xy(185, y + 2)
    pdf.set_font("ArialUni", "", 9.5)
    pdf.cell(95, 6.5, f"Số tiền bằng số (Amount in figures): {fmt_vnd(v['amount'])} {v['currency']}")
    inc = v["feeType"] == "INCLUDING"
    pdf.set_xy(185, y + 12)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(22, 6, "Phí (Charge):")
    draw_checkbox(pdf, 210, y + 13, inc, 3.6)
    pdf.set_xy(215, y + 12)
    pdf.cell(65, 6, "Phí trong (Charge included)")
    draw_checkbox(pdf, 210, y + 20, not inc, 3.6)
    pdf.set_xy(215, y + 19)
    pdf.cell(65, 6, "Phí ngoài (Charge excluded)")

    pdf.set_draw_color(120, 60, 70)
    pdf.rect(14, 136, 269, 20)
    pdf.set_xy(17, 138)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(100, 5, "Dành cho ngân hàng (For bank use only):")

    pdf.set_xy(14, 159)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(134, 5, "Khách hàng trả tiền (Applicant)", align="C")
    pdf.cell(67, 5, "Giao dịch viên (Teller)", align="C")
    pdf.cell(68, 5, "Kiểm soát (Supervisor)", align="C")
    pdf.set_xy(14, 164)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(67, 5, "Kế toán trưởng (Chief accountant)", align="C")
    pdf.cell(67, 5, "Chủ tài khoản (Account holder)", align="C")

    pdf.set_xy(14, 188)
    pdf.set_fill_color(158, 27, 50)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(269, 6.5, "www.agribank.com.vn  ", align="R", fill=True)


RENDERERS = {
    "VIETINBANK": render_vtb,
    "VIETCOMBANK": render_vcb,
    "BIDV": render_bidv,
    "AGRIBANK": render_agr,
}


def new_pdf() -> FPDF:
    pdf = FPDF(unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.add_font("ArialUni", "", FONT_PATH)
    return pdf


def extract_vouchers() -> list[dict]:
    mock_dir = ROOT / "mock"
    vouchers: list[dict] = []
    seen: set[tuple] = set()

    for p in sorted(mock_dir.glob("case-dn-?.xml")):
        s = parse_statement(p.read_bytes())
        ob, oa, on = s["owner"]
        for e in s["entries"]:
            if e["kind"] != "TRANSFER":
                continue
            ci = e["counter_identity"]
            ref = e["reference"] or e["source_id"]
            if e["direction"] == "OUT":
                sender = (ob, oa, on)
                receiver = ci if ci else ("UNRESOLVED", "CHUA-XAC-DINH", (e.get("counterparty") or {}).get("displayName") or "Chưa xác định")
            else:
                if not ci:
                    continue
                sender = ci
                receiver = (ob, oa, on)
            key = (ref, e["amount"], sender[1], receiver[1])
            if key in seen:
                continue
            seen.add(key)

            sb, tmpl, sb_name, s_acc = map_acc(sender[0], sender[1])
            rb, _, rb_name, r_acc = map_acc(receiver[0], receiver[1])
            idx = len(vouchers) + 1
            vouchers.append({
                "docType": "PAYMENT_ORDER",
                "templateBank": tmpl,
                "voucherNo": ref,
                "invoiceSign": f"{sb}-DN",
                "invoiceNo": f"{idx:07d}",
                "issueDate": e["source_timestamp"],
                "debit": {
                    "bankCode": sb,
                    "bankName": sb_name,
                    "accountCode": s_acc,
                    "holderName": sender[2] or sender[1],
                    "address": ADDRESSES[idx % len(ADDRESSES)],
                },
                "credit": {
                    "bankCode": rb,
                    "bankName": rb_name,
                    "accountCode": r_acc,
                    "holderName": receiver[2] or receiver[1],
                    "address": ADDRESSES[(idx + 2) % len(ADDRESSES)],
                    "idNumber": "048190002101" if rb == "UNRESOLVED" else None,
                },
                "amount": int(e["amount"]),
                "currency": e["currency"],
                "amountInWords": amount_words_vi(int(e["amount"])),
                "feeType": "INCLUDING" if idx % 4 == 0 else "EXCLUDING",
                "feeAmount": 0 if idx % 4 == 0 else 5500,
                "remarks": e["description"] or f"Chuyển khoản {ref}",
            })

    vouchers.sort(key=lambda x: (x["issueDate"], x["voucherNo"]))
    return vouchers


def main() -> None:
    logos = load_logos()
    vouchers = extract_vouchers()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    singles_dir = OUT_DIR / "singles"
    singles_dir.mkdir(parents=True, exist_ok=True)

    # Save master JSON
    master_json = OUT_DIR / "case-dn-big4-master.json"
    master_json.write_text(json.dumps({"documents": vouchers}, ensure_ascii=False, indent=2), encoding="utf-8")

    # Group by bank and generate 4 bank PDFs + 132 singles
    grouped: dict[str, list[dict]] = {"VIETINBANK": [], "VIETCOMBANK": [], "BIDV": [], "AGRIBANK": []}
    for idx, v in enumerate(vouchers, 1):
        tmpl = v["templateBank"]
        grouped[tmpl].append(v)
        single = new_pdf()
        RENDERERS[tmpl](single, v, logos)
        safe_ref = v["voucherNo"].replace("/", "-")
        single.output(str(singles_dir / f"{idx:03d}-{v['debit']['bankCode']}-{safe_ref}.pdf"))

    bank_files = [
        ("VIETINBANK", "01-VietinBank.pdf"),
        ("VIETCOMBANK", "02-Vietcombank.pdf"),
        ("BIDV", "03-BIDV.pdf"),
        ("AGRIBANK", "04-Agribank.pdf"),
    ]
    for tmpl, fname in bank_files:
        items = grouped[tmpl]
        pdf = new_pdf()
        for v in items:
            RENDERERS[tmpl](pdf, v, logos)
        out_path = OUT_DIR / fname
        pdf.output(str(out_path))
        print(f"Generated: {out_path.relative_to(ROOT)} ({len(items)} pages)")

    print(f"Generated {len(vouchers)} individual PDFs in {singles_dir.relative_to(ROOT)}/")
    print(f"Saved master JSON: {master_json.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
