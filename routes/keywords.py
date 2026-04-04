"""Keyword CRUD and research API routes."""

from flask import Blueprint, request, jsonify
from models.keyword import Keyword
from models.location import Location
from agents.keyword_researcher import KeywordResearcherAgent
from utils.slug import generate_slug

keywords_bp = Blueprint("keywords", __name__, url_prefix="/api/keywords")


@keywords_bp.route("", methods=["GET"])
def list_keywords():
    filters = {}
    for key in ["brand_id", "category_id", "location_id", "keyword_type", "intent", "is_local"]:
        val = request.args.get(key)
        if val:
            filters[key] = val

    result = Keyword.list_all(
        filters=filters,
        search=request.args.get("search"),
        sort_by=request.args.get("sort_by", "keyword"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@keywords_bp.route("", methods=["POST"])
def create_keyword():
    data = request.get_json(force=True)
    if not data.get("keyword"):
        return jsonify({"error": "keyword is required"}), 400
    data["slug"] = generate_slug(data["keyword"])
    data["status"] = data.get("status", "active")
    kw = Keyword.create(data)
    return jsonify(kw), 201


@keywords_bp.route("/<kw_id>", methods=["DELETE"])
def delete_keyword(kw_id):
    deleted = Keyword.delete(kw_id)
    if not deleted:
        return jsonify({"error": "Keyword not found"}), 404
    return jsonify({"deleted": True})


@keywords_bp.route("/research", methods=["POST"])
def research_keywords():
    data = request.get_json(force=True)
    topic = data.get("topic", "")
    location = data.get("location")
    industry = data.get("industry")
    count = data.get("count", 20)

    if not topic:
        return jsonify({"error": "topic is required"}), 400

    try:
        result = KeywordResearcherAgent.research(topic, location, industry, count)
        return jsonify(result.get("parsed", {}))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@keywords_bp.route("/suggest", methods=["POST"])
def suggest_keywords():
    data = request.get_json(force=True)
    topic = data.get("topic", "")
    try:
        result = KeywordResearcherAgent.research(topic, count=10)
        parsed = result.get("parsed", {})
        return jsonify(parsed.get("lsi_keywords", []))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@keywords_bp.route("/long-tail", methods=["POST"])
def long_tail():
    data = request.get_json(force=True)
    seed = data.get("keyword", "")
    location = data.get("location")
    count = data.get("count", 15)

    if not seed:
        return jsonify({"error": "keyword is required"}), 400

    try:
        result = KeywordResearcherAgent.generate_long_tail(seed, location, count)
        return jsonify(result.get("parsed", []))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@keywords_bp.route("/cluster", methods=["POST"])
def cluster_keywords():
    data = request.get_json(force=True)
    keywords = data.get("keywords", [])
    if not keywords:
        return jsonify({"error": "keywords array required"}), 400

    try:
        result = KeywordResearcherAgent.cluster_keywords(keywords)
        return jsonify(result.get("parsed", {}))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@keywords_bp.route("/local", methods=["POST"])
def local_variants():
    data = request.get_json(force=True)
    keyword = data.get("keyword", "")
    location_ids = data.get("location_ids", [])

    if not keyword:
        return jsonify({"error": "keyword is required"}), 400

    locations = []
    for lid in location_ids:
        loc = Location.get_by_id(lid)
        if loc:
            locations.append(loc.get("name", ""))

    if not locations:
        locations = ["Dubai", "Abu Dhabi", "Sharjah"]

    try:
        result = KeywordResearcherAgent.generate_local_variants(keyword, locations)
        return jsonify(result.get("parsed", []))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@keywords_bp.route("/gaps", methods=["GET"])
def keyword_gaps():
    from services.seo_service import SEOService
    brand_id = request.args.get("brand_id")
    gaps = SEOService.content_gap_analysis(brand_id=brand_id)
    return jsonify({"gaps": gaps})

