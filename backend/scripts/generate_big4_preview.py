from pathlib import Path
import math

from fpdf import FPDF
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
FONT_PATH = "/Library/Fonts/Arial Unicode.ttf"
LOGO_DIR = ROOT / "backend" / "scripts" / "_logos"
OUT_DIR = ROOT / "mock" / "vouchers"


def load_logos() -> dict[str, Path]:
    paths = {
        "VTB": LOGO_DIR / "logo_vtb.png",
        "VCB": LOGO_DIR / "logo_vcb.png",
        "BIDV": LOGO_DIR / "logo_bidv.png",
        "AGR": LOGO_DIR / "logo_agr.png",
    }
    for code, p in paths.items():
        if not p.is_file():
            raise FileNotFoundError(f"Missing official logo file for {code}: {p}")
    return paths


def fmt_vnd(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def draw_checkbox(pdf: FPDF, x: float, y: float, checked: bool, size: float = 3.6) -> None:
    pdf.set_draw_color(60, 80, 100)
    pdf.rect(x, y, size, size)
    if checked:
        pdf.set_draw_color(10, 46, 92)
        pdf.line(x + 0.6, y + 0.6, x + size - 0.6, y + size - 0.6)
        pdf.line(x + size - 0.6, y + 0.6, x + 0.6, y + size - 0.6)


def render_vtb_page(pdf: FPDF, logos: dict[str, Path]) -> None:
    pdf.add_page(orientation="L")
    # Outer light border
    pdf.set_draw_color(200, 215, 230)
    pdf.rect(10, 10, 277, 190)

    # Top brand row
    pdf.set_xy(16, 15)
    pdf.set_text_color(10, 46, 92)
    pdf.set_font("ArialUni", "", 11)
    pdf.cell(140, 7, "Ngân Hàng TMCP Công Thương Việt Nam")
    pdf.image(str(logos["VTB"]), x=235, y=12, h=14)

    # Center title
    pdf.set_xy(16, 25)
    pdf.set_text_color(60, 78, 96)
    pdf.set_font("ArialUni", "", 10.5)
    pdf.cell(265, 6, "Chứng từ giao dịch", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_xy(16, 31)
    pdf.set_text_color(10, 46, 92)
    pdf.set_font("ArialUni", "", 16)
    pdf.cell(265, 8, "Ủy nhiệm chi  Payment order", align="C")

    # No & Date
    pdf.set_xy(16, 40)
    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 9.5)
    pdf.cell(265, 6, "Số (No.): DN-105     Ngày (Date): 12/11/2026 09:03:00+07:00", align="R")

    # Light blue metadata strip (exact Mẫu số 01GTGTKT2/027)
    pdf.set_xy(16, 47)
    pdf.set_fill_color(196, 224, 245)
    pdf.set_text_color(10, 46, 92)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(62, 6.5, "  Ký hiệu (Invoice sign): VTB-DN", fill=True)
    pdf.cell(62, 6.5, "Số HĐ (Invoice No): 0000105", fill=True)
    pdf.cell(71, 6.5, "Mẫu số 01GTGTKT2/027", fill=True)
    pdf.cell(70, 6.5, "Liên 1: Lưu - Copy 1: Bank's copy  ", align="R", fill=True)

    # Form rows
    y = 57
    pdf.set_text_color(26, 42, 58)
    pdf.set_draw_color(210, 220, 232)
    pdf.set_font("ArialUni", "", 9.5)

    def row_line(left: str, right: str = "") -> None:
        nonlocal y
        pdf.set_xy(16, y)
        if right:
            pdf.cell(145, 7.5, left, border="B")
            pdf.cell(120, 7.5, right, border="B")
        else:
            pdf.cell(265, 7.5, left, border="B")
        y += 8.2

    row_line("Người/Đơn vị trả tiền (Applicant Name):  Nguyễn Hải Minh Châu")
    row_line("Số TK ghi Nợ (Debit Account No.):  109001234001", "Tại Ngân hàng (With bank):  VTB - VietinBank CN Đà Nẵng")
    row_line("Địa chỉ (Address):  128 Bạch Đằng, Quận Hải Châu, TP. Đà Nẵng")
    row_line("Người/Đơn vị hưởng (Beneficiary Name):  Lê Hoàng Khánh Duy")
    row_line("Số TK ghi Có (Credit Account No.):  56110000123002", "Tại Ngân hàng (With bank):  BIDV - BIDV CN Đà Nẵng")
    row_line("Địa chỉ (Address):  45 Nguyễn Văn Linh, Quận Thanh Khê, TP. Đà Nẵng")
    row_line("Số CCCD/CMND/HC (ID/PP No.):  ", "Ngày cấp:              Nơi cấp:")
    row_line(f"Số tiền bằng số (Amount in figures):  {fmt_vnd(83937500000)} VND")
    row_line("Số tiền bằng chữ (Amount in words):  Tám mươi ba tỷ chín trăm ba mươi bảy triệu năm trăm nghìn đồng")

    # Fee row with real drawn checkboxes
    pdf.set_xy(16, y)
    pdf.cell(90, 7.5, "Phí ngân hàng (Fee):  5.500 VND", border="B")
    draw_checkbox(pdf, 112, y + 2, False)
    pdf.set_xy(118, y)
    pdf.cell(65, 7.5, "Phí trong (Including)", border="B")
    draw_checkbox(pdf, 188, y + 2, True)
    pdf.set_xy(194, y)
    pdf.cell(87, 7.5, "Phí ngoài (Excluding)", border="B")
    y += 8.2

    row_line("Nội dung (Remarks):  Chuyển khoản thanh toán theo thỏa thuận DN-105")

    # Red VietinBank divider + Light blue signature box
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


def render_vcb_page(pdf: FPDF, logos: dict[str, Path]) -> None:
    pdf.add_page(orientation="L")
    # Outer frame
    pdf.set_draw_color(40, 60, 50)
    pdf.set_line_width(0.4)
    pdf.rect(14, 12, 271, 186)

    # Vertical left margin text (simulated clean footer/margin code)
    pdf.set_xy(14, 199)
    pdf.set_text_color(90, 100, 95)
    pdf.set_font("ArialUni", "", 7)
    pdf.cell(140, 4, "Form NHBL 04 - 06/99 · Liên 1: Lưu · Liên 2: Khách hàng")

    # Header: Modern green Vietcombank logo + branch info on left, title centered
    pdf.image(str(logos["VCB"]), x=18, y=15, h=13)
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
    pdf.cell(140, 5, "Số (Ref): DN-101    |    Ngày (Date): 12/11/2026 08:06:00+07:00", align="C")

    pdf.line(14, 33, 285, 33)

    # LEFT COLUMN (x=18..146): 2 stacked bordered boxes (Debit & Credit)
    pdf.set_text_color(20, 35, 28)
    pdf.set_draw_color(70, 95, 80)
    pdf.set_line_width(0.25)

    # Debit Box
    pdf.set_xy(18, 36)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(126, 5.5, "ĐỀ NGHỊ GHI NỢ TÀI KHOẢN (Please Debit account):")
    pdf.rect(18, 42, 126, 42)
    pdf.set_xy(20, 43)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(122, 8.5, "SỐ TK (A/C No):  0041000201", border="B")
    pdf.set_xy(20, 52)
    pdf.cell(122, 8.5, "TÊN TK (A/C name):  Võ Nguyễn Mai Phương", border="B")
    pdf.set_xy(20, 61)
    pdf.cell(122, 10, "ĐỊA CHỈ (Address):  18 Phạm Văn Đồng, Sơn Trà, Đà Nẵng", border="B")
    pdf.set_xy(20, 72)
    pdf.cell(122, 10, "TẠI NH (With Bank):  VCB - Vietcombank CN Đà Nẵng")

    # Credit Box
    pdf.set_xy(18, 89)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(126, 5.5, "& GHI CÓ TÀI KHOẢN (& Credit account):")
    pdf.rect(18, 95, 126, 44)
    pdf.set_xy(20, 96)
    pdf.cell(122, 9, "SỐ TK (A/C No):  109001234001", border="B")
    pdf.set_xy(20, 105.5)
    pdf.cell(122, 9, "TÊN TK (A/C name):  Nguyễn Hải Minh Châu", border="B")
    pdf.set_xy(20, 115)
    pdf.cell(122, 10, "ĐỊA CHỈ (Address):  128 Bạch Đằng, Hải Châu, Đà Nẵng", border="B")
    pdf.set_xy(20, 126)
    pdf.cell(122, 10, "TẠI NH (With Bank):  VTB - VietinBank CN Đà Nẵng")

    # RIGHT COLUMN (x=150..281): Amount + Charges + Remarks + Customer Signatures
    pdf.set_xy(150, 36)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(90, 5.5, "SỐ TIỀN (With amount):")
    pdf.set_xy(242, 36)
    pdf.cell(39, 5.5, "PHÍ NH (Bank charges)", align="C")

    # Amount box
    pdf.rect(150, 42, 90, 34)
    pdf.set_xy(152, 43)
    pdf.cell(64, 10, f"BẰNG SỐ (In figures): {fmt_vnd(48980000000)}", border="B")
    pdf.set_xy(216, 43)
    pdf.cell(24, 10, "VND", align="C", border="LB")
    pdf.set_xy(152, 54)
    pdf.multi_cell(86, 5.2, "BẰNG CHỮ (In words): Bốn mươi tám tỷ chín trăm tám mươi triệu đồng chẵn")

    # Bank charges checkboxes
    pdf.set_xy(244, 43)
    pdf.set_font("ArialUni", "", 7.5)
    pdf.multi_cell(26, 3.8, "Phí trong\nIncluding")
    draw_checkbox(pdf, 273, 44.5, False, 4.2)
    pdf.set_xy(244, 56)
    pdf.multi_cell(26, 3.8, "Phí ngoài\nExcluding")
    draw_checkbox(pdf, 273, 57.5, True, 4.2)

    # Remarks
    pdf.set_xy(150, 82)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.multi_cell(131, 6, "NỘI DUNG (Details of Payment): Chuyển tiền theo yêu cầu DN-101\n....................................................................................................")

    # Customer signatures
    pdf.set_xy(150, 108)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(60, 5, "KẾ TOÁN TRƯỞNG KÝ", align="C")
    pdf.cell(71, 5, "CHỦ TÀI KHOẢN KÝ VÀ ĐÓNG DẤU", align="C")
    pdf.set_xy(150, 113)
    pdf.set_font("ArialUni", "", 7.5)
    pdf.cell(60, 4.5, "Chief Accountant", align="C")
    pdf.cell(71, 4.5, "Acc. Holder & Stamp", align="C")

    # BOTTOM BANK USE SECTION
    pdf.line(14, 144, 285, 144)
    pdf.set_xy(18, 146)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(95, 5.5, "DÀNH CHO NGÂN HÀNG (for Bank's Use only)")
    pdf.cell(80, 5.5, "MÃ VAT: 0100112437-004")

    pdf.set_xy(115, 160)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(55, 6, "Thanh toán viên", align="C")
    pdf.cell(55, 6, "Kiểm soát", align="C")
    pdf.cell(55, 6, "Giám đốc", align="C")


def render_bidv_page(pdf: FPDF, logos: dict[str, Path]) -> None:
    pdf.add_page(orientation="P")
    # Header: Official BIDV logo on left, title centered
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
    pdf.cell(182, 6, "Số/No: DN-102     |     Ngày/Date: 12/11/2026 08:19:00+07:00", align="R")

    # Single-column stacked bordered table (exact Mẫu số C014)
    y = 38
    pdf.set_draw_color(0, 107, 104)
    pdf.set_line_width(0.3)

    # Row 1: Teal-shaded header bar
    pdf.set_xy(14, y)
    pdf.set_fill_color(216, 238, 237)
    pdf.set_text_color(0, 84, 82)
    pdf.set_font("ArialUni", "", 9.5)
    pdf.cell(182, 9, "  Tên tài khoản trích nợ/Dr A/C name:  Đặng Bình Nhật Nam", border=1, fill=True)
    y += 9

    # Row 2: Debit details
    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 9)
    pdf.rect(14, y, 182, 24)
    pdf.set_xy(16, y + 1.5)
    pdf.cell(178, 7, "Địa chỉ/Address:  88 Võ Nguyên Giáp, Ngũ Hành Sơn, TP. Đà Nẵng")
    pdf.set_xy(16, y + 9)
    pdf.cell(178, 7, "Số tài khoản trích nợ/Dr A/C No:  56110000123012")
    pdf.set_xy(16, y + 16.5)
    pdf.cell(178, 7, "Tại Ngân hàng/At Bank:  BIDV - TMCP Đầu tư và Phát triển Việt Nam - CN Hải Vân")
    y += 24

    # Row 3: Amount
    pdf.rect(14, y, 182, 19)
    pdf.set_xy(16, y + 1.5)
    pdf.cell(178, 7.5, f"Số tiền bằng số/Amount in figures:  {fmt_vnd(62508750000)} VND")
    pdf.set_xy(16, y + 10)
    pdf.cell(178, 7.5, "Số tiền bằng chữ/Amount in words:  Sáu mươi hai tỷ năm trăm linh tám triệu bảy trăm năm mươi nghìn đồng")
    y += 19

    # Row 4: FX + 3 Fee checkboxes
    pdf.rect(14, y, 182, 22)
    pdf.set_xy(16, y + 2)
    pdf.cell(85, 6.5, "Đề nghị quy đổi ra/Request for changing into: VND")
    pdf.set_xy(16, y + 11)
    pdf.cell(85, 6.5, "Tỷ giá/Ex. rate: 1.0")
    pdf.line(103, y, 103, y + 22)
    draw_checkbox(pdf, 106, y + 2.5, False, 3.4)
    pdf.set_xy(111, y + 1.5)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(82, 5.5, "Phí trong số tiền chuyển/Deduct")
    draw_checkbox(pdf, 106, y + 9, False, 3.4)
    pdf.set_xy(111, y + 8)
    pdf.cell(82, 5.5, "Phí thu từ tiền mặt/Fee in cash")
    draw_checkbox(pdf, 106, y + 15.5, True, 3.4)
    pdf.set_xy(111, y + 14.5)
    pdf.cell(82, 5.5, "Phí thu từ tài khoản/Fee collected from A/C: 5.500 VND")
    y += 22

    # Row 5-6: Beneficiary
    pdf.set_font("ArialUni", "", 9)
    pdf.set_xy(14, y)
    pdf.set_fill_color(242, 249, 249)
    pdf.cell(182, 8.5, "  Người hưởng/Beneficiary:  Nguyễn Hải Minh Châu", border=1, fill=True)
    y += 8.5

    pdf.rect(14, y, 182, 28)
    pdf.set_xy(16, y + 1.5)
    pdf.cell(178, 6.5, "Số CCCD/HC/ID No:                      Ngày cấp/Date:                Nơi cấp/Place:")
    pdf.set_xy(16, y + 8)
    pdf.cell(178, 6.5, "Địa chỉ/Address:  128 Bạch Đằng, Hải Châu, TP. Đà Nẵng")
    pdf.set_xy(16, y + 14.5)
    pdf.cell(178, 6.5, "Số tài khoản/Ben's A/C No:  109001234001")
    pdf.set_xy(16, y + 21)
    pdf.cell(178, 6.5, "Tại Ngân hàng/At Bank:  VTB - VietinBank CN Đà Nẵng")
    y += 28

    # Row 7: Remarks
    pdf.rect(14, y, 182, 16)
    pdf.set_xy(16, y + 2)
    pdf.multi_cell(178, 6, "Nội dung/Remarks:  Thanh toán đơn 412 (DN-102)")
    y += 20

    # Confirmation + 4-column signature row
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

    # BIDV Page Footer
    pdf.set_xy(14, 260)
    pdf.set_text_color(0, 107, 104)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(140, 5, "Cảm ơn Quý khách đã sử dụng dịch vụ của BIDV!")
    pdf.cell(42, 5, "Mẫu số: C014", align="R")
    pdf.set_xy(14, 267)
    pdf.set_fill_color(0, 107, 104)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(182, 7, "  Ngân hàng TMCP Đầu tư và Phát triển Việt Nam   |   Website: www.bidv.com.vn   |   Hotline: 1900 9247", fill=True)


