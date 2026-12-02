import json
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[2]
FONT_PATH = "/Library/Fonts/Arial Unicode.ttf"

VOUCHERS = [
    {
        "docType": "PAYMENT_ORDER",
        "templateBank": "VIETCOMBANK",
        "voucherNo": "DN-101",
        "invoiceSign": "VCB-DN",
        "invoiceNo": "0000101",
        "issueDate": "2026-11-12T08:06:00+07:00",
        "debit": {
            "bankCode": "VCB",
            "bankName": "Vietcombank - CN Đà Nẵng",
            "accountCode": "TEST-DN-011",
            "holderName": "Võ Nguyễn Mai Phương",
            "address": "Sơn Trà, TP. Đà Nẵng",
        },
        "credit": {
            "bankCode": "VTB",
            "bankName": "VietinBank - CN Đà Nẵng",
            "accountCode": "TEST-DN-001",
            "holderName": "Nguyễn Hải Minh Châu",
            "address": "Hải Châu, TP. Đà Nẵng",
            "idNumber": "048190002101",
        },
        "amount": 48980000000,
        "currency": "VND",
        "amountInWords": "Bốn mươi tám tỷ chín trăm tám mươi triệu đồng chẵn",
        "feeType": "EXCLUDING",
        "feeAmount": 5500,
        "remarks": "Chuyển tiền theo yêu cầu",
    },
    {
        "docType": "PAYMENT_ORDER",
        "templateBank": "BIDV",
        "voucherNo": "DN-102",
        "invoiceSign": "BIDV-DN",
        "invoiceNo": "0000102",
        "issueDate": "2026-11-12T08:19:00+07:00",
        "debit": {
            "bankCode": "BIDV",
            "bankName": "BIDV - CN Hải Vân",
            "accountCode": "TEST-DN-012",
            "holderName": "Đặng Bình Nhật Nam",
            "address": "Ngũ Hành Sơn, TP. Đà Nẵng",
        },
        "credit": {
            "bankCode": "VTB",
            "bankName": "VietinBank - CN Đà Nẵng",
            "accountCode": "TEST-DN-001",
            "holderName": "Nguyễn Hải Minh Châu",
            "address": "Hải Châu, TP. Đà Nẵng",
            "idNumber": "048190002101",
        },
        "amount": 62508750000,
        "currency": "VND",
        "amountInWords": "Sáu mươi hai tỷ năm trăm linh tám triệu bảy trăm năm mươi nghìn đồng",
        "feeType": "EXCLUDING",
        "feeAmount": 5500,
        "remarks": "Thanh toán đơn 412",
    },
    {
        "docType": "PAYMENT_ORDER",
        "templateBank": "AGRIBANK",
        "voucherNo": "DN-103",
        "invoiceSign": "AGR-DN",
        "invoiceNo": "0000103",
        "issueDate": "2026-11-12T08:32:00+07:00",
        "debit": {
            "bankCode": "AGRIBANK",
            "bankName": "Agribank - CN TP. Đà Nẵng",
            "accountCode": "TEST-DN-013",
            "holderName": "Bùi Thanh Hồng Nhung",
            "address": "Liên Chiểu, TP. Đà Nẵng",
        },
        "credit": {
            "bankCode": "VTB",
            "bankName": "VietinBank - CN Đà Nẵng",
            "accountCode": "TEST-DN-001",
            "holderName": "Nguyễn Hải Minh Châu",
            "address": "Hải Châu, TP. Đà Nẵng",
            "idNumber": "048190002101",
        },
        "amount": 34365000000,
        "currency": "VND",
        "amountInWords": "Ba mươi bốn tỷ ba trăm sáu mươi lăm triệu đồng chẵn",
        "feeType": "INCLUDING",
        "feeAmount": 0,
        "remarks": "Chuyển khoản",
    },
    {
        "docType": "PAYMENT_ORDER",
        "templateBank": "VIETINBANK",
        "voucherNo": "DN-105",
        "invoiceSign": "VTB-DN",
        "invoiceNo": "0000105",
        "issueDate": "2026-11-12T09:03:00+07:00",
        "debit": {
            "bankCode": "VTB",
            "bankName": "VietinBank - CN Đà Nẵng",
            "accountCode": "TEST-DN-001",
            "holderName": "Nguyễn Hải Minh Châu",
            "address": "Hải Châu, TP. Đà Nẵng",
        },
        "credit": {
            "bankCode": "BIDV",
            "bankName": "BIDV - CN Đà Nẵng",
            "accountCode": "TEST-DN-002",
            "holderName": "Lê Hoàng Khánh Duy",
            "address": "Thanh Khê, TP. Đà Nẵng",
            "idNumber": "048091001234",
        },
        "amount": 83937500000,
        "currency": "VND",
        "amountInWords": "Tám mươi ba tỷ chín trăm ba mươi bảy triệu năm trăm nghìn đồng",
        "feeType": "EXCLUDING",
        "feeAmount": 5500,
        "remarks": "Chuyển khoản",
    },
    {
        "docType": "PAYMENT_ORDER",
        "templateBank": "VIETINBANK",
        "voucherNo": "DN-106",
        "invoiceSign": "VTB-DN",
        "invoiceNo": "0000106",
        "issueDate": "2026-11-12T09:05:00+07:00",
        "debit": {
            "bankCode": "VTB",
            "bankName": "VietinBank - CN Đà Nẵng",
            "accountCode": "TEST-DN-001",
            "holderName": "Nguyễn Hải Minh Châu",
            "address": "Hải Châu, TP. Đà Nẵng",
        },
        "credit": {
            "bankCode": "VCB",
            "bankName": "Vietcombank - CN Nam Đà Nẵng",
            "accountCode": "TEST-DN-003",
            "holderName": "Phạm An Thu Hà",
            "address": "Cẩm Lệ, TP. Đà Nẵng",
            "idNumber": "048195005678",
        },
        "amount": 54905000000,
        "currency": "VND",
        "amountInWords": "Năm mươi bốn tỷ chín trăm linh năm triệu đồng chẵn",
        "feeType": "EXCLUDING",
        "feeAmount": 5500,
        "remarks": "Thanh toán theo thỏa thuận",
    },
]


