"""Sinh 40 chứng từ PDF Big 4 cho 4 lưới độc lập mới (#2 Vòng tròn, #3 Chia nhỏ <400tr, #4 Ngoài giờ, #5 Giao dịch sạch)."""

from pathlib import Path
import sys

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from scripts.generate_big4_full import (  # noqa: E402
    FONT_PATH,
    amount_words_vi,
    load_logos,
    render_agr,
    render_bidv,
    render_vcb,
    render_vtb,
)

SINGLES_DIR = ROOT / "mock" / "vouchers" / "big4" / "singles"

RENDERERS = {
    "VTB": render_vtb,
    "VCB": render_vcb,
    "BIDV": render_bidv,
    "AGRIBANK": render_agr,
}


def acc(bank_code: str, bank_name: str, code: str, name: str, addr: str) -> dict:
    return {
        "bankCode": bank_code,
        "bankName": bank_name,
        "accountCode": code,
        "holderName": name,
        "address": addr,
        "idNumber": None,
    }


def build_vouchers() -> list[dict]:
    items: list[dict] = []

    # --- LƯỚI #2: VÒNG TRÒN HÓA ĐƠN (Circular Trading A -> B -> C -> D -> A) ---
    c_a = acc("VTB", "VietinBank - CN Đà Nẵng", "109001234701", "Công ty TNHH Thương mại Thiên Long", "15 Trần Phú, Hải Châu, Đà Nẵng")
    c_b = acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000702", "Công ty CP Vật liệu Bình Minh", "42 Lê Lợi, Hải Châu, Đà Nẵng")
    c_c = acc("BIDV", "BIDV - CN Hải Vân", "56110000123703", "Công ty TNHH Xây dựng Hồng Phát", "89 Hùng Vương, Thanh Khê, Đà Nẵng")
    c_d = acc("AGRIBANK", "Agribank - CN Nam Đà Nẵng", "2000206456704", "Công ty TNHH Logistics Đại Dương", "120 Ngũ Hành Sơn, Đà Nẵng")

    circular_legs = [
        ("DN-CIR-01", "2026-10-12T09:10:00+07:00", c_a, c_b, 8_500_000_000, "Thanh toan hoa don thep cuon dot 1"),
        ("DN-CIR-02", "2026-10-12T09:28:00+07:00", c_b, c_c, 8_420_000_000, "Thanh toan hop dong cung ung vat tu dot 1"),
        ("DN-CIR-03", "2026-10-12T09:44:00+07:00", c_c, c_d, 8_350_000_000, "Thanh toan cuoc van tai kho bai dot 1"),
        ("DN-CIR-04", "2026-10-12T10:02:00+07:00", c_d, c_a, 8_290_000_000, "Hoan ung hop dong thuong mai dot 1"),
        ("DN-CIR-05", "2026-10-15T14:05:00+07:00", c_a, c_b, 6_200_000_000, "Thanh toan hoa don thep cuon dot 2"),
        ("DN-CIR-06", "2026-10-15T14:22:00+07:00", c_b, c_c, 6_140_000_000, "Thanh toan hop dong cung ung vat tu dot 2"),
        ("DN-CIR-07", "2026-10-15T14:40:00+07:00", c_c, c_d, 6_080_000_000, "Thanh toan cuoc van tai kho bai dot 2"),
        ("DN-CIR-08", "2026-10-15T14:55:00+07:00", c_d, c_a, 6_010_000_000, "Hoan ung hop dong thuong mai dot 2"),
        ("DN-CIR-09", "2026-10-18T10:15:00+07:00", c_a, c_c, 3_900_000_000, "Ung truoc hop dong thi cong"),
        ("DN-CIR-10", "2026-10-18T11:05:00+07:00", c_c, c_a, 3_860_000_000, "Tat toan hop dong thi cong"),
    ]

    # --- LƯỚI #3: CHIA NHỎ NÉ NGƯỠNG 400 TRIỆU (Structuring 360-395M) ---
    s_hub = acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000801", "Trần Quốc Bảo", "22 Nguyễn Văn Linh, Đà Nẵng")
    s_peers = [
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234802", "Lê Thị Kim Oanh", "14 Điện Biên Phủ, Đà Nẵng"),
        acc("BIDV", "BIDV - CN Hải Vân", "56110000123803", "Nguyễn Văn Hùng", "77 Tôn Đức Thắng, Đà Nẵng"),
        acc("AGRIBANK", "Agribank - CN TP. Đà Nẵng", "2000206123804", "Phạm Minh Khoa", "51 Cách Mạng Tháng 8, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234805", "Võ Thị Thanh Thảo", "33 Hoàng Diệu, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000806", "Đoàn Ngọc Dũng", "19 Phan Châu Trinh, Đà Nẵng"),
    ]
    structuring_legs = [
        ("DN-STR-01", "2026-10-20T08:15:00+07:00", s_peers[0], s_hub, 390_000_000, "Chuyen tien gop von"),
        ("DN-STR-02", "2026-10-20T08:25:00+07:00", s_peers[1], s_hub, 385_000_000, "Chuyen tien dat coc"),
        ("DN-STR-03", "2026-10-20T08:35:00+07:00", s_peers[2], s_hub, 395_000_000, "Chuyen tien thanh toan"),
        ("DN-STR-04", "2026-10-20T08:50:00+07:00", s_hub, s_peers[3], 380_000_000, "Chi tien mat tai quay"),
        ("DN-STR-05", "2026-10-20T09:05:00+07:00", s_hub, s_peers[4], 392_000_000, "Chuyen khoan ca nhan"),
        ("DN-STR-06", "2026-10-21T08:10:00+07:00", s_peers[0], s_hub, 375_000_000, "Chuyen tien bo sung"),
        ("DN-STR-07", "2026-10-21T08:22:00+07:00", s_peers[1], s_hub, 388_000_000, "Chuyen tien thanh toan dot 2"),
        ("DN-STR-08", "2026-10-21T08:40:00+07:00", s_hub, s_peers[2], 390_000_000, "Hoan tra tien mat"),
        ("DN-STR-09", "2026-10-21T09:00:00+07:00", s_hub, s_peers[3], 370_000_000, "Chi ho ca nhan"),
        ("DN-STR-10", "2026-10-21T09:15:00+07:00", s_hub, s_peers[4], 394_000_000, "Tat toan giao dich le"),
    ]

    # --- LƯỚI #4: GIAO DỊCH NGOÀI GIỜ (21:00 - 02:30) ---
    o_1 = acc("BIDV", "BIDV - CN Hải Vân", "56110000123911", "Hồ Quang Khải", "102 Nguyễn Tri Phương, Đà Nẵng")
    o_2 = acc("AGRIBANK", "Agribank - CN TP. Đà Nẵng", "2000206123912", "Ngô Bích Ngọc", "66 Ông Ích Khiêm, Đà Nẵng")
    o_3 = acc("VTB", "VietinBank - CN Đà Nẵng", "109001234913", "Công ty TNHH Giải pháp Số Đông Á", "09 Quang Trung, Đà Nẵng")
    o_4 = acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000914", "Lương Hoàng Nam", "28 Bạch Đằng, Đà Nẵng")
    offhour_legs = [
        ("DN-NIGHT-01", "2026-10-25T22:15:00+07:00", o_1, o_2, 1_800_000_000, "Chuyen khoan ngoai gio dot 1"),
        ("DN-NIGHT-02", "2026-10-25T22:40:00+07:00", o_2, o_3, 1_750_000_000, "Thanh toan dich vu phan mem"),
        ("DN-NIGHT-03", "2026-10-25T23:10:00+07:00", o_3, o_4, 1_720_000_000, "Chuyen tiep chi phi ha tang"),
        ("DN-NIGHT-04", "2026-10-25T23:35:00+07:00", o_4, o_1, 1_690_000_000, "Hoan chuyen khoan ngoai gio"),
        ("DN-NIGHT-05", "2026-10-26T00:25:00+07:00", o_1, o_3, 2_100_000_000, "Chuyen khoan dem dot 2"),
        ("DN-NIGHT-06", "2026-10-26T00:55:00+07:00", o_3, o_2, 2_050_000_000, "Chi tra hoa hong dem"),
        ("DN-NIGHT-07", "2026-10-26T01:20:00+07:00", o_2, o_4, 2_010_000_000, "Chuyen khoan nhanh 24/7"),
        ("DN-NIGHT-08", "2026-10-26T01:50:00+07:00", o_4, o_1, 1_980_000_000, "Tat toan giao dich dem"),
    ]

    # --- LƯỚI #5: GIAO DỊCH SẠCH / BÌNH THƯỜNG (Doanh nghiệp & Cá nhân minh bạch) ---
    cl_co = acc("VTB", "VietinBank - CN Đà Nẵng", "109001234601", "Công ty CP Thực phẩm Xanh Miền Trung", "200 Duy Tân, Hải Châu, Đà Nẵng")
    cl_sup1 = acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000602", "Công ty TNHH Bao bì An Phú", "12 Nguyễn Hữu Thọ, Đà Nẵng")
    cl_sup2 = acc("BIDV", "BIDV - CN Hải Vân", "56110000123603", "Công ty TNHH Vận tải Biển Xanh", "45 Yết Kiêu, Sơn Trà, Đà Nẵng")
    cl_emp1 = acc("VTB", "VietinBank - CN Đà Nẵng", "109001234604", "Nguyễn Thị Mai Anh", "30 Phan Đăng Lưu, Đà Nẵng")
    cl_emp2 = acc("AGRIBANK", "Agribank - CN Nam Đà Nẵng", "2000206456605", "Trần Văn Đức", "18 Ngô Quyền, Đà Nẵng")
    clean_legs = [
        ("DN-CLEAN-01", "2026-10-05T10:15:00+07:00", cl_co, cl_sup1, 125_000_000, "Thanh toan tien bao bi thang 10 theo HD 102"),
        ("DN-CLEAN-02", "2026-10-08T14:20:00+07:00", cl_co, cl_sup2, 84_500_000, "Thanh toan cuoc van chuyen hang hoa thang 10"),
        ("DN-CLEAN-03", "2026-10-10T09:30:00+07:00", cl_co, cl_emp1, 24_500_000, "Chi tra luong thang 10/2026"),
        ("DN-CLEAN-04", "2026-10-10T09:35:00+07:00", cl_co, cl_emp2, 22_000_000, "Chi tra luong thang 10/2026"),
        ("DN-CLEAN-05", "2026-11-05T10:10:00+07:00", cl_co, cl_sup1, 132_000_000, "Thanh toan tien bao bi thang 11 theo HD 115"),
        ("DN-CLEAN-06", "2026-11-08T15:05:00+07:00", cl_co, cl_sup2, 79_000_000, "Thanh toan cuoc van chuyen hang hoa thang 11"),
    ]

    all_legs = circular_legs + structuring_legs + offhour_legs + clean_legs
    for idx, (vno, dt, deb, cred, amt, rem) in enumerate(all_legs, 1):
        items.append({
            "voucherNo": vno,
            "invoiceSign": f"NW/26E",
            "invoiceNo": f"{9000 + idx:07d}",
            "issueDate": dt,
            "amount": amt,
            "currency": "VND",
            "amountInWords": amount_words_vi(amt),
            "feeType": "EXCLUDING",
            "feeAmount": 5500,
            "remarks": rem,
            "debit": deb,
            "credit": cred,
        })
    return items


def main() -> None:
    logos = load_logos()
    SINGLES_DIR.mkdir(parents=True, exist_ok=True)
    vouchers = build_vouchers()
    for v in vouchers:
        renderer = RENDERERS[v["debit"]["bankCode"]]
        pdf = FPDF(unit="mm", format="A4")
        pdf.add_font("ArialUni", "", FONT_PATH)
        pdf.set_auto_page_break(False)
        renderer(pdf, v, logos)
        out_path = SINGLES_DIR / f"{v['voucherNo']}.pdf"
        out_path.write_bytes(bytes(pdf.output()))
    print(f"Generated {len(vouchers)} network PDFs in {SINGLES_DIR}")


if __name__ == "__main__":
    main()
