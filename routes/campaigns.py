"""Campaign management API routes."""

from flask import Blueprint, request, jsonify
from models.campaign import Campaign
from models.blog import Blog
from services.campaign_service import CampaignService
from services.blog_service import BlogService

campaigns_bp = Blueprint("campaigns", __name__, url_prefix="/api/campaigns")


def _json_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    s = str(value).strip().lower()
    if s in ("true", "1", "yes"):
        return True
    if s in ("false", "0", "no", ""):
        return False
    return default


@campaigns_bp.route("", methods=["GET"])
def list_campaigns():
    result = Campaign.list_all(
        filters={"status": request.args.get("status")} if request.args.get("status") else None,
        search=request.args.get("search"),
        sort_by=request.args.get("sort_by", "created_at"),
        sort_order="desc",
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@campaigns_bp.route("", methods=["POST"])
def create_campaign():
    data = request.get_json(force=True)
    if not data.get("name") or not data.get("brand_id"):
        return jsonify({"error": "name and brand_id are required"}), 400

    campaign = CampaignService.create_campaign(
        name=data["name"],
        brand_id=data["brand_id"],
        template_id=data.get("template_id"),
        category_ids=data.get("category_ids", []),
        location_ids=data.get("location_ids", []),
        keyword_ids=data.get("keyword_ids", []),
        target_keywords=data.get("target_keywords", []),
        tone=data.get("tone", "professional"),
        language=data.get("language", "en"),
        blog_length=data.get("blog_length", 1500),
        auto_publish=_json_bool(data.get("auto_publish"), False),
    )
    return jsonify(campaign), 201


@campaigns_bp.route("/<campaign_id>", methods=["GET"])
def get_campaign(campaign_id):
    progress = CampaignService.get_campaign_progress(campaign_id)
    if not progress:
        return jsonify({"error": "Campaign not found"}), 404
    return jsonify(progress)


@campaigns_bp.route("/<campaign_id>/execute", methods=["POST"])
def execute_campaign(campaign_id):
    # Admin client sends Content-Type: application/json with no body; get_json(force=True) 400s on empty.
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    async_mode = data.get("async", True)
    result = CampaignService.execute_campaign(campaign_id, async_mode=async_mode)
    if not result:
        return jsonify({"error": "Campaign not found"}), 404
    if result.get("error"):
        return jsonify(result), 409
    return jsonify(result)


@campaigns_bp.route("/<campaign_id>", methods=["DELETE"])
def delete_campaign(campaign_id):
    if not Campaign.delete(campaign_id):
        return jsonify({"error": "Campaign not found"}), 404
    return jsonify({"deleted": True})


@campaigns_bp.route("/<campaign_id>/blogs", methods=["GET"])
def campaign_blogs(campaign_id):
    blogs = Blog.get_by_campaign(campaign_id)
    items = [BlogService.attach_current_seo_score(dict(b), persist=True) for b in blogs]
    return jsonify({"items": items, "total": len(items)})


@campaigns_bp.route("/<campaign_id>/publish-blogs", methods=["POST"])
def publish_campaign_blogs(campaign_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    blog_ids = data.get("blog_ids")
    if not isinstance(blog_ids, list):
        return jsonify({"error": "blog_ids must be a list"}), 400

    force = bool(data.get("force"))
    result = CampaignService.publish_selected_blogs(campaign_id, blog_ids, force=force)
    if result is None:
        return jsonify({"error": "Campaign not found"}), 404
    if result.get("error"):
        return jsonify(result), 400
    return jsonify(result)

