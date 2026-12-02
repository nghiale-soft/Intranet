from pathlib import Path
import sys

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from intranet.modules.money_flow.xml_input import parse_statement  # noqa: E402

FONT_PATH = "/Library/Fonts/Arial Unicode.ttf"


def build_statement_pdf(stmt: dict, output_path: Path) -> None:
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_font("ArialUni", "", FONT_PATH)
    pdf.add_page()

    # VietinBank header banner
    pdf.set_fill_color(2, 83, 198)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("ArialUni", "", 13)
    pdf.cell(0, 9, "NGÂN HÀNG TMCP CÔNG THƯƠNG VIỆT NAM (VIETINBANK)", new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.set_font("ArialUni", "", 10)
    pdf.cell(0, 6, "SAO KÊ CHỨNG TỪ GIAO DỊCH TÀI KHOẢN (DỮ LIỆU DEMO)", new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.ln(3)

    # Account metadata
    pdf.set_text_color(26, 42, 58)
    pdf.set_font("ArialUni", "", 9)
    bank_code, acc_id, display_name = stmt["owner"]
    ccy = stmt["currency"] or "VND"
    opening = stmt["opening_balance"] if stmt["opening_balance"] is not None else "N/A"
    closing = stmt["closing_balance"] if stmt["closing_balance"] is not None else "N/A"

    header_lines = [
        f"Mã sao kê: {stmt['source_id']}",
        f"Ngân hàng: {bank_code} | Số tài khoản: {acc_id} | Chủ tài khoản: {display_name or ''}",
        f"Kỳ sao kê: {stmt['period_from'].isoformat()} đến {stmt['period_to'].isoformat()} | Loại tiền: {ccy}",
        f"Số dư đầu kỳ: {opening} | Số dư cuối kỳ: {closing}",
    ]
    for line in header_lines:
        pdf.cell(0, 5.5, line, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(2)
    pdf.set_draw_color(208, 218, 232)
    pdf.line(10, pdf.get_y(), 287, pdf.get_y())
    pdf.ln(3)

    # Transactions
    pdf.set_font("ArialUni", "", 8)
    for entry in stmt["entries"]:
        bal = entry["balance_after"] if entry["balance_after"] is not None else "N/A"
        ref = entry["reference"] or ""
        rev = entry["reversal_reference"] or ""
        tx_line = (
            f"[TX] {entry['source_id']} | {entry['source_timestamp']} | {entry['direction']} | "
            f"{entry['kind']} | {entry['status']} | {entry['amount']} {entry['currency']} | "
            f"BAL:{bal} | REF:{ref} | REV:{rev}"
        )
        pdf.set_text_color(2, 83, 198)
        pdf.cell(0, 4.8, tx_line, new_x="LMARGIN", new_y="NEXT")

        cp = entry.get("counterparty") or {}
        if cp:
            cp_line = (
                f"[CP] {cp.get('bankCode', '')} | {cp.get('accountId', '')} | "
                f"{cp.get('displayName', '')} | {cp.get('identityStatus', '')}"
            )
            pdf.set_text_color(60, 80, 100)
            pdf.cell(0, 4.5, cp_line, new_x="LMARGIN", new_y="NEXT")

        if entry.get("description"):
            pdf.set_text_color(90, 106, 122)
            pdf.cell(0, 4.5, f"[DESC] {entry['description']}", new_x="LMARGIN", new_y="NEXT")

        pdf.ln(1.2)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(output_path))


def main() -> None:
    mock_dir = ROOT / "mock"
    out_dir = mock_dir / "pdf"
    xml_files = sorted(mock_dir.glob("case-dn-?.xml"))
    if not xml_files:
        raise SystemExit("Không tìm thấy file XML mẫu trong mock/.")
    for xml_path in xml_files:
        stmt = parse_statement(xml_path.read_bytes())
        pdf_path = out_dir / f"{xml_path.stem}.pdf"
        build_statement_pdf(stmt, pdf_path)
        print(f"Generated: {pdf_path.relative_to(ROOT)} ({len(stmt['entries'])} entries)")


if __name__ == "__main__":
    main()
