"""Dịch vụ OCR MCP demo độc lập (chỉ dùng ngoài mạng VietinBank; vào công ty đổi OCR_MCP_URL trong .env)."""

from hashlib import sha256
from io import BytesIO
import json
from os import environ
import re
import unicodedata
from uuid import uuid4

from flask import Flask, jsonify, request
from PIL import Image
import pypdfium2 as pdfium
import pytesseract

app = Flask(__name__)

EXPECTED_TOKEN = environ.get("OCR_MCP_TOKEN", "hk_demo_local")
FILES: dict[str, dict] = {}
JOBS: dict[str, dict] = {}

BASE_PREFIX = "/litellm/hackathon/ocr"


def _check_auth():
    auth = request.headers.get("Authorization", "")
    if EXPECTED_TOKEN and auth != f"Bearer {EXPECTED_TOKEN}":
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Invalid or missing Bearer token"}}), 401
    return None


def _run_tesseract(filename: str, content: bytes) -> tuple[int, str]:
    lower = filename.lower()
    images: list[Image.Image] = []
    if lower.endswith(".pdf"):
        doc = pdfium.PdfDocument(content)
        try:
            for i in range(len(doc)):
                images.append(doc[i].render(scale=2.0).to_pil())
        finally:
            doc.close()
    else:
        images.append(Image.open(BytesIO(content)).convert("RGB"))

    pages_text = []
    for idx, img in enumerate(images, 1):
        txt = pytesseract.image_to_string(img, lang="vie+eng", config="--psm 6")
        pages_text.append(f"===== TRANG {idx} =====\n{txt.strip()}")
    return len(images), "\n\n".join(pages_text)


def _fold_vi(value: str) -> str:
    nfkd = unicodedata.normalize("NFKD", value.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def _extract_unc_fields(raw_text: str) -> tuple[dict, dict]:
    # Fold diacritics line-by-line so OCR diacritic errors on labels never break field extraction,
    # while slicing values from the original line to preserve Vietnamese accents in names/remarks.
    orig_lines = raw_text.splitlines()
    fold_lines = [_fold_vi(line) for line in orig_lines]

    def find_on_lines(label_re: str) -> str | None:
        rx = re.compile(label_re, re.IGNORECASE)
        for orig, fold in zip(orig_lines, fold_lines):
            m = rx.search(fold)
            if m:
                start, end = m.span(1)
                return orig[start:end].strip() if len(orig) >= end else m.group(1).strip()
        return None

    def find_all_folded(label_re: str) -> list[str]:
        rx = re.compile(label_re, re.IGNORECASE)
        hits = []
        for orig, fold in zip(orig_lines, fold_lines):
            m = rx.search(fold)
            if m:
                start, end = m.span(1)
                hits.append(orig[start:end].strip() if len(orig) >= end else m.group(1).strip())
        return hits

    date_val = None
    for fold in fold_lines:
        dm = re.search(r"(\d{4}-\d{2}-\d{2})[T7](\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2})", fold)
        if dm:
            date_val = f"{dm.group(1)}T{dm.group(2)}"
            break

    with_banks = find_all_folded(r"Tai Ngan hang\s*\(With bank\):\s*([^\n]+)")
    d_bank = find_on_lines(r"(?:TAI NH NO[^:]*|Tai Ngan hang trich no[^:]*|Tai Agribank):\s*([^\n]+)") or (
        with_banks[0] if len(with_banks) >= 1 else None
    )
    c_bank = find_on_lines(r"(?:TAI NH CO[^:]*|Tai Ngan hang huong[^:]*|Tai ngan hang\s*\(At bank\)):\s*([^\n]+)") or (
        with_banks[1] if len(with_banks) >= 2 else None
    )

    def _clean_code(val: str | None) -> str | None:
        return val.strip("._| ") if val else None

    def _clean_holder(val: str | None) -> str | None:
        if not val:
            return None
        cut = re.split(
            r"\s+(?:B[AĂẰẮẲẴẶ]NG\s+CH[UƯỨỪỬỮỰ]|KE\s+TOAN|K[EẾ]\s+TO[AÁ]N|CH[UỦ]\s+T[AÀ]I\s+KHO[AẢ]N|Dien\s+thoai|ĐI[EỆ]N\s+THO[AẠ]I)",
            val,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0]
        return cut.strip("._| ")

    fields = {
        "voucher_no": _clean_code(find_on_lines(r"(?:[S5][o06]\s*/?\s*(?:\(?(?:No\.?|Ref)\)?)|So chung tu[^:]*):\s*([^\s|\n]+)")),
        "issue_date": date_val,
        "debit_name": _clean_holder(find_on_lines(r"(?:Nguoi/Don vi tra tien[^:]*|TEN TK GHI NO[^:]*|Ten tai khoan trich no[^:]*|Khach hang tra tien[^:]*):\s*([^\n|]+)")),
        "debit_account": _clean_code(find_on_lines(r"(?:So TK ghi No[^:]*|SO TK GHI NO[^:]*|So tai khoan trich no[^:]*|So tai khoan tra tien[^:]*):\s*([^\s|\n]+)")),
        "debit_bank": d_bank,
        "credit_name": _clean_holder(find_on_lines(r"(?:Nguoi/Don vi huong[^:]*|TEN TK GHI CO[^:]*|Nguoi huong/Beneficiary|Khach hang thu huong[^:]*):\s*([^\n|]+)")),
        "credit_account": _clean_code(find_on_lines(r"(?:So TK ghi Co[^:]*|SO TK GHI CO[^:]*|So tai khoan/Ben's A/C No|So tai khoan nhan[^:]*):\s*([^\s|\n]+)")),
        "credit_bank": c_bank,
        "amount": find_on_lines(r"(?:So tien bang so[^:]*|BANG SO[^:]*):\s*([\d.,]+)"),
        "amount_in_words": find_on_lines(r"(?:So tien bang chu[^:]*|BANG CHU[^:]*):\s*([^\n]+)"),
        "remarks": find_on_lines(r"(?:Noi dung[^:]*|NOI DUNG[^:]*):\s*([^\n]+)"),
    }
    flags = {k: ("MISSING" if not v else "OK") for k, v in fields.items()}
    return fields, flags


@app.get(f"{BASE_PREFIX}/health")
def health():
    return jsonify({"status": "ok"})


@app.post(f"{BASE_PREFIX}/upload")
def upload():
    err = _check_auth()
    if err is not None:
        return err
    f = request.files.get("file")
    if f is None or not f.filename:
        return jsonify({"error": {"code": "INVALID_REQUEST", "message": "Missing file part"}}), 400
    raw = f.read()
    fid = f"file_{uuid4().hex[:12]}"
    digest = sha256(raw).hexdigest()
    FILES[fid] = {"file_id": fid, "file_name": f.filename, "size": len(raw), "sha256": digest, "content": raw}
    return jsonify({"file_id": fid, "file_name": f.filename, "size": len(raw), "sha256": digest})


def _tool_result(payload: dict | str):
    text_val = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text_val}]}


