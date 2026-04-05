"""Competitor analysis API routes."""

from flask import Blueprint, request, jsonify
from models.competitor import Competitor
from agents.competitor_analyzer import CompetitorAnalyzerAgent
import json

competitors_bp = Blueprint("competitors", __name__, url_prefix="/api/competitors")


@competitors_bp.route("", methods=["GET"])
def list_competitors():
    result = Competitor.list_all(
        search=request.args.get("search"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@competitors_bp.route("", methods=["POST"])
def add_competitor():
    data = request.get_json(force=True)
    if not data.get("domain"):
        return jsonify({"error": "domain is required"}), 400
    data["status"] = "active"
    comp = Competitor.create(data)
    return jsonify(comp), 201


@competitors_bp.route("/<comp_id>", methods=["GET"])
def get_competitor(comp_id):
    comp = Competitor.get_by_id(comp_id)
    if not comp:
        return jsonify({"error": "Competitor not found"}), 404
    return jsonify(comp)


@competitors_bp.route("/<comp_id>", methods=["DELETE"])
def delete_competitor(comp_id):
    if not Competitor.delete(comp_id):
        return jsonify({"error": "Competitor not found"}), 404
    return jsonify({"deleted": True})


@competitors_bp.route("/analyze", methods=["POST"])
def analyze_competitor():
    data = request.get_json(force=True)
    url = data.get("url", "")
    our_keyword = data.get("keyword")

    if not url:
        return jsonify({"error": "url is required"}), 400

    try:
        result = CompetitorAnalyzerAgent.analyze_competitor(url, our_keyword)
        return jsonify(result.get("parsed", result))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@competitors_bp.route("/gap-analysis", methods=["POST"])
def gap_analysis():
    data = request.get_json(force=True)
    competitor_url = data.get("competitor_url", "")
    brand_id = data.get("brand_id")

    from models.blog import Blog
    our_blogs = Blog.get_by_brand(brand_id) if brand_id else Blog.list_all(per_page=9999)["items"]
    our_summary = "\n".join([f"- {b.get('title', '')} (keyword: {b.get('target_keyword', '')})" for b in our_blogs[:30]])

    competitor_summary = ""
    if competitor_url:
        scraped = CompetitorAnalyzerAgent.scrape_to_markdown(competitor_url)
        competitor_summary = scraped.get("markdown", "")[:3000]

    try:
        result = CompetitorAnalyzerAgent.gap_analysis(our_summary, competitor_summary)
        return jsonify(result.get("parsed", {}))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@competitors_bp.route("/scrape", methods=["POST"])
def scrape_page():
    """Scrape a page to markdown (requests first, firecrawl fallback)."""
    data = request.get_json(force=True)
    url = data.get("url", "")
    if not url:
        return jsonify({"error": "url is required"}), 400

    result = CompetitorAnalyzerAgent.scrape_to_markdown(url)
    return jsonify(result)

