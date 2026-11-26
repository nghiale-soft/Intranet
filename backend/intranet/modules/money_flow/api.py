from datetime import datetime
from io import BytesIO

from flask import Blueprint, jsonify, request, send_file
from werkzeug.exceptions import RequestEntityTooLarge

from .application import import_xml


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

    @bp.post("/cases/<case_id>/imports")
    def upload(case_id):
        file = request.files.get("file")
        if file is None or not file.filename or not file.filename.lower().endswith(".xml"):
            raise ValueError("Chọn một file XML.")
        filename = file.filename.replace("\\", "/").rsplit("/", 1)[-1][:255]
        result = import_xml(repo, case_id, filename, file.read())
        return jsonify(result), 200 if result["duplicate"] else 201

    @bp.get("/cases/<case_id>/imports/<import_id>/source")
    def download(case_id, import_id):
        filename, content = repo.source_file(case_id, import_id)
        response = send_file(BytesIO(content), mimetype="application/octet-stream", as_attachment=True,
                             download_name=filename, max_age=0)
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
        return jsonify(repo.graph(case_id, start, end, request.args.get("focus"), depth, limit,
                                  request.args.get("alertId")))

    @bp.get("/cases/<case_id>/transfers/<transfer_id>")
    def detail(case_id, transfer_id):
        return jsonify(repo.transfer_detail(case_id, transfer_id))

    @bp.get("/cases/<case_id>/alerts")
    def alerts(case_id):
        return jsonify(repo.alerts(case_id))

    @bp.get("/cases/<case_id>/alerts/<alert_id>")
    def alert(case_id, alert_id):
        return jsonify(repo.alerts(case_id, alert_id))

    return bp
