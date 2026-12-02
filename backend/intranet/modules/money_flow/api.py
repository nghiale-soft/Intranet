from datetime import datetime
from functools import lru_cache
import hashlib
from io import BytesIO
from pathlib import Path

from flask import Blueprint, jsonify, request, send_file
import pypdfium2 as pdfium
from werkzeug.exceptions import RequestEntityTooLarge

from .application import import_image, import_json, import_pdf, import_xml
from .voucher_input import is_image_filename


@lru_cache(maxsize=256)
def _render_pdf_preview_png(_digest: str, content: bytes) -> bytes:
    pdf = pdfium.PdfDocument(content)
    try:
        page = pdf[0]
        bitmap = page.render(scale=2.0)
        pil_image = bitmap.to_pil()
        out = BytesIO()
        pil_image.save(out, format="PNG", optimize=True)
        return out.getvalue()
    finally:
        pdf.close()


def time_param(key):
    value = request.args.get(key)
    if not value:
        return None
    time = datetime.fromisoformat(value)
    if time.utcoffset() is None:
        raise ValueError("Thời điểm lọc phải có múi giờ.")
    return time


def create_blueprint(repo):
    bp = Blueprint("money_flow", __name__, url_prefix="/api/v1")

    @bp.errorhandler(ValueError)
    def bad_input(error):
        return jsonify(error=str(error)), 400

    @bp.errorhandler(LookupError)
    def not_found(error):
        return jsonify(error=str(error)), 404

    @bp.errorhandler(RequestEntityTooLarge)
    def too_large(_error):
        return jsonify(error="File vượt giới hạn 10 MiB."), 413

    @bp.post("/cases")
    def create_case():
        payload = request.get_json(silent=True)
        name = payload.get("name") if isinstance(payload, dict) else None
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 160:
            raise ValueError("Tên hồ sơ phải từ 1 đến 160 ký tự.")
        return jsonify(repo.create_case(name.strip())), 201

    @bp.post("/cases/demo-seed")
    def seed_demo_case():
        from sqlalchemy import text
        with repo.engine.connect() as conn:
            row = conn.execute(
                text("SELECT c.id, c.name FROM analysis_cases c WHERE c.name = 'Ca Đà Nẵng giả lập' AND EXISTS (SELECT 1 FROM import_files f WHERE f.case_id = c.id) ORDER BY c.id DESC LIMIT 1")
            ).first()
        if row:
            return jsonify(id=str(row.id), name=row.name, imported=7), 201
        mock_dir = Path(__file__).resolve().parents[4] / "mock"
        files = sorted(mock_dir.glob("case-dn-?.xml"))
        if not files:
            raise ValueError("Không tìm thấy dữ liệu mẫu trong thư mục mock/.")
        case = repo.create_case("Ca Đà Nẵng giả lập")
        for path in files:
            import_xml(repo, case["id"], path.name, path.read_bytes())
        return jsonify(id=case["id"], name=case["name"], imported=len(files)), 201

    @bp.post("/cases/demo-vouchers")
    def seed_demo_vouchers():
        from sqlalchemy import text
        from .voucher_input import parse_voucher_pdf
        singles_dir = Path(__file__).resolve().parents[4] / "mock" / "vouchers" / "big4" / "singles"
        if not singles_dir.is_dir():
            singles_dir = Path("/app/mock/vouchers/big4/singles")
        pdf_files = sorted(singles_dir.glob("*.pdf"))
        if not pdf_files:
            raise ValueError("Chưa có bộ file PDF lẻ trong mock/vouchers/big4/singles/.")
        case_title = f"Hồ sơ {len(pdf_files)} Chứng từ Big 4 (5 Lưới)"
        with repo.engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT c.id, c.name, (SELECT count(*) FROM payment_vouchers v WHERE v.case_id = c.id) AS cnt "
                    "FROM analysis_cases c WHERE c.name = :title ORDER BY c.id DESC LIMIT 1"
                ),
                {"title": case_title},
            ).first()
        if row and row.cnt >= len(pdf_files):
            return jsonify(id=str(row.id), name=row.name, imported=int(row.cnt)), 201
        case = repo.create_case(case_title)
        batch = []
        for p in pdf_files:
            raw = p.read_bytes()
            batch.append((p.name, raw, parse_voucher_pdf(raw)))
        total = repo.import_voucher_files_batch(case["id"], batch)
        return jsonify(id=case["id"], name=case["name"], imported=total), 201

    @bp.get("/demo-sample.pdf")
    def demo_sample_pdf():
        sample = Path(__file__).resolve().parents[4] / "mock" / "vouchers" / "big4" / "CHUNG_TU_DEMO.pdf"
        if not sample.is_file():
            sample = Path("/app/mock/vouchers/big4/CHUNG_TU_DEMO.pdf")
        if not sample.is_file():
            raise LookupError("Không tìm thấy file CHUNG_TU_DEMO.pdf.")
        return send_file(sample, mimetype="application/pdf", as_attachment=True, download_name="CHUNG_TU_DEMO.pdf", max_age=0)

    @bp.get("/demo-sample-2.png")
    def demo_sample_2_png():
        return demo_sample_bank_png("vtb")

    @bp.get("/demo-samples/<bank_key>.png")
    def demo_sample_bank_png(bank_key):
        mapping = {
            "vtb": "CHUNG_TU_DEMO_VTB.png",
            "vcb": "CHUNG_TU_DEMO_VCB.png",
            "bidv": "CHUNG_TU_DEMO_BIDV.png",
            "agr": "CHUNG_TU_DEMO_AGR.png",
        }
        fname = mapping.get(bank_key.lower())
        if not fname:
            raise LookupError("Không tìm thấy mẫu PNG cho ngân hàng này.")
        sample = Path(__file__).resolve().parents[4] / "mock" / "vouchers" / "big4" / fname
        if not sample.is_file():
            sample = Path("/app/mock/vouchers/big4") / fname
        if not sample.is_file():
            raise LookupError(f"Không tìm thấy file {fname}.")
        return send_file(sample, mimetype="image/png", as_attachment=True, download_name=fname, max_age=0)

    @bp.post("/cases/<case_id>/imports/preview")
    def preview_upload(case_id):
        from .voucher_input import parse_voucher_image, parse_voucher_pdf
        file = request.files.get("file")
        if file is None or not file.filename:
            raise ValueError("Chọn một file chứng từ PDF, ảnh hoặc JSON.")
        lower = file.filename.lower()
        is_img = is_image_filename(lower)
        if not (lower.endswith(".pdf") or lower.endswith(".json") or is_img):
            raise ValueError("Chế độ xem trước hỗ trợ file chứng từ PDF, ảnh (.png/.jpg...) hoặc JSON.")
        filename = file.filename.replace("\\", "/").rsplit("/", 1)[-1][:255]
        raw = file.read()
        duplicate = repo.is_duplicate_file(case_id, raw)
        if lower.endswith(".pdf"):
            parsed = parse_voucher_pdf(raw, filename=filename)
        elif is_img:
            parsed = parse_voucher_image(filename, raw)
        else:
            from .voucher_input import parse_voucher_json
            parsed = parse_voucher_json(raw)
        items = []
        for item in parsed:
            c = item["canonical"]
            d, cr = c["debit"], c["credit"]
            items.append({
                "docType": c["docType"],
                "voucherNo": c["voucherNo"],
                "issueDate": c["issueDate"],
                "debitBankCode": d["bankCode"],
                "debitBankName": d.get("bankName"),
                "debitAccount": d["accountCode"],
                "debitName": d.get("holderName"),
                "creditBankCode": cr["bankCode"],
                "creditBankName": cr.get("bankName"),
                "creditAccount": cr["accountCode"],
                "creditName": cr.get("holderName"),
                "amountMinor": str(c["amount"]),
                "currency": c["currency"],
                "amountInWords": c.get("amountInWords"),
                "remarks": c.get("remarks"),
                "rawText": item["rawText"],
                "extractedJson": c,
            })
        return jsonify({"filename": filename, "duplicate": duplicate, "vouchers": items})

    @bp.post("/cases/<case_id>/reset-demo")
    def reset_demo(case_id):
        singles_dir = Path(__file__).resolve().parents[4] / "mock" / "vouchers" / "big4" / "singles"
        if not singles_dir.is_dir():
            singles_dir = Path("/app/mock/vouchers/big4/singles")
        base_names = [p.name for p in singles_dir.glob("*.pdf")] if singles_dir.is_dir() else []
        removed = repo.reset_demo_extras(case_id, base_names)
        return jsonify({"removed": removed})

    @bp.post("/cases/<case_id>/imports")
    def upload(case_id):
        file = request.files.get("file")
        if file is None or not file.filename:
            raise ValueError("Chọn một file PDF, ảnh, JSON hoặc XML.")
        lower = file.filename.lower()
        is_img = is_image_filename(lower)
        if not (lower.endswith(".xml") or lower.endswith(".pdf") or lower.endswith(".json") or is_img):
            raise ValueError("Chỉ hỗ trợ file chứng từ/sao kê PDF, ảnh, JSON hoặc XML.")
        filename = file.filename.replace("\\", "/").rsplit("/", 1)[-1][:255]
        raw = file.read()
        if lower.endswith(".pdf"):
            result = import_pdf(repo, case_id, filename, raw)
        elif is_img:
            result = import_image(repo, case_id, filename, raw)
        elif lower.endswith(".json"):
            result = import_json(repo, case_id, filename, raw)
        else:
            result = import_xml(repo, case_id, filename, raw)
        return jsonify(result), 200 if result["duplicate"] else 201

    @bp.get("/cases/<case_id>/vouchers")
    def vouchers(case_id):
        return jsonify(repo.list_vouchers(case_id))

    @bp.get("/cases/<case_id>/imports/<import_id>/source")
    def download(case_id, import_id):
        filename, content = repo.source_file(case_id, import_id)
        inline = request.args.get("inline") == "1" and filename.lower().endswith(".pdf")
        response = send_file(
            BytesIO(content),
            mimetype="application/pdf" if inline else "application/octet-stream",
            as_attachment=not inline,
            download_name=filename,
            max_age=0,
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @bp.get("/cases/<case_id>/imports/<import_id>/preview.png")
    def preview_png(case_id, import_id):
        filename, content = repo.source_file(case_id, import_id)
        lower = filename.lower()
        if lower.endswith(".pdf"):
            digest = hashlib.sha256(content).hexdigest()
            png_bytes = _render_pdf_preview_png(digest, content)
        elif is_image_filename(lower):
            if lower.endswith(".png"):
                png_bytes = content
            else:
                from PIL import Image
                out = BytesIO()
                Image.open(BytesIO(content)).convert("RGB").save(out, format="PNG", optimize=True)
                png_bytes = out.getvalue()
        else:
            raise ValueError("Chỉ hỗ trợ xem trước ảnh cho file PDF hoặc file ảnh.")
        response = send_file(
            BytesIO(png_bytes),
            mimetype="image/png",
            as_attachment=False,
            max_age=3600,
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @bp.get("/cases/<case_id>/graph")
    def graph(case_id):
        start, end = time_param("from"), time_param("to")
        if start is not None and end is not None and start >= end:
            raise ValueError("Ngày kết thúc phải sau ngày bắt đầu.")
        depth, limit = int(request.args.get("depth", "3")), int(request.args.get("limit", "300"))
        if not 1 <= depth <= 8 or not 1 <= limit <= 1000:
            raise ValueError("Số chặng từ 1 đến 8. Giới hạn cạnh từ 1 đến 1000.")
        net_raw = (request.args.get("networkAccounts") or "").strip()
        acc_ids = [s.strip() for s in net_raw.split(",") if s.strip()] if net_raw else None
        min_amt_raw = request.args.get("minAmount")
        min_amt = int(min_amt_raw) if min_amt_raw and min_amt_raw.isdigit() else None
        bank_code = request.args.get("bankCode")
        return jsonify(repo.graph(
            case_id,
            start,
            end,
            request.args.get("focus"),
            depth,
            limit,
            request.args.get("alertId"),
            account_ids=acc_ids,
            min_amount=min_amt,
            bank_code=bank_code,
        ))

    @bp.get("/cases/<case_id>/networks")
    def networks(case_id):
        start, end = time_param("from"), time_param("to")
        return jsonify(repo.networks(case_id, start, end))

    @bp.post("/cases/<case_id>/networks/rebuild")
    def rebuild_networks(case_id):
        payload = request.get_json(silent=True) or {}
        from_str = payload.get("from") if isinstance(payload, dict) else None
        to_str = payload.get("to") if isinstance(payload, dict) else None
        start = datetime.fromisoformat(from_str) if from_str else None
        end = datetime.fromisoformat(to_str) if to_str else None
        if start is not None and end is not None and start >= end:
            raise ValueError("Ngày kết thúc phải sau ngày bắt đầu.")
        repo.re_evaluate_alerts(case_id)
        return jsonify(repo.networks(case_id, start, end))

    @bp.get("/cases/<case_id>/transfers/<transfer_id>")
    def detail(case_id, transfer_id):
        return jsonify(repo.transfer_detail(case_id, transfer_id))

    @bp.get("/cases/<case_id>/alerts")
    def alerts(case_id):
        return jsonify(repo.alerts(case_id))

    @bp.get("/cases/<case_id>/alerts/<alert_id>")
    def alert(case_id, alert_id):
        return jsonify(repo.alerts(case_id, alert_id))

    @bp.get("/cases/<case_id>/alert-clusters")
    def alert_clusters(case_id):
        return jsonify(repo.alert_clusters(case_id))

    @bp.post("/cases/<case_id>/alerts/re-evaluate")
    def re_evaluate(case_id):
        payload = request.get_json(silent=True) or {}
        account_ids = payload.get("accountIds") if isinstance(payload, dict) else None
        if account_ids is not None and not isinstance(account_ids, list):
            raise ValueError("accountIds phải là danh sách mã tài khoản.")
        results = repo.re_evaluate_alerts(case_id, account_ids)
        return jsonify({
            "evaluated": results,
            "alerts": repo.alerts(case_id),
            "clusters": repo.alert_clusters(case_id),
        })

    @bp.get("/bank-mappings")
    def bank_mappings():
        return jsonify(repo.bank_mappings())

    @bp.get("/legal-docs")
    def legal_docs():
        return jsonify(repo.legal_docs(request.args.get("ref")))

    return bp
