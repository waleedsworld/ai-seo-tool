"""Admin dashboard routes - serves Jinja2 templates for the admin UI."""

import json
from datetime import datetime

from flask import Blueprint, render_template, abort

from config import Config

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
def dashboard():
    return render_template("admin/dashboard.html")


@admin_bp.route("/brands")
def brands():
    return render_template("admin/brands.html")


@admin_bp.route("/brands/<brand_id>")
def brand_detail(brand_id):
    return render_template("admin/brand_detail.html", brand_id=brand_id)


@admin_bp.route("/blogs")
def blogs():
    return render_template("admin/blogs.html")


@admin_bp.route("/blogs/<blog_id>/edit")
def blog_editor(blog_id):
    return render_template("admin/blog_editor.html", blog_id=blog_id)


@admin_bp.route("/blogs/<blog_id>/preview")
def blog_preview(blog_id):
    """Render blog like the public page, by id, for any status (drafts cannot use /brand/slug)."""
    from models.blog import Blog
    from models.brand import Brand
    from models.category import Category
    from models.location import Location
    from models.author import Author

    blog = Blog.get_by_id(blog_id)
    if not blog:
        abort(404)

    brand = Brand.get_by_id(blog["brand_id"]) if blog.get("brand_id") else None
    category = Category.get_by_id(blog["category_id"]) if blog.get("category_id") else None
    location = Location.get_by_id(blog["location_id"]) if blog.get("location_id") else None
    author = Author.get_by_id(blog["author_id"]) if blog.get("author_id") else None

    schemas = []
    if blog.get("schema_json"):
        try:
            schemas = json.loads(blog["schema_json"])
            if not isinstance(schemas, list):
                schemas = [schemas]
        except (json.JSONDecodeError, TypeError):
            pass

    faqs = []
    if blog.get("faq_json"):
        try:
            faqs = json.loads(blog["faq_json"])
        except (json.JSONDecodeError, TypeError):
            pass

    related_blogs = []
    if blog.get("category_id"):
        related_blogs = Blog.get_by_category(blog["category_id"])
    if not related_blogs and blog.get("location_id"):
        related_blogs = Blog.get_by_location(blog["location_id"])
    related_blogs = [b for b in related_blogs if b["id"] != blog["id"] and b.get("status") == "published"]

    return render_template(
        "blog_post.html",
        blog=blog,
        brand=brand,
        category=category,
        location=location,
        author=author,
        schemas=schemas,
        faqs=faqs,
        related_blogs=related_blogs[:4],
        base_url=Config.BASE_URL,
        now_year=datetime.now().year,
        is_draft_preview=True,
    )


@admin_bp.route("/keywords")
def keywords():
    return render_template("admin/keywords.html")


@admin_bp.route("/categories")
def categories():
    return render_template("admin/categories.html")


@admin_bp.route("/locations")
def locations():
    return render_template("admin/locations.html")


@admin_bp.route("/templates")
def templates_page():
    return render_template("admin/templates_page.html")


@admin_bp.route("/campaigns")
def campaigns():
    return render_template("admin/campaigns.html")


@admin_bp.route("/campaigns/<campaign_id>")
def campaign_detail(campaign_id):
    return render_template("admin/campaign_detail.html", campaign_id=campaign_id)


@admin_bp.route("/seo")
def seo_tools():
    return render_template("admin/seo_tools.html")


@admin_bp.route("/analytics")
def analytics():
    return render_template("admin/analytics.html")


@admin_bp.route("/analytics/<blog_id>")
def analytics_blog(blog_id):
    return render_template("admin/analytics_blog.html", blog_id=blog_id)


@admin_bp.route("/internal-links")
def internal_links():
    return render_template("admin/internal_links.html")


@admin_bp.route("/link-repair")
def link_repair():
    """List posts with in-body links that would 404 on the public host; open in editor to fix (ISS-05)."""
    return render_template("admin/link_repair.html")


@admin_bp.route("/schema")
def schema():
    return render_template("admin/schema.html")


@admin_bp.route("/ab-tests")
def ab_tests():
    return render_template("admin/ab_tests.html")


@admin_bp.route("/schedules")
def schedules():
    return render_template("admin/schedules.html")


@admin_bp.route("/redirects")
def redirects():
    return render_template("admin/redirects.html")


@admin_bp.route("/sitemap")
def sitemap():
    return render_template("admin/sitemap.html")


@admin_bp.route("/competitors")
def competitors():
    return render_template("admin/competitors.html")


@admin_bp.route("/webhooks")
def webhooks():
    return render_template("admin/webhooks.html")


@admin_bp.route("/export-import")
def export_import():
    return render_template("admin/export_import.html")


@admin_bp.route("/settings")
def settings():
    return render_template("admin/settings.html")

