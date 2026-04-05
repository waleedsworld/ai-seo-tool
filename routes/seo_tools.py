"""SEO Tools API routes - audit, analysis, optimization tools."""

from flask import Blueprint, request, jsonify
from config import Config
from models.blog import Blog
from models.brand import Brand
from services.seo_service import SEOService
from agents.meta_generator import MetaGeneratorAgent
from agents.headline_generator import HeadlineGeneratorAgent
from utils.hosted_link_audit import audit_html_hosted_links

seo_tools_bp = Blueprint("seo_tools", __name__, url_prefix="/api/seo")


@seo_tools_bp.route("/audit/<blog_id>", methods=["POST"])
def audit_blog(blog_id):
    try:
        result = SEOService.audit_blog(blog_id)
        if not result:
            return jsonify({"error": "Blog not found"}), 404
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@seo_tools_bp.route("/audit-all", methods=["POST"])
def audit_all():
    try:
        results = SEOService.audit_all()
        return jsonify({"audits": results, "total": len(results)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@seo_tools_bp.route("/scores", methods=["GET"])
def all_scores():
    return jsonify(SEOService.get_all_scores())


@seo_tools_bp.route("/audit-hosted-links", methods=["POST"])
def audit_hosted_links_bulk():
    """List published blogs whose HTML contains same-site links that would 404 on hosting.py."""
    data = request.get_json(silent=True) or {}
    ids = data.get("blog_ids")
    if ids is not None and not isinstance(ids, list):
        return jsonify({"error": "blog_ids must be a list or omitted"}), 400
    if ids:
        blogs = [Blog.get_by_id(str(i).strip()) for i in ids if i]
    else:
        blogs = Blog.get_published()
    issues = []
    scanned = 0
    for b in blogs:
        if not b:
            continue
        scanned += 1
        audit = audit_html_hosted_links(b.get("content_html") or "", Config.BASE_URL, source_blog=b)
        if not audit.get("ok"):
            issues.append({
                "blog_id": b["id"],
                "title": b.get("title", ""),
                "status": b.get("status", ""),
                "broken_links": audit.get("broken_links") or [],
            })
    return jsonify({"blogs_with_dead_routes": issues, "count": len(issues), "scanned": scanned})


@seo_tools_bp.route("/readability/<blog_id>", methods=["POST"])
def readability(blog_id):
    result = SEOService.readability_analysis(blog_id)
    if not result:
        return jsonify({"error": "Blog not found"}), 404
    return jsonify(result)


@seo_tools_bp.route("/keyword-density/<blog_id>", methods=["POST"])
def keyword_density(blog_id):
    result = SEOService.keyword_density_check(blog_id)
    if not result:
        return jsonify({"error": "Blog not found"}), 404
    return jsonify(result)


@seo_tools_bp.route("/heading-analysis/<blog_id>", methods=["POST"])
def heading_analysis(blog_id):
    result = SEOService.heading_analysis(blog_id)
    if not result:
        return jsonify({"error": "Blog not found"}), 404
    return jsonify(result)


@seo_tools_bp.route("/meta-generate", methods=["POST"])
def generate_meta():
    data = request.get_json(force=True)
    keyword = data.get("keyword", "")
    title = data.get("title", keyword)
    location = data.get("location")
    brand = data.get("brand")
    custom_prompt = data.get("custom_prompt", "")

    try:
        result = MetaGeneratorAgent.generate_meta(title, keyword, location, brand, custom_prompt=custom_prompt)
        return jsonify(result.get("parsed", {}))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@seo_tools_bp.route("/headlines", methods=["POST"])
def generate_headlines():
    data = request.get_json(force=True)
    keyword = data.get("keyword", "")
    count = data.get("count", 10)
    location = data.get("location")
    custom_prompt = data.get("custom_prompt", "")

    try:
        result = HeadlineGeneratorAgent.generate_headlines(keyword, count, location, custom_prompt=custom_prompt)
        return jsonify(result.get("parsed", []))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@seo_tools_bp.route("/cannibalization-check", methods=["POST"])
def cannibalization():
    data = request.get_json(force=True) if request.is_json else {}
    brand_id = data.get("brand_id")
    result = SEOService.cannibalization_check(brand_id)
    return jsonify({"cannibalized_keywords": result, "count": len(result)})


@seo_tools_bp.route("/content-gap", methods=["POST"])
def content_gap():
    data = request.get_json(force=True) if request.is_json else {}
    brand_id = data.get("brand_id")
    suggested = data.get("suggested_keywords")
    result = SEOService.content_gap_analysis(brand_id, suggested)
    return jsonify({"gaps": result, "count": len(result)})


@seo_tools_bp.route("/topical-map", methods=["POST"])
def topical_map():
    data = request.get_json(force=True)
    topic = (data.get("topic") or "").strip()
    location = (data.get("location") or "").strip() or None
    brand_id = data.get("brand_id")

    if not topic and brand_id:
        br = Brand.get_by_id(brand_id)
        if br:
            parts = [br.get("name"), br.get("industry")]
            topic = " — ".join(p for p in parts if p and str(p).strip())

    if not topic:
        return jsonify({"error": "topic is required (or provide brand_id with a brand that has a name)"}), 400

    try:
        result = SEOService.generate_topical_map(topic, location, brand_id)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@seo_tools_bp.route("/serp-preview/<blog_id>", methods=["GET"])
def serp_preview(blog_id):
    result = SEOService.serp_preview(blog_id)
    if not result:
        return jsonify({"error": "Blog not found"}), 404
    return jsonify(result)


@seo_tools_bp.route("/suggestions/<blog_id>", methods=["GET"])
def seo_suggestions(blog_id):
    try:
        result = SEOService.get_seo_suggestions(blog_id)
        if not result:
            return jsonify({"error": "Blog not found"}), 404
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@seo_tools_bp.route("/competitor-analysis", methods=["POST"])
def competitor_analysis():
    data = request.get_json(force=True)
    url = data.get("url", "")
    keyword = data.get("keyword")
    if not url:
        return jsonify({"error": "url is required"}), 400
    from agents.competitor_analyzer import CompetitorAnalyzerAgent
    try:
        result = CompetitorAnalyzerAgent.analyze_competitor(url, keyword)
        return jsonify(result.get("parsed", result))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