def render_agribank_page(pdf: FPDF, logos: dict[str, Path]) -> None:
    pdf.add_page(orientation="L")
    # Thin maroon top accent bar
    pdf.set_fill_color(158, 27, 50)
    pdf.rect(14, 12, 269, 2.2, style="F")

    # Header: Official Agribank logo on left, title centered, No/Copy/Currency on right
    pdf.image(str(logos["AGR"]), x=16, y=16, h=10.5)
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
    pdf.cell(85, 5, "Ngày/Date: 12/11/2026 08:32:00+07:00", align="C")

    pdf.set_xy(210, 17)
    pdf.set_font("ArialUni", "", 8.2)
    pdf.multi_cell(71, 4.5, "Số / No: DN-103\nLiên 1: Ngân hàng (Original Bank)\nLoại tiền tệ / Currency: VND", align="R")

    # Main rounded-corner boxed table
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

    agr_row("Khách hàng trả tiền (Applicant):  Bùi Thanh Hồng Nhung", "Điện thoại (Tel):  0905123456")
    agr_row("Số tài khoản (Account No):  2000206123013", "Tại Agribank:  AGRIBANK - CN TP. Đà Nẵng")
    agr_row("Khách hàng thụ hưởng (Beneficiary):  Nguyễn Hải Minh Châu", "Điện thoại (Tel):  0913987654")
    agr_row("Số CMT/Hộ chiếu (ID/Passport No):                    Ngày cấp:", "Nơi cấp (Place of issue):")
    agr_row("Số tài khoản nhận (Account No):  109001234001", "Tại ngân hàng (At bank):  VTB - VietinBank CN Đà Nẵng")

    # Middle split row: Left = Amount in words + Details; Right = Amount in figures + Charge checkboxes
    pdf.set_xy(17, y + 2)
    pdf.multi_cell(162, 5.5, "Số tiền bằng chữ (Amount in words): Ba mươi bốn tỷ ba trăm sáu mươi lăm triệu đồng chẵn")
    pdf.set_xy(17, y + 15)
    pdf.multi_cell(162, 5.5, "Nội dung (Details): Chuyển khoản DN-103")

    pdf.line(182, y, 182, 134)
    pdf.set_xy(185, y + 2)
    pdf.set_font("ArialUni", "", 9.5)
    pdf.cell(95, 6.5, f"Số tiền bằng số (Amount in figures): {fmt_vnd(34365000000)} VND")
    pdf.set_xy(185, y + 12)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(22, 6, "Phí (Charge):")
    draw_checkbox(pdf, 210, y + 13, True, 3.6)
    pdf.set_xy(215, y + 12)
    pdf.cell(65, 6, "Phí trong (Charge included)")
    draw_checkbox(pdf, 210, y + 20, False, 3.6)
    pdf.set_xy(215, y + 19)
    pdf.cell(65, 6, "Phí ngoài (Charge excluded)")

    # Lower Bank Use band
    pdf.set_draw_color(120, 60, 70)
    pdf.rect(14, 136, 269, 20)
    pdf.set_xy(17, 138)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(100, 5, "Dành cho ngân hàng (For bank use only):")

    # Signatures
    pdf.set_xy(14, 159)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(134, 5, "Khách hàng trả tiền (Applicant)", align="C")
    pdf.cell(67, 5, "Giao dịch viên (Teller)", align="C")
    pdf.cell(68, 5, "Kiểm soát (Supervisor)", align="C")
    pdf.set_xy(14, 164)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(67, 5, "Kế toán trưởng (Chief accountant)", align="C")
    pdf.cell(67, 5, "Chủ tài khoản (Account holder)", align="C")

    # Maroon footer bar
    pdf.set_xy(14, 188)
    pdf.set_fill_color(158, 27, 50)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("ArialUni", "", 8)
    pdf.cell(269, 6.5, "www.agribank.com.vn  ", align="R", fill=True)


def make_pdf() -> FPDF:
    pdf = FPDF(unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.add_font("ArialUni", "", FONT_PATH)
    return pdf


def main() -> None:
    logos = load_logos()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Combined 4-page preview PDF
    combined = make_pdf()
    render_vtb_page(combined, logos)
    render_vcb_page(combined, logos)
    render_bidv_page(combined, logos)
    render_agribank_page(combined, logos)
    out_all = OUT_DIR / "preview-big4-sample.pdf"
    combined.output(str(out_all))
    print(f"Generated 4-page preview: {out_all.relative_to(ROOT)}")

    # Also save 1-page PDFs for Quick Look PNG preview
    for name, fn in (
        ("preview-vtb.pdf", render_vtb_page),
        ("preview-vcb.pdf", render_vcb_page),
        ("preview-bidv.pdf", render_bidv_page),
        ("preview-agr.pdf", render_agribank_page),
    ):
        p = make_pdf()
        fn(p, logos)
        p.output(str(LOGO_DIR / name))


if __name__ == "__main__":
    main()
