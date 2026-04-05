"""Schema markup generation API routes."""

import json
from flask import Blueprint, request, jsonify
from models.blog import Blog
from models.brand import Brand
from models.author import Author
from utils.local_seo import (
    generate_article_schema, generate_faq_schema,
    generate_local_business_schema, generate_breadcrumb_schema,
    generate_howto_schema,
)

schema_markup_bp = Blueprint("schema_markup", __name__, url_prefix="/api/schema")


@schema_markup_bp.route("/article/<blog_id>", methods=["POST"])
def article_schema(blog_id):
    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    brand = Brand.get_by_id(blog["brand_id"]) if blog.get("brand_id") else None
    author = Author.get_by_id(blog["author_id"]) if blog.get("author_id") else None

    schema = generate_article_schema(blog, brand, author)
    # Save to blog
    _merge_schema(blog_id, blog, schema)
    return jsonify(schema)


@schema_markup_bp.route("/faq/<blog_id>", methods=["POST"])
def faq_schema(blog_id):
    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    faqs = []
    if blog.get("faq_json"):
        try:
            faqs = json.loads(blog["faq_json"])
        except (json.JSONDecodeError, TypeError):
            pass

    if not faqs:
        return jsonify({"error": "No FAQs found for this blog"}), 400

    schema = generate_faq_schema(faqs)
    _merge_schema(blog_id, blog, schema)
    return jsonify(schema)


@schema_markup_bp.route("/local-business/<brand_id>", methods=["POST"])
def local_business_schema(brand_id):
    brand = Brand.get_by_id(brand_id)
    if not brand:
        return jsonify({"error": "Brand not found"}), 404

    data = request.get_json(force=True) if request.is_json else {}
    location_id = data.get("location_id")
    location = None
    if location_id:
        from models.location import Location
        location = Location.get_by_id(location_id)

    schema = generate_local_business_schema(brand, location)
    return jsonify(schema)


@schema_markup_bp.route("/breadcrumb/<blog_id>", methods=["POST"])
def breadcrumb_schema(blog_id):
    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    from models.category import Category
    from models.location import Location
    from config import Config

    brand = Brand.get_by_id(blog["brand_id"]) if blog.get("brand_id") else None
    category = Category.get_by_id(blog["category_id"]) if blog.get("category_id") else None

    breadcrumbs = [{"name": "Home", "url": Config.BASE_URL}]
    if brand:
        breadcrumbs.append({"name": brand.get("name", ""), "url": f"{Config.BASE_URL}/{brand.get('slug', '')}"})
    if category:
        breadcrumbs.append({"name": category.get("name", ""), "url": f"{Config.BASE_URL}/category/{category.get('slug', '')}"})
    breadcrumbs.append({"name": blog.get("title", ""), "url": blog.get("canonical_url", "")})

    schema = generate_breadcrumb_schema(breadcrumbs)
    _merge_schema(blog_id, blog, schema)
    return jsonify(schema)


@schema_markup_bp.route("/how-to/<blog_id>", methods=["POST"])
def howto_schema(blog_id):
    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    data = request.get_json(force=True) if request.is_json else {}
    steps = data.get("steps", [])
    title = data.get("title", blog.get("title", ""))

    if not steps:
        return jsonify({"error": "steps array required"}), 400

    schema = generate_howto_schema(title, steps)
    _merge_schema(blog_id, blog, schema)
    return jsonify(schema)


def _merge_schema(blog_id, blog, new_schema):
    """Merge a new schema into blog's existing schemas."""
    existing = []
    if blog.get("schema_json"):
        try:
            existing = json.loads(blog["schema_json"])
            if not isinstance(existing, list):
                existing = [existing]
        except (json.JSONDecodeError, TypeError):
            pass

    existing.append(new_schema)
    Blog.update(blog_id, {"schema_json": json.dumps(existing)})

