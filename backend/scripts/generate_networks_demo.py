"""Sinh 74 chứng từ PDF Big 4 cho 4 lưới độc lập mới (#2 Ngoài giờ, #3 Vòng tròn, #4 Chia nhỏ <400tr, #5 Giao dịch sạch), mỗi lưới 10-12 nút."""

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

    # --- LƯỚI #3: VÒNG TRÒN HÓA ĐƠN (10 nút, 20 giao dịch) ---
    c = [
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234701", "Công ty TNHH Thương mại Thiên Long", "15 Trần Phú, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000702", "Công ty CP Vật liệu Bình Minh", "42 Lê Lợi, Đà Nẵng"),
        acc("BIDV", "BIDV - CN Hải Vân", "56110000123703", "Công ty TNHH Xây dựng Hồng Phát", "89 Hùng Vương, Đà Nẵng"),
        acc("AGRIBANK", "Agribank - CN Nam Đà Nẵng", "2000206456704", "Công ty TNHH Logistics Đại Dương", "120 Ngũ Hành Sơn, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234705", "Công ty TNHH Cơ khí Trường Sơn", "14 Điện Biên Phủ, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000706", "Công ty CP Thiết bị Nam Việt", "55 Nguyễn Văn Linh, Đà Nẵng"),
        acc("BIDV", "BIDV - CN Hải Vân", "56110000123707", "Công ty TNHH Hóa chất Miền Trung", "210 Tôn Đức Thắng, Đà Nẵng"),
        acc("AGRIBANK", "Agribank - CN TP. Đà Nẵng", "2000206123708", "Công ty TNHH Gỗ Hoàng Anh", "33 Cách Mạng Tháng 8, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234709", "Công ty TNHH Vận tải Phước Thành", "78 Hoàng Diệu, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000710", "Công ty CP Đầu tư Kim Long", "92 Bạch Đằng, Đà Nẵng"),
    ]
    circular_legs = [
        ("DN-CIR-01", "2026-10-12T09:10:00+07:00", c[0], c[1], 8_500_000_000, "Thanh toan hoa don thep cuon dot 1"),
        ("DN-CIR-02", "2026-10-12T09:28:00+07:00", c[1], c[2], 8_420_000_000, "Thanh toan hop dong vat tu dot 1"),
        ("DN-CIR-03", "2026-10-12T09:44:00+07:00", c[2], c[3], 8_350_000_000, "Thanh toan cuoc van tai dot 1"),
        ("DN-CIR-04", "2026-10-12T10:02:00+07:00", c[3], c[4], 8_290_000_000, "Thanh toan gia cong co khi dot 1"),
        ("DN-CIR-05", "2026-10-12T10:20:00+07:00", c[4], c[0], 8_210_000_000, "Hoan ung hop dong thuong mai dot 1"),
        ("DN-CIR-06", "2026-10-15T14:05:00+07:00", c[0], c[1], 6_200_000_000, "Thanh toan hoa don thep cuon dot 2"),
        ("DN-CIR-07", "2026-10-15T14:22:00+07:00", c[1], c[2], 6_140_000_000, "Thanh toan hop dong vat tu dot 2"),
        ("DN-CIR-08", "2026-10-15T14:40:00+07:00", c[2], c[3], 6_080_000_000, "Thanh toan cuoc van tai dot 2"),
        ("DN-CIR-09", "2026-10-15T14:55:00+07:00", c[3], c[0], 6_010_000_000, "Hoan ung hop dong thuong mai dot 2"),
        ("DN-CIR-10", "2026-10-18T10:15:00+07:00", c[5], c[6], 4_500_000_000, "Thanh toan hoa chat cong nghiep"),
        ("DN-CIR-11", "2026-10-18T10:35:00+07:00", c[6], c[7], 4_440_000_000, "Thanh toan go nguyen lieu"),
        ("DN-CIR-12", "2026-10-18T10:55:00+07:00", c[7], c[8], 4_390_000_000, "Thanh toan van tai noi dia"),
        ("DN-CIR-13", "2026-10-18T11:15:00+07:00", c[8], c[9], 4_330_000_000, "Chuyen von dau tu lien ket"),
        ("DN-CIR-14", "2026-10-18T11:35:00+07:00", c[9], c[5], 4_280_000_000, "Hoan tra tam ung thiet bi"),
        ("DN-CIR-15", "2026-10-19T09:15:00+07:00", c[2], c[5], 3_100_000_000, "Chuyen tien lien ket nhom B"),
        ("DN-CIR-16", "2026-10-19T09:45:00+07:00", c[9], c[0], 3_050_000_000, "Tat toan cong no cheo"),
        ("DN-CIR-17", "2026-10-19T10:10:00+07:00", c[4], c[7], 2_400_000_000, "Thanh toan vat tu phu tro"),
        ("DN-CIR-18", "2026-10-19T10:40:00+07:00", c[7], c[4], 2_360_000_000, "Hoan tra tien coc vat tu"),
        ("DN-CIR-19", "2026-10-19T11:00:00+07:00", c[1], c[6], 1_950_000_000, "Thanh toan hop dong 19"),
        ("DN-CIR-20", "2026-10-19T11:30:00+07:00", c[6], c[1], 1_920_000_000, "Tat toan hop dong 19"),
    ]

    # --- LƯỚI #4: CHIA NHỎ NÉ NGƯỠNG 400 TRIỆU (12 nút, 20 giao dịch) ---
    s_hub1 = acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000801", "Trần Quốc Bảo", "22 Nguyễn Văn Linh, Đà Nẵng")
    s_hub2 = acc("BIDV", "BIDV - CN Hải Vân", "56110000123802", "Nguyễn Thị Thu Thủy", "105 Lê Duẩn, Đà Nẵng")
    s_peers = [
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234803", "Lê Thị Kim Oanh", "14 Điện Biên Phủ, Đà Nẵng"),
        acc("BIDV", "BIDV - CN Hải Vân", "56110000123804", "Nguyễn Văn Hùng", "77 Tôn Đức Thắng, Đà Nẵng"),
        acc("AGRIBANK", "Agribank - CN TP. Đà Nẵng", "2000206123805", "Phạm Minh Khoa", "51 Cách Mạng Tháng 8, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234806", "Võ Thị Thanh Thảo", "33 Hoàng Diệu, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000807", "Đoàn Ngọc Dũng", "19 Phan Châu Trinh, Đà Nẵng"),
        acc("AGRIBANK", "Agribank - CN Nam Đà Nẵng", "2000206456808", "Huỳnh Tấn Phát", "88 Ngũ Hành Sơn, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234809", "Trương Mỹ Hạnh", "11 Quang Trung, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000810", "Lý Gia Kiệt", "40 Hải Phòng, Đà Nẵng"),
        acc("BIDV", "BIDV - CN Hải Vân", "56110000123811", "Đinh Công Minh", "64 Ngô Quyền, Đà Nẵng"),
        acc("AGRIBANK", "Agribank - CN TP. Đà Nẵng", "2000206123812", "Phan Ngọc Ánh", "27 Lý Tự Trọng, Đà Nẵng"),
    ]
    structuring_legs = [
        ("DN-STR-01", "2026-10-20T08:15:00+07:00", s_peers[0], s_hub1, 390_000_000, "Chuyen tien gop von dot 1"),
        ("DN-STR-02", "2026-10-20T08:25:00+07:00", s_peers[1], s_hub1, 385_000_000, "Chuyen tien dat coc dot 1"),
        ("DN-STR-03", "2026-10-20T08:35:00+07:00", s_peers[2], s_hub1, 395_000_000, "Chuyen tien thanh toan dot 1"),
        ("DN-STR-04", "2026-10-20T08:50:00+07:00", s_hub1, s_peers[3], 380_000_000, "Chi tien mat tai quay"),
        ("DN-STR-05", "2026-10-20T09:05:00+07:00", s_hub1, s_peers[4], 392_000_000, "Chuyen khoan ca nhan"),
        ("DN-STR-06", "2026-10-20T09:20:00+07:00", s_hub1, s_hub2, 396_000_000, "Chuyen noi bo chia lo"),
        ("DN-STR-07", "2026-10-20T09:35:00+07:00", s_hub2, s_peers[5], 389_000_000, "Chi ho ca nhan lo 1"),
        ("DN-STR-08", "2026-10-20T09:50:00+07:00", s_hub2, s_peers[6], 391_000_000, "Chi ho ca nhan lo 2"),
        ("DN-STR-09", "2026-10-20T10:05:00+07:00", s_hub2, s_peers[7], 378_000_000, "Chi ho ca nhan lo 3"),
        ("DN-STR-10", "2026-10-20T10:20:00+07:00", s_hub2, s_peers[8], 384_000_000, "Chi ho ca nhan lo 4"),
        ("DN-STR-11", "2026-10-21T08:10:00+07:00", s_peers[0], s_hub1, 375_000_000, "Chuyen tien bo sung dot 2"),
        ("DN-STR-12", "2026-10-21T08:22:00+07:00", s_peers[1], s_hub1, 388_000_000, "Chuyen tien thanh toan dot 2"),
        ("DN-STR-13", "2026-10-21T08:40:00+07:00", s_hub1, s_peers[9], 393_000_000, "Chuyen khoan ca nhan lo 5"),
        ("DN-STR-14", "2026-10-21T09:00:00+07:00", s_hub1, s_peers[3], 370_000_000, "Chi ho ca nhan lo 6"),
        ("DN-STR-15", "2026-10-21T09:15:00+07:00", s_hub1, s_peers[4], 394_000_000, "Tat toan giao dich le"),
        ("DN-STR-16", "2026-10-21T09:30:00+07:00", s_hub2, s_peers[5], 368_000_000, "Chi ho dot 2"),
        ("DN-STR-17", "2026-10-21T09:45:00+07:00", s_hub2, s_peers[6], 382_000_000, "Chi ho dot 2"),
        ("DN-STR-18", "2026-10-21T10:00:00+07:00", s_hub2, s_peers[7], 397_000_000, "Chi ho dot 2"),
        ("DN-STR-19", "2026-10-21T10:15:00+07:00", s_hub2, s_peers[8], 376_000_000, "Chi ho dot 2"),
        ("DN-STR-20", "2026-10-21T10:30:00+07:00", s_hub2, s_peers[9], 386_000_000, "Chi ho dot 2"),
    ]

    # --- LƯỚI #2: GIAO DỊCH NGOÀI GIỜ (10 nút, 18 giao dịch 21h-04h) ---
    o = [
        acc("BIDV", "BIDV - CN Hải Vân", "56110000123911", "Hồ Quang Khải", "102 Nguyễn Tri Phương, Đà Nẵng"),
        acc("AGRIBANK", "Agribank - CN TP. Đà Nẵng", "2000206123912", "Ngô Bích Ngọc", "66 Ông Ích Khiêm, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234913", "Công ty TNHH Giải pháp Số Đông Á", "09 Quang Trung, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000914", "Lương Hoàng Nam", "28 Bạch Đằng, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234915", "Phạm Gia Hưng", "112 Trần Cao Vân, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000916", "Công ty TNHH Công nghệ Ánh Sao", "54 Lê Độ, Đà Nẵng"),
        acc("BIDV", "BIDV - CN Hải Vân", "56110000123917", "Đỗ Minh Quân", "71 Núi Thành, Đà Nẵng"),
        acc("AGRIBANK", "Agribank - CN Nam Đà Nẵng", "2000206456918", "Vũ Ngọc Diệp", "39 Phạm Văn Đồng, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234919", "Nguyễn Hoàng Long", "83 Nguyễn Hữu Thọ, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000920", "Công ty TNHH Đầu tư Hải Âu", "17 Pasteur, Đà Nẵng"),
    ]
    offhour_legs = [
        ("DN-NIGHT-01", "2026-10-25T22:15:00+07:00", o[0], o[1], 1_800_000_000, "Chuyen khoan ngoai gio dot 1"),
        ("DN-NIGHT-02", "2026-10-25T22:30:00+07:00", o[1], o[2], 1_750_000_000, "Thanh toan dich vu phan mem"),
        ("DN-NIGHT-03", "2026-10-25T22:50:00+07:00", o[2], o[3], 1_720_000_000, "Chuyen tiep chi phi ha tang"),
        ("DN-NIGHT-04", "2026-10-25T23:10:00+07:00", o[3], o[4], 1_690_000_000, "Chuyen khoan nhanh dem"),
        ("DN-NIGHT-05", "2026-10-25T23:30:00+07:00", o[4], o[0], 1_650_000_000, "Hoan chuyen khoan ngoai gio"),
        ("DN-NIGHT-06", "2026-10-25T23:55:00+07:00", o[2], o[5], 2_400_000_000, "Chi tra hop dong cong nghe dem"),
        ("DN-NIGHT-07", "2026-10-26T00:15:00+07:00", o[5], o[6], 2_350_000_000, "Chuyen tiep tai khoan ca nhan"),
        ("DN-NIGHT-08", "2026-10-26T00:40:00+07:00", o[6], o[7], 2_310_000_000, "Chuyen khoan dem 24/7"),
        ("DN-NIGHT-09", "2026-10-26T01:05:00+07:00", o[7], o[8], 2_280_000_000, "Chuyen tiep phi moi gioi"),
        ("DN-NIGHT-10", "2026-10-26T01:25:00+07:00", o[8], o[9], 2_240_000_000, "Gop von dem khuya"),
        ("DN-NIGHT-11", "2026-10-26T01:50:00+07:00", o[9], o[2], 2_190_000_000, "Hoan von dau tu dem"),
        ("DN-NIGHT-12", "2026-10-26T02:10:00+07:00", o[0], o[5], 1_450_000_000, "Chuyen khoan dem bo sung"),
        ("DN-NIGHT-13", "2026-10-26T02:35:00+07:00", o[5], o[0], 1_420_000_000, "Tat toan giao dich dem"),
        ("DN-NIGHT-14", "2026-10-26T21:45:00+07:00", o[3], o[7], 1_150_000_000, "Chuyen khoan toi dot 3"),
        ("DN-NIGHT-15", "2026-10-26T22:10:00+07:00", o[7], o[3], 1_120_000_000, "Hoan tra khoan chuyen toi"),
        ("DN-NIGHT-16", "2026-10-26T22:45:00+07:00", o[1], o[6], 980_000_000, "Chuyen tien toi 22h45"),
        ("DN-NIGHT-17", "2026-10-26T23:15:00+07:00", o[6], o[9], 960_000_000, "Chuyen tiep toi 23h15"),
        ("DN-NIGHT-18", "2026-10-26T23:40:00+07:00", o[9], o[1], 940_000_000, "Hoan tra toi 23h40"),
    ]

    # --- LƯỚI #5: GIAO DỊCH SẠCH / BÌNH THƯỜNG (11 nút, 16 giao dịch giờ hành chính) ---
    cl_co = acc("VTB", "VietinBank - CN Đà Nẵng", "109001234601", "Công ty CP Thực phẩm Xanh Miền Trung", "200 Duy Tân, Hải Châu, Đà Nẵng")
    cl_peers = [
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000602", "Công ty TNHH Bao bì An Phú", "12 Nguyễn Hữu Thọ, Đà Nẵng"),
        acc("BIDV", "BIDV - CN Hải Vân", "56110000123603", "Công ty TNHH Vận tải Biển Xanh", "45 Yết Kiêu, Sơn Trà, Đà Nẵng"),
        acc("AGRIBANK", "Agribank - CN TP. Đà Nẵng", "2000206123604", "Công ty TNHH Nông sản Hòa Vang", "18 Hòa Tiến, Hòa Vang, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234605", "Công ty Điện lực Đà Nẵng", "35 Phan Đình Phùng, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234606", "Nguyễn Thị Mai Anh", "30 Phan Đăng Lưu, Đà Nẵng"),
        acc("AGRIBANK", "Agribank - CN Nam Đà Nẵng", "2000206456607", "Trần Văn Đức", "18 Ngô Quyền, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000608", "Lê Văn Bình", "22 Trưng Nữ Vương, Đà Nẵng"),
        acc("BIDV", "BIDV - CN Hải Vân", "56110000123609", "Phạm Thị Hồng Nhung", "51 Lê Thanh Nghị, Đà Nẵng"),
        acc("VTB", "VietinBank - CN Đà Nẵng", "109001234610", "Hoàng Minh Triết", "19 Nguyễn Chí Thanh, Đà Nẵng"),
        acc("VCB", "Vietcombank - CN Đà Nẵng", "0041000611", "Công ty TNHH Bảo hiểm PVI Đà Nẵng", "80 Quang Trung, Đà Nẵng"),
    ]
    clean_legs = [
        ("DN-CLEAN-01", "2026-10-05T10:15:00+07:00", cl_co, cl_peers[0], 125_000_000, "Thanh toan tien bao bi thang 10 theo HD 102"),
        ("DN-CLEAN-02", "2026-10-08T14:20:00+07:00", cl_co, cl_peers[1], 84_500_000, "Thanh toan cuoc van chuyen hang hoa thang 10"),
        ("DN-CLEAN-03", "2026-10-09T09:15:00+07:00", cl_co, cl_peers[2], 165_000_000, "Thanh toan thu mua nong san thang 10"),
        ("DN-CLEAN-04", "2026-10-09T11:00:00+07:00", cl_co, cl_peers[3], 42_000_000, "Thanh toan tien dien san xuat thang 10"),
        ("DN-CLEAN-05", "2026-10-10T09:30:00+07:00", cl_co, cl_peers[4], 24_500_000, "Chi tra luong thang 10/2026"),
        ("DN-CLEAN-06", "2026-10-10T09:35:00+07:00", cl_co, cl_peers[5], 22_000_000, "Chi tra luong thang 10/2026"),
        ("DN-CLEAN-07", "2026-10-10T09:40:00+07:00", cl_co, cl_peers[6], 28_000_000, "Chi tra luong thang 10/2026"),
        ("DN-CLEAN-08", "2026-10-10T09:45:00+07:00", cl_co, cl_peers[7], 26_500_000, "Chi tra luong thang 10/2026"),
        ("DN-CLEAN-09", "2026-10-10T09:50:00+07:00", cl_co, cl_peers[8], 31_000_000, "Chi tra luong thang 10/2026"),
        ("DN-CLEAN-10", "2026-10-12T10:20:00+07:00", cl_co, cl_peers[9], 55_000_000, "Thanh toan phi bao hiem tai san nam 2026"),
        ("DN-CLEAN-11", "2026-11-05T10:10:00+07:00", cl_co, cl_peers[0], 132_000_000, "Thanh toan tien bao bi thang 11 theo HD 115"),
        ("DN-CLEAN-12", "2026-11-08T15:05:00+07:00", cl_co, cl_peers[1], 79_000_000, "Thanh toan cuoc van chuyen hang hoa thang 11"),
        ("DN-CLEAN-13", "2026-11-09T09:20:00+07:00", cl_co, cl_peers[2], 158_000_000, "Thanh toan thu mua nong san thang 11"),
        ("DN-CLEAN-14", "2026-11-10T09:30:00+07:00", cl_co, cl_peers[4], 24_500_000, "Chi tra luong thang 11/2026"),
        ("DN-CLEAN-15", "2026-11-10T09:35:00+07:00", cl_co, cl_peers[5], 22_000_000, "Chi tra luong thang 11/2026"),
        ("DN-CLEAN-16", "2026-11-10T09:40:00+07:00", cl_co, cl_peers[6], 28_000_000, "Chi tra luong thang 11/2026"),
    ]

    all_legs = circular_legs + structuring_legs + offhour_legs + clean_legs
    for idx, (vno, dt, deb, cred, amt, rem) in enumerate(all_legs, 1):
        items.append({
            "voucherNo": vno,
            "invoiceSign": "NW/26E",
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
