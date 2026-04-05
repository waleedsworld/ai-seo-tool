"""Redirect manager API routes."""

from flask import Blueprint, request, jsonify
from models.redirect import Redirect

redirects_bp = Blueprint("redirects", __name__, url_prefix="/api/redirects")


@redirects_bp.route("", methods=["GET"])
def list_redirects():
    result = Redirect.list_all(
        search=request.args.get("search"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@redirects_bp.route("", methods=["POST"])
def create_redirect():
    data = request.get_json(force=True)
    if not data.get("source_path") or not data.get("target_path"):
        return jsonify({"error": "source_path and target_path are required"}), 400
    data["redirect_type"] = data.get("redirect_type", "301")
    data["hits"] = "0"
    data["status"] = "active"
    redirect = Redirect.create(data)
    return jsonify(redirect), 201


@redirects_bp.route("/<redirect_id>", methods=["GET"])
def get_redirect(redirect_id):
    r = Redirect.get_by_id(redirect_id)
    if not r:
        return jsonify({"error": "Redirect not found"}), 404
    return jsonify(r)


@redirects_bp.route("/<redirect_id>", methods=["PUT"])
def update_redirect(redirect_id):
    data = request.get_json(force=True)
    r = Redirect.update(redirect_id, data)
    if not r:
        return jsonify({"error": "Redirect not found"}), 404
    return jsonify(r)


@redirects_bp.route("/<redirect_id>", methods=["DELETE"])
def delete_redirect(redirect_id):
    if not Redirect.delete(redirect_id):
        return jsonify({"error": "Redirect not found"}), 404
    return jsonify({"deleted": True})

