"""Template CRUD API routes."""

from flask import Blueprint, request, jsonify
from models.template import Template
from utils.slug import ensure_unique_slug
from utils.template_structure import TEMPLATE_PRESETS, validate_structure_json

templates_bp = Blueprint("templates", __name__, url_prefix="/api/templates")


def _validate_template_payload(data: dict) -> tuple[bool, str | None]:
    raw = data.get("structure_json")
    if raw is None:
        return True, None
    if not isinstance(raw, str):
        raw = str(raw)
    ok, _, err = validate_structure_json(raw)
    if not ok:
        return False, err or "Invalid structure JSON"
    return True, None


@templates_bp.route("/presets", methods=["GET"])
def list_template_presets():
    """Starter outlines for the template UI (no auth split in this app)."""
    return jsonify({
        "presets": [
            {"id": p["id"], "name": p["name"], "description": p.get("description", "")}
            for p in TEMPLATE_PRESETS
        ],
    })


@templates_bp.route("/presets/<preset_id>", methods=["GET"])
def get_template_preset(preset_id):
    from utils.template_structure import get_preset_by_id

    p = get_preset_by_id(preset_id)
    if not p:
        return jsonify({"error": "Unknown preset"}), 404
    return jsonify({"id": p["id"], "name": p["name"], "structure": p.get("structure", {})})


@templates_bp.route("", methods=["GET"])
def list_templates():
    result = Template.list_all(
        search=request.args.get("search"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@templates_bp.route("", methods=["POST"])
def create_template():
    data = request.get_json(force=True)
    if not data.get("name"):
        return jsonify({"error": "name is required"}), 400
    ok, err = _validate_template_payload(data)
    if not ok:
        return jsonify({"error": err}), 400
    existing = Template.get_all_values("slug")
    data["slug"] = ensure_unique_slug(data["name"], existing)
    data["status"] = data.get("status", "active")
    tpl = Template.create(data)
    return jsonify(tpl), 201


@templates_bp.route("/<tpl_id>", methods=["GET"])
def get_template(tpl_id):
    tpl = Template.get_by_id(tpl_id)
    if not tpl:
        return jsonify({"error": "Template not found"}), 404
    return jsonify(tpl)


@templates_bp.route("/<tpl_id>", methods=["PUT"])
def update_template(tpl_id):
    data = request.get_json(force=True)
    ok, err = _validate_template_payload(data)
    if not ok:
        return jsonify({"error": err}), 400
    tpl = Template.update(tpl_id, data)
    if not tpl:
        return jsonify({"error": "Template not found"}), 404
    return jsonify(tpl)


@templates_bp.route("/<tpl_id>", methods=["DELETE"])
def delete_template(tpl_id):
    if not Template.delete(tpl_id):
        return jsonify({"error": "Template not found"}), 404
    return jsonify({"deleted": True})