def _fmt_money(amount: int) -> str:
    return f"{amount:,}".replace(",", ".")


def _draw_footer(pdf: FPDF, accent_rgb: tuple[int, int, int], box_rgb: tuple[int, int, int], text_rgb: tuple[int, int, int]) -> None:
    pdf.ln(6)
    pdf.set_fill_color(*accent_rgb)
    pdf.cell(0, 1.8, "", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_fill_color(*box_rgb)
    pdf.set_text_color(*text_rgb)
    pdf.set_font("ArialUni", "", 9)
    col_w = 47.5
    for title in ("Kế toán trưởng", "Chủ tài khoản", "Giao dịch viên", "Kiểm soát viên"):
        pdf.cell(col_w, 7, title, fill=True, align="C")
    pdf.ln()
    pdf.set_font("ArialUni", "", 7.5)
    for sub in ("(Chữ ký, họ tên)", "(Chữ ký, họ tên và dấu)", "(Teller)", "(Supervisor)"):
        pdf.cell(col_w, 15, sub, fill=True, align="C")
    pdf.ln()


def render_vietinbank(pdf: FPDF, v: dict) -> None:
    pdf.add_page()
    d, c = v["debit"], v["credit"]
    fee_box = "[X] Phí trong   [ ] Phí ngoài" if v["feeType"] == "INCLUDING" else "[ ] Phí trong   [X] Phí ngoài"

    pdf.set_text_color(10, 46, 92)
    pdf.set_font("ArialUni", "", 11)
    pdf.cell(135, 7, "Ngân Hàng TMCP Công Thương Việt Nam", new_x="RIGHT", new_y="TOP")
    pdf.set_text_color(2, 83, 198)
    pdf.set_font("ArialUni", "", 14)
    pdf.cell(55, 7, "VietinBank", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.set_text_color(40, 58, 76)
    pdf.set_font("ArialUni", "", 10)
    pdf.cell(0, 5.5, "Chứng từ giao dịch", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(10, 46, 92)
    pdf.set_font("ArialUni", "", 15)
    pdf.cell(0, 7.5, "Ủy nhiệm chi  Payment order", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 9)
    pdf.cell(0, 6, f"Số (No.): {v['voucherNo']}   |   Ngày (Date): {v['issueDate']}", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.set_fill_color(203, 226, 245)
    pdf.set_text_color(10, 46, 92)
    pdf.set_font("ArialUni", "", 8.5)
    pdf.cell(0, 6.5, f"Ký hiệu: {v['invoiceSign']}   |   Số HĐ: {v['invoiceNo']}   |   Mẫu số 01GTGTKT2/027   |   Liên 1: Lưu - Copy 1: Bank's copy", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    rows = [
        f"Người/Đơn vị trả tiền (Applicant Name): {d['holderName']}",
        f"Số TK ghi Nợ (Debit Account No.): {d['accountCode']}   |   Tại Ngân hàng (With bank): {d['bankCode']} - {d['bankName']}",
        f"Địa chỉ bên trả (Debit Address): {d['address']}",
        f"Người/Đơn vị hưởng (Beneficiary Name): {c['holderName']}",
        f"Số TK ghi Có (Credit Account No.): {c['accountCode']}   |   Tại Ngân hàng (With bank): {c['bankCode']} - {c['bankName']}",
        f"Địa chỉ bên hưởng (Credit Address): {c['address']}",
        f"Số CCCD/CMND/HC (ID/PP No.): {c['idNumber']}   |   Ngày cấp: 2021-05-10   |   Nơi cấp: Cục CS QLHC về TTXH",
        f"Số tiền bằng số (Amount in figures): {_fmt_money(v['amount'])} {v['currency']}",
        f"Số tiền bằng chữ (Amount in words): {v['amountInWords']}",
        f"Phí ngân hàng (Fee): {_fmt_money(v['feeAmount'])} {v['currency']}   |   {fee_box}",
        f"Nội dung (Remarks): {v['remarks']}",
    ]
    pdf.set_text_color(26, 42, 58)
    pdf.set_draw_color(208, 218, 232)
    pdf.set_font("ArialUni", "", 9.2)
    for row in rows:
        pdf.cell(0, 7.5, row, border="B", new_x="LMARGIN", new_y="NEXT")

    _draw_footer(pdf, (200, 16, 46), (203, 226, 245), (10, 46, 92))


def render_vietcombank(pdf: FPDF, v: dict) -> None:
    pdf.add_page()
    d, c = v["debit"], v["credit"]
    fee_box = "[X] Phí trong   [ ] Phí ngoài" if v["feeType"] == "INCLUDING" else "[ ] Phí trong   [X] Phí ngoài"

    pdf.set_fill_color(0, 104, 56)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("ArialUni", "", 12)
    pdf.cell(135, 8.5, "NGÂN HÀNG TMCP NGOẠI THƯƠNG VIỆT NAM", fill=True, new_x="RIGHT", new_y="TOP")
    pdf.set_font("ArialUni", "", 13)
    pdf.cell(55, 8.5, "Vietcombank", align="R", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_text_color(0, 104, 56)
    pdf.set_font("ArialUni", "", 15)
    pdf.cell(0, 7.5, "ỦY NHIỆM CHI / PAYMENT ORDER", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 9)
    pdf.cell(0, 6, f"Số chứng từ (Ref No.): {v['voucherNo']}   |   Ngày lập (Date): {v['issueDate']}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_fill_color(230, 244, 236)
    pdf.set_text_color(0, 82, 44)
    pdf.set_font("ArialUni", "", 9.5)
    pdf.cell(0, 6.5, "Đề nghị ghi nợ tài khoản (Please Debit account)", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(26, 42, 58)
    pdf.set_draw_color(196, 224, 208)
    pdf.set_font("ArialUni", "", 9.2)
    for row in (
        f"Tên TK trích nợ (A/C name): {d['holderName']}",
        f"Số TK trích nợ (A/C No): {d['accountCode']}   |   Tại NH (With Bank): {d['bankCode']} - {d['bankName']}",
        f"Địa chỉ trích nợ (Address): {d['address']}",
    ):
        pdf.cell(0, 7.2, row, border="B", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(2)
    pdf.set_fill_color(230, 244, 236)
    pdf.set_text_color(0, 82, 44)
    pdf.set_font("ArialUni", "", 9.5)
    pdf.cell(0, 6.5, "& Ghi có tài khoản (& Credit account)", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 9.2)
    for row in (
        f"Tên TK thụ hưởng (A/C name): {c['holderName']}",
        f"Số TK thụ hưởng (A/C No): {c['accountCode']}   |   Tại NH (With Bank): {c['bankCode']} - {c['bankName']}",
        f"Địa chỉ thụ hưởng (Address): {c['address']}   |   CCCD/HC: {c['idNumber']}",
        f"Số tiền bằng số (Amount in figures): {_fmt_money(v['amount'])} {v['currency']}",
        f"Số tiền bằng chữ (Amount in words): {v['amountInWords']}",
        f"Phí chuyển tiền (Charges): {_fmt_money(v['feeAmount'])} {v['currency']}   |   {fee_box}",
        f"Nội dung thanh toán (Details of Payment): {v['remarks']}",
    ):
        pdf.cell(0, 7.2, row, border="B", new_x="LMARGIN", new_y="NEXT")

    _draw_footer(pdf, (0, 104, 56), (230, 244, 236), (0, 82, 44))


def render_bidv(pdf: FPDF, v: dict) -> None:
    pdf.add_page()
    d, c = v["debit"], v["credit"]
    fee_box = "[X] Phí trong   [ ] Phí ngoài" if v["feeType"] == "INCLUDING" else "[ ] Phí trong   [X] Phí ngoài"

    pdf.set_fill_color(0, 107, 104)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("ArialUni", "", 11.5)
    pdf.cell(145, 8.5, "NGÂN HÀNG TMCP ĐẦU TƯ VÀ PHÁT TRIỂN VIỆT NAM", fill=True, new_x="RIGHT", new_y="TOP")
    pdf.set_text_color(245, 184, 0)
    pdf.set_font("ArialUni", "", 14)
    pdf.cell(45, 8.5, "BIDV", align="R", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_text_color(0, 107, 104)
    pdf.set_font("ArialUni", "", 15)
    pdf.cell(0, 7.5, "ỦY NHIỆM CHI (PAYMENT ORDER)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 8.8)
    pdf.cell(0, 6, f"Mẫu số: C014   |   Số (No.): {v['voucherNo']}   |   Ngày (Date): {v['issueDate']}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    pdf.set_draw_color(184, 218, 216)
    pdf.set_font("ArialUni", "", 9.2)
    for row in (
        f"Tên tài khoản trích nợ (Dr A/C name): {d['holderName']}",
        f"Số tài khoản trích nợ (Dr A/C No): {d['accountCode']}   |   Tại Ngân hàng (At Bank): {d['bankCode']} - {d['bankName']}",
        f"Địa chỉ bên trích nợ (Address): {d['address']}",
        f"Người hưởng (Beneficiary): {c['holderName']}",
        f"Số tài khoản người hưởng (Ben's A/C No): {c['accountCode']}   |   Tại Ngân hàng (At Bank): {c['bankCode']} - {c['bankName']}",
        f"Địa chỉ người hưởng (Ben's Address): {c['address']}   |   Số CCCD/HC: {c['idNumber']}",
        f"Số tiền bằng số (Amount): {_fmt_money(v['amount'])} {v['currency']}",
        f"Số tiền bằng chữ (In words): {v['amountInWords']}",
        f"Phí dịch vụ (Fee): {_fmt_money(v['feeAmount'])} {v['currency']}   |   {fee_box}",
        f"Nội dung (Details): {v['remarks']}",
    ):
        pdf.cell(0, 7.6, row, border="B", new_x="LMARGIN", new_y="NEXT")

    _draw_footer(pdf, (245, 184, 0), (225, 242, 241), (0, 84, 82))


def render_agribank(pdf: FPDF, v: dict) -> None:
    pdf.add_page()
    d, c = v["debit"], v["credit"]
    fee_box = "[X] Phí trong   [ ] Phí ngoài" if v["feeType"] == "INCLUDING" else "[ ] Phí trong   [X] Phí ngoài"

    pdf.set_fill_color(158, 27, 50)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("ArialUni", "", 11)
    pdf.cell(145, 8.5, "NGÂN HÀNG NÔNG NGHIỆP VÀ PHÁT TRIỂN NÔNG THÔN VN", fill=True, new_x="RIGHT", new_y="TOP")
    pdf.set_font("ArialUni", "", 13)
    pdf.cell(45, 8.5, "AGRIBANK", align="R", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_text_color(158, 27, 50)
    pdf.set_font("ArialUni", "", 15)
    pdf.cell(0, 7.5, "ỦY NHIỆM CHI / PAYMENT ORDER", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 9)
    pdf.cell(0, 6, f"Số (No.): {v['voucherNo']}   |   Ngày (Date): {v['issueDate']}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    pdf.set_draw_color(230, 198, 204)
    pdf.set_font("ArialUni", "", 9.2)
    for row in (
        f"Tên đơn vị trả tiền (Applicant): {d['holderName']}",
        f"Số tài khoản trả tiền (Account No.): {d['accountCode']}   |   Tại Agribank: {d['bankCode']} - {d['bankName']}",
        f"Địa chỉ đơn vị trả tiền (Address): {d['address']}",
        f"Tên đơn vị thụ hưởng (Beneficiary): {c['holderName']}",
        f"Số tài khoản nhận tiền (Account No.): {c['accountCode']}   |   Tại ngân hàng (At Bank): {c['bankCode']} - {c['bankName']}",
        f"Địa chỉ đơn vị nhận tiền (Address): {c['address']}   |   Số CMT/CCCD: {c['idNumber']}",
        f"Số tiền bằng số (Amount in figures): {_fmt_money(v['amount'])} {v['currency']}",
        f"Số tiền bằng chữ (Amount in words): {v['amountInWords']}",
        f"Phí ngân hàng (Fee): {_fmt_money(v['feeAmount'])} {v['currency']}   |   {fee_box}",
        f"Nội dung thanh toán (Payment details): {v['remarks']}",
    ):
        pdf.cell(0, 7.6, row, border="B", new_x="LMARGIN", new_y="NEXT")

    _draw_footer(pdf, (158, 27, 50), (249, 235, 238), (120, 18, 36))


RENDERERS = {
    "VIETINBANK": render_vietinbank,
    "VIETCOMBANK": render_vietcombank,
    "BIDV": render_bidv,
    "AGRIBANK": render_agribank,
}


def create_pdf() -> FPDF:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_font("ArialUni", "", FONT_PATH)
    return pdf


def main() -> None:
    out_dir = ROOT / "mock" / "vouchers"
    out_dir.mkdir(parents=True, exist_ok=True)

    for v in VOUCHERS:
        pdf = create_pdf()
        RENDERERS[v["templateBank"]](pdf, v)
        tag = v["debit"]["bankCode"]
        path = out_dir / f"UNC-{tag}-{v['voucherNo']}.pdf"
        pdf.output(str(path))
        print(f"Generated: {path.relative_to(ROOT)} [{v['templateBank']}]")

    combined = create_pdf()
    for v in VOUCHERS:
        RENDERERS[v["templateBank"]](combined, v)
    combined_path = out_dir / "bo-uy-nhiem-chi-big4-dn.pdf"
    combined.output(str(combined_path))
    print(f"Generated: {combined_path.relative_to(ROOT)} ({len(VOUCHERS)} pages - Big 4)")

    json_path = out_dir / "bo-uy-nhiem-chi-big4-dn.json"
    json_path.write_text(json.dumps({"documents": VOUCHERS}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated: {json_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
