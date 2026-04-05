"""Webhook management API routes."""

from flask import Blueprint, request, jsonify
from models.webhook import Webhook

webhooks_bp = Blueprint("webhooks", __name__, url_prefix="/api/webhooks")


@webhooks_bp.route("", methods=["GET"])
def list_webhooks():
    result = Webhook.list_all(
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@webhooks_bp.route("", methods=["POST"])
def create_webhook():
    data = request.get_json(force=True)
    if not data.get("url"):
        return jsonify({"error": "url is required"}), 400
    data["is_active"] = data.get("is_active", "true")
    data["failure_count"] = "0"
    data["status"] = "active"
    hook = Webhook.create(data)
    return jsonify(hook), 201


@webhooks_bp.route("/<hook_id>", methods=["GET"])
def get_webhook(hook_id):
    hook = Webhook.get_by_id(hook_id)
    if not hook:
        return jsonify({"error": "Webhook not found"}), 404
    return jsonify(hook)


@webhooks_bp.route("/<hook_id>", methods=["PUT"])
def update_webhook(hook_id):
    data = request.get_json(force=True)
    hook = Webhook.update(hook_id, data)
    if not hook:
        return jsonify({"error": "Webhook not found"}), 404
    return jsonify(hook)


@webhooks_bp.route("/<hook_id>", methods=["DELETE"])
def delete_webhook(hook_id):
    if not Webhook.delete(hook_id):
        return jsonify({"error": "Webhook not found"}), 404
    return jsonify({"deleted": True})


@webhooks_bp.route("/test/<hook_id>", methods=["POST"])
def test_webhook(hook_id):
    """Send a test event to a webhook."""
    hook = Webhook.get_by_id(hook_id)
    if not hook:
        return jsonify({"error": "Webhook not found"}), 404

    from services.webhook_service import WebhookService
    WebhookService._send(hook, "test.ping", {"message": "Test webhook"})
    return jsonify({"sent": True})

