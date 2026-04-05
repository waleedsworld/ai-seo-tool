"""A/B Testing API routes."""

from flask import Blueprint, request, jsonify
from models.ab_test import ABTest
from datetime import datetime, timezone

ab_tests_bp = Blueprint("ab_tests", __name__, url_prefix="/api/ab-tests")


@ab_tests_bp.route("", methods=["GET"])
def list_tests():
    result = ABTest.list_all(
        filters={"status": request.args.get("status")} if request.args.get("status") else None,
        search=request.args.get("search"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@ab_tests_bp.route("", methods=["POST"])
def create_test():
    data = request.get_json(force=True)
    if not data.get("blog_id"):
        return jsonify({"error": "blog_id is required"}), 400

    data["status"] = "running"
    data["started_at"] = datetime.now(timezone.utc).isoformat()
    data["variant_a_views"] = "0"
    data["variant_a_clicks"] = "0"
    data["variant_a_ctr"] = "0"
    data["variant_b_views"] = "0"
    data["variant_b_clicks"] = "0"
    data["variant_b_ctr"] = "0"
    data["winner"] = "none"

    test = ABTest.create(data)
    return jsonify(test), 201


@ab_tests_bp.route("/<test_id>", methods=["GET"])
def get_test(test_id):
    test = ABTest.get_by_id(test_id)
    if not test:
        return jsonify({"error": "A/B Test not found"}), 404
    return jsonify(test)


@ab_tests_bp.route("/<test_id>/record", methods=["POST"])
def record_event(test_id):
    """Record a view or click for a variant."""
    data = request.get_json(force=True)
    variant = data.get("variant", "a")  # a or b
    event = data.get("event", "view")  # view or click

    test = ABTest.get_by_id(test_id)
    if not test:
        return jsonify({"error": "A/B Test not found"}), 404

    field = f"variant_{variant}_{event}s"
    current = int(test.get(field, 0))
    ABTest.update(test_id, {field: str(current + 1)})

    # Recalculate CTR
    for v in ["a", "b"]:
        updated = ABTest.get_by_id(test_id)
        views = max(1, int(updated.get(f"variant_{v}_views", 1)))
        clicks = int(updated.get(f"variant_{v}_clicks", 0))
        ctr = round(clicks / views * 100, 2)
        ABTest.update(test_id, {f"variant_{v}_ctr": str(ctr)})

    return jsonify({"recorded": True})


@ab_tests_bp.route("/<test_id>/results", methods=["GET"])
def get_results(test_id):
    test = ABTest.get_by_id(test_id)
    if not test:
        return jsonify({"error": "A/B Test not found"}), 404

    a_ctr = float(test.get("variant_a_ctr", 0))
    b_ctr = float(test.get("variant_b_ctr", 0))
    winner = "a" if a_ctr > b_ctr else "b" if b_ctr > a_ctr else "tie"

    return jsonify({
        "test_id": test_id,
        "variant_a": {
            "title": test.get("variant_a_title", ""),
            "views": int(test.get("variant_a_views", 0)),
            "clicks": int(test.get("variant_a_clicks", 0)),
            "ctr": a_ctr,
        },
        "variant_b": {
            "title": test.get("variant_b_title", ""),
            "views": int(test.get("variant_b_views", 0)),
            "clicks": int(test.get("variant_b_clicks", 0)),
            "ctr": b_ctr,
        },
        "winner": winner,
        "confidence": "low" if (int(test.get("variant_a_views", 0)) + int(test.get("variant_b_views", 0))) < 100 else "high",
    })


@ab_tests_bp.route("/<test_id>/complete", methods=["POST"])
def complete_test(test_id):
    test = ABTest.get_by_id(test_id)
    if not test:
        return jsonify({"error": "A/B Test not found"}), 404

    a_ctr = float(test.get("variant_a_ctr", 0))
    b_ctr = float(test.get("variant_b_ctr", 0))
    winner = "a" if a_ctr > b_ctr else "b" if b_ctr > a_ctr else "tie"

    ABTest.update(test_id, {
        "status": "completed",
        "ended_at": datetime.now(timezone.utc).isoformat(),
        "winner": winner,
    })
    return jsonify({"completed": True, "winner": winner})