@app.post(f"{BASE_PREFIX}/mcp")
def mcp_endpoint():
    err = _check_auth()
    if err is not None:
        return err
    body = request.get_json(silent=True) or {}
    rpc_id = body.get("id")
    method = body.get("method", "")
    params = body.get("params") or {}

    if method == "initialize":
        resp = jsonify({
            "jsonrpc": "2.0",
            "id": rpc_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "hackathon-ocr-mcp-demo", "version": "1.0.0"},
            },
        })
        resp.headers["Mcp-Session-Id"] = "demo-session"
        return resp

    if method == "notifications/initialized":
        return ("", 204)

    if method == "tools/list":
        return jsonify({
            "jsonrpc": "2.0",
            "id": rpc_id,
            "result": {
                "tools": [
                    {"name": "ocr_fulltext", "description": "OCR PDF/image fulltext"},
                    {"name": "extract_fields", "description": "Extract structured fields"},
                    {"name": "get_job_result", "description": "Get OCR job result"},
                    {"name": "list_doc_types", "description": "List supported doc types"},
                ]
            },
        })

    if method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}

        if name == "list_doc_types":
            res = _tool_result({"doc_types": ["unc", "cccd"]})
        elif name == "ocr_fulltext":
            fid = args.get("file_id")
            fobj = FILES.get(fid)
            if not fobj:
                res = _tool_result(f"ERROR FILE_NOT_FOUND: Không tìm thấy file {fid}")
            else:
                total_pages, full_text = _run_tesseract(fobj["file_name"], fobj["content"])
                jid = f"job_{uuid4().hex[:12]}"
                job_data = {
                    "job_id": jid,
                    "status": "succeeded",
                    "total_pages": total_pages,
                    "text": full_text,
                    "text_total_chars": len(full_text),
                }
                JOBS[jid] = job_data
                res = _tool_result(job_data)
        elif name == "extract_fields":
            src_jid = args.get("source_job_id")
            fid = args.get("file_id")
            if src_jid:
                src_job = JOBS.get(src_jid)
                if not src_job:
                    res = _tool_result(f"ERROR SOURCE_JOB_NOT_USABLE: {src_jid}")
                else:
                    fields, flags = _extract_unc_fields(src_job["text"])
                    jid = f"job_{uuid4().hex[:12]}"
                    out = {
                        "job_id": jid,
                        "status": "succeeded",
                        "total_pages": src_job["total_pages"],
                        "fields": fields,
                        "field_flags": flags,
                    }
                    JOBS[jid] = out
                    res = _tool_result(out)
            elif fid and fid in FILES:
                fobj = FILES[fid]
                total_pages, full_text = _run_tesseract(fobj["file_name"], fobj["content"])
                fields, flags = _extract_unc_fields(full_text)
                jid = f"job_{uuid4().hex[:12]}"
                out = {"job_id": jid, "status": "succeeded", "total_pages": total_pages, "fields": fields, "field_flags": flags}
                JOBS[jid] = out
                res = _tool_result(out)
            else:
                res = _tool_result("ERROR INVALID_REQUEST: Cần file_id hoặc source_job_id hợp lệ")
        elif name == "get_job_result":
            jid = args.get("job_id")
            job = JOBS.get(jid)
            if not job:
                res = _tool_result(f"ERROR JOB_NOT_FOUND: {jid}")
            else:
                res = _tool_result(job)
        else:
            res = _tool_result(f"ERROR INVALID_REQUEST: Unknown tool {name}")

        return jsonify({"jsonrpc": "2.0", "id": rpc_id, "result": res})

    return jsonify({"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": "Method not found"}}), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
