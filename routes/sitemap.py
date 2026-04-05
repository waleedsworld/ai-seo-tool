"""Sitemap and robots.txt routes."""

from flask import Blueprint, request, jsonify, Response
from services.sitemap_service import SitemapService
from models.sitemap import SitemapEntry
from config import Config

sitemap_bp = Blueprint("sitemap", __name__)


@sitemap_bp.route("/sitemap.xml", methods=["GET"])
def sitemap_xml():
    """Serve dynamic XML sitemap."""
    xml = SitemapService.generate_xml()
    return Response(xml, mimetype="application/xml")


@sitemap_bp.route("/robots.txt", methods=["GET"])
def robots_txt():
    """Serve dynamic robots.txt."""
    content = f"""User-agent: *
Allow: /

Sitemap: {Config.BASE_URL}/sitemap.xml

# Disallow admin/API paths from crawling
Disallow: /api/
"""
    return Response(content, mimetype="text/plain")


# --- Sitemap Management API ---

@sitemap_bp.route("/api/sitemap", methods=["GET"])
def list_sitemap_entries():
    result = SitemapEntry.list_all(
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 100)),
    )
    return jsonify(result)


@sitemap_bp.route("/api/sitemap/rebuild", methods=["POST"])
def rebuild_sitemap():
    """Rebuild entire sitemap from all published content."""
    result = SitemapService.rebuild_sitemap()
    return jsonify(result)


@sitemap_bp.route("/api/sitemap/stats", methods=["GET"])
def sitemap_stats():
    return jsonify(SitemapService.get_stats())


@sitemap_bp.route("/api/sitemap/urls", methods=["GET"])
def all_urls():
    return jsonify(SitemapService.get_all_urls())


@sitemap_bp.route("/api/sitemap/add", methods=["POST"])
def add_entry():
    data = request.get_json(force=True)
    if not data.get("url"):
        return jsonify({"error": "url is required"}), 400
    data["is_indexed"] = data.get("is_indexed", "true")
    data["changefreq"] = data.get("changefreq", "weekly")
    data["priority"] = data.get("priority", "0.5")
    from datetime import datetime, timezone
    data["lastmod"] = datetime.now(timezone.utc).isoformat()
    entry = SitemapEntry.create(data)
    return jsonify(entry), 201


@sitemap_bp.route("/api/sitemap/<entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    if not SitemapEntry.delete(entry_id):
        return jsonify({"error": "Entry not found"}), 404
    return jsonify({"deleted": True})

