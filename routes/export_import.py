"""Export/Import API routes."""

import json
from flask import Blueprint, request, jsonify, Response
from services.export_service import ExportService
from utils.csv_helpers import backup_all, get_db_stats

export_import_bp = Blueprint("export_import", __name__, url_prefix="/api")


@export_import_bp.route("/export/blogs", methods=["GET"])
def export_blogs():
    fmt = request.args.get("format", "json")
    filters = {}
    for key in ["brand_id", "status", "category_id"]:
        val = request.args.get(key)
        if val:
            filters[key] = val

    data = ExportService.export_blogs(fmt, filters if filters else None)
    if fmt == "csv":
        return Response(data, mimetype="text/csv",
                        headers={"Content-Disposition": "attachment;filename=blogs.csv"})
    return jsonify(data)


@export_import_bp.route("/import/blogs", methods=["POST"])
def import_blogs():
    data = request.get_json(force=True)
    records = data.get("records", [])
    if not records:
        return jsonify({"error": "records array required"}), 400
    count = ExportService.import_blogs(records)
    return jsonify({"imported": count})


@export_import_bp.route("/export/keywords", methods=["GET"])
def export_keywords():
    fmt = request.args.get("format", "json")
    data = ExportService.export_keywords(fmt)
    if fmt == "csv":
        return Response(data, mimetype="text/csv",
                        headers={"Content-Disposition": "attachment;filename=keywords.csv"})
    return jsonify(data)


@export_import_bp.route("/import/keywords", methods=["POST"])
def import_keywords():
    data = request.get_json(force=True)
    records = data.get("records", [])
    if not records:
        return jsonify({"error": "records array required"}), 400
    count = ExportService.import_keywords(records)
    return jsonify({"imported": count})


@export_import_bp.route("/export/sitemap-urls", methods=["GET"])
def export_urls():
    urls = ExportService.export_urls()
    return jsonify(urls)


@export_import_bp.route("/db/backup", methods=["POST"])
def backup_database():
    backed = backup_all()
    return jsonify({"backed_up": len(backed), "files": backed})


@export_import_bp.route("/db/stats", methods=["GET"])
def database_stats():
    return jsonify(get_db_stats())

