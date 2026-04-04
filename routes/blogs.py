"""Blog CRUD and generation API routes."""

import os
import uuid

from flask import Blueprint, current_app, jsonify, request
from models.blog import Blog
from models.audit_log import AuditLog
from services.blog_service import BlogService
from utils.seo_helpers import (
    calculate_seo_score,
    calculate_keyword_density,
    extract_text_from_html,
    build_seo_improvements,
)
from utils.hosted_link_audit import audit_html_hosted_links

blogs_bp = Blueprint("blogs", __name__, url_prefix="/api/blogs")


@blogs_bp.route("", methods=["GET"])
def list_blogs():
    filters = {}
    for key in ["brand_id", "category_id", "location_id", "status", "language", "campaign_id"]:
        val = request.args.get(key)
        if val:
            filters[key] = val

    result = Blog.list_all(
        filters=filters,
        search=request.args.get("search"),
        sort_by=request.args.get("sort_by", "created_at"),
        sort_order=request.args.get("sort_order", "desc"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    # Strip heavy content from list view
    for item in result["items"]:
        item.pop("content_html", None)
        item.pop("content_markdown", None)
        item.pop("schema_json", None)
    return jsonify(result)


@blogs_bp.route("/<blog_id>", methods=["GET"])
def get_blog(blog_id):
    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404
    blog = BlogService.attach_current_seo_score(blog, persist=True)
    return jsonify(blog)


@blogs_bp.route("/<blog_id>", methods=["PUT"])
def update_blog(blog_id):
    data = request.get_json(force=True)
    blog = Blog.update(blog_id, data)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404
    # Recalculate SEO score on update
    updated = Blog.get_by_id(blog_id)
    score = calculate_seo_score(updated)
    Blog.update(blog_id, {"seo_score": str(score["score"])})
    AuditLog.log("blog", blog_id, "updated", "Blog updated manually")
    return jsonify(Blog.get_by_id(blog_id))


_ALLOWED_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
_MAX_IMAGE_BYTES = 6 * 1024 * 1024


@blogs_bp.route("/<blog_id>/upload-image", methods=["POST"])
def upload_blog_image(blog_id):
    """Store a blog image under static/uploads/blog and return a public URL path."""
    if not Blog.get_by_id(blog_id):
        return jsonify({"error": "Blog not found"}), 404
    if "file" not in request.files:
        return jsonify({"error": "file field is required"}), 400
    f = request.files["file"]
    if not f or not f.filename:
        return jsonify({"error": "empty file"}), 400
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in _ALLOWED_IMAGE_EXT:
        return jsonify({"error": "allowed types: jpg, png, gif, webp"}), 400
    f.seek(0, os.SEEK_END)
    size = f.tell()
    f.seek(0)
    if size > _MAX_IMAGE_BYTES:
        return jsonify({"error": "file too large (max 6MB)"}), 400
    if size == 0:
        return jsonify({"error": "empty file"}), 400

    name = f"{uuid.uuid4().hex}{ext}"
    upload_dir = os.path.join(current_app.root_path, "static", "uploads", "blog")
    os.makedirs(upload_dir, exist_ok=True)
    path = os.path.join(upload_dir, name)
    f.save(path)
    url = f"/static/uploads/blog/{name}"
    AuditLog.log("blog", blog_id, "image_upload", name)
    return jsonify({"url": url, "filename": name}), 201


@blogs_bp.route("/<blog_id>", methods=["DELETE"])
def delete_blog(blog_id):
    from models.sitemap import SitemapEntry
    SitemapEntry.remove_for_blog(blog_id)
    deleted = Blog.delete(blog_id)
    if not deleted:
        return jsonify({"error": "Blog not found"}), 404
    AuditLog.log("blog", blog_id, "deleted", "Blog deleted")
    return jsonify({"deleted": True})


# --- Generation Endpoints ---

@blogs_bp.route("/generate", methods=["POST"])
def generate_blog():
    data = request.get_json(force=True)
    if not data.get("target_keyword"):
        return jsonify({"error": "target_keyword is required"}), 400

    try:
        result = BlogService.generate_blog(
            brand_id=data.get("brand_id"),
            category_id=data.get("category_id"),
            location_id=data.get("location_id"),
            target_keyword=data["target_keyword"],
            tone=data.get("tone", "professional"),
            language=data.get("language", "en"),
            word_count=int(data.get("word_count", 1500)),
            template_id=data.get("template_id"),
            author_id=data.get("author_id"),
            additional_context=data.get("additional_context", ""),
            auto_publish=data.get("auto_publish", False),
        )
        return jsonify(result), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@blogs_bp.route("/generate-bulk", methods=["POST"])
def generate_bulk():
    data = request.get_json(force=True)
    keywords = data.get("keywords", [])
    location_ids = data.get("location_ids", [])
    brand_id = data.get("brand_id")

    if not keywords:
        return jsonify({"error": "keywords array required"}), 400

    template_id = data.get("template_id") or None
    try:
        bulk_word_count = int(data.get("word_count", 1500))
    except (TypeError, ValueError):
        bulk_word_count = 1500

    results = []
    for kw in keywords:
        locs = location_ids if location_ids else [None]
        for loc_id in locs:
            try:
                result = BlogService.generate_blog(
                    brand_id=brand_id,
                    category_id=data.get("category_id"),
                    location_id=loc_id,
                    target_keyword=kw,
                    tone=data.get("tone", "professional"),
                    language=data.get("language", "en"),
                    word_count=bulk_word_count,
                    template_id=template_id,
                    additional_context=data.get("additional_context", ""),
                    auto_publish=data.get("auto_publish", False),
                )
                results.append({"keyword": kw, "location_id": loc_id, "status": "success", "url": result.get("url")})
            except Exception as e:
                results.append({"keyword": kw, "location_id": loc_id, "status": "failed", "error": str(e)})

    return jsonify({"results": results, "total": len(results)})


@blogs_bp.route("/<blog_id>/hosted-link-audit", methods=["GET"])
def hosted_link_audit(blog_id):
    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404
    audit = audit_html_hosted_links(
        blog.get("content_html") or "",
        None,
        source_blog=blog,
    )
    return jsonify(audit)


@blogs_bp.route("/<blog_id>/publish", methods=["POST"])
def publish_blog(blog_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    force = bool(data.get("force"))
    result = BlogService.publish_blog(blog_id, force=force)
    if not result:
        return jsonify({"error": "Blog not found"}), 404
    if result.get("blocked"):
        return jsonify(result), 409
    return jsonify(result)


@blogs_bp.route("/<blog_id>/unpublish", methods=["POST"])
def unpublish_blog(blog_id):
    result = BlogService.unpublish_blog(blog_id)
    if not result:
        return jsonify({"error": "Blog not found"}), 404
    return jsonify(result)


@blogs_bp.route("/<blog_id>/regenerate", methods=["POST"])
def regenerate_blog(blog_id):
    try:
        result = BlogService.regenerate_blog(blog_id)
        if not result:
            return jsonify({"error": "Blog not found"}), 404
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@blogs_bp.route("/<blog_id>/optimize", methods=["POST"])
def optimize_blog(blog_id):
    data = request.get_json(force=True) if request.is_json else {}
    custom_prompt = data.get("custom_prompt", "")
    preview = data.get("preview", False)
    try:
        result = BlogService.optimize_blog(blog_id, custom_prompt=custom_prompt, preview=preview)
        if not result:
            return jsonify({"error": "Blog not found"}), 404
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@blogs_bp.route("/<blog_id>/add-faqs", methods=["POST"])
def add_faqs(blog_id):
    data = request.get_json(force=True) if request.is_json else {}
    count = data.get("count", 5)
    custom_prompt = data.get("custom_prompt", "")
    preview = data.get("preview", False)
    try:
        result = BlogService.add_faqs(blog_id, count=count, custom_prompt=custom_prompt, preview=preview)
        if not result:
            return jsonify({"error": "Blog not found"}), 404
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@blogs_bp.route("/<blog_id>/add-schema", methods=["POST"])
def add_schema(blog_id):
    from agents.schema_generator import SchemaGeneratorAgent
    from models.brand import Brand
    from models.author import Author
    import json

    data = request.get_json(force=True) if request.is_json else {}
    preview = data.get("preview", False)

    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    brand = Brand.get_by_id(blog["brand_id"]) if blog.get("brand_id") else None
    author = Author.get_by_id(blog["author_id"]) if blog.get("author_id") else None
    faqs = None
    if blog.get("faq_json"):
        try:
            faqs = json.loads(blog["faq_json"])
        except (json.JSONDecodeError, TypeError):
            pass

    try:
        result = SchemaGeneratorAgent.generate_all_schemas(blog, brand, author, faqs)
        schemas = result.get("parsed", [])

        if preview:
            return jsonify({"preview": True, "blog_id": blog_id, "schemas": schemas})

        Blog.update(blog_id, {"schema_json": json.dumps(schemas)})
        return jsonify({"blog_id": blog_id, "schemas": schemas})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@blogs_bp.route("/<blog_id>/translate", methods=["POST"])
def translate_blog(blog_id):
    data = request.get_json(force=True) if request.is_json else {}
    target_lang = data.get("target_lang", "ar")
    custom_prompt = data.get("custom_prompt", "")
    preview = data.get("preview", False)
    try:
        result = BlogService.translate_blog(blog_id, target_lang, custom_prompt=custom_prompt, preview=preview)
        if not result:
            return jsonify({"error": "Blog not found"}), 404
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@blogs_bp.route("/<blog_id>/rewrite", methods=["POST"])
def rewrite_blog(blog_id):
    data = request.get_json(force=True) if request.is_json else {}
    style = data.get("style", "improve")
    custom_prompt = data.get("custom_prompt", "")
    preview = data.get("preview", False)
    try:
        result = BlogService.rewrite_blog(blog_id, style, custom_prompt=custom_prompt, preview=preview)
        if not result:
            return jsonify({"error": "Blog not found"}), 404
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@blogs_bp.route("/<blog_id>/apply-content", methods=["POST"])
def apply_content(blog_id):
    """Apply previewed/edited AI content to a blog."""
    data = request.get_json(force=True)
    content_html = data.get("content_html")
    if not content_html:
        return jsonify({"error": "content_html is required"}), 400

    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    plain_text = extract_text_from_html(content_html)
    wc = len(plain_text.split())

    Blog.update(blog_id, {
        "content_html": content_html,
        "word_count": str(wc),
        "keyword_density": str(calculate_keyword_density(plain_text, blog.get("target_keyword", ""))),
    })

    updated = Blog.get_by_id(blog_id)
    new_score = calculate_seo_score(updated)
    Blog.update(blog_id, {"seo_score": str(new_score["score"])})

    AuditLog.log("blog", blog_id, "content_applied", "Applied AI-generated content after review")
    return jsonify({"blog_id": blog_id, "seo_score": new_score, "word_count": wc})


@blogs_bp.route("/<blog_id>/save-faqs", methods=["POST"])
def save_faqs(blog_id):
    """Save user-edited FAQs to a blog (after preview/edit)."""
    import json as json_mod
    data = request.get_json(force=True)
    faqs = data.get("faqs", [])

    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    Blog.update(blog_id, {"faq_json": json_mod.dumps(faqs)})

    # Update FAQ schema too
    from utils.local_seo import generate_faq_schema as gen_faq_schema
    existing_schemas = []
    if blog.get("schema_json"):
        try:
            existing_schemas = json_mod.loads(blog["schema_json"])
            # Remove existing FAQ schemas
            existing_schemas = [s for s in existing_schemas if s.get("@type") != "FAQPage"]
        except (json_mod.JSONDecodeError, TypeError):
            pass

    faq_schema = gen_faq_schema(faqs)
    if faq_schema:
        existing_schemas.append(faq_schema)
    Blog.update(blog_id, {"schema_json": json_mod.dumps(existing_schemas)})

    # Recalculate SEO score
    updated = Blog.get_by_id(blog_id)
    new_score = calculate_seo_score(updated)
    Blog.update(blog_id, {"seo_score": str(new_score["score"])})

    AuditLog.log("blog", blog_id, "faqs_saved", f"Saved {len(faqs)} FAQs after review")
    return jsonify({"blog_id": blog_id, "faqs": faqs, "seo_score": new_score})


@blogs_bp.route("/<blog_id>/save-schema", methods=["POST"])
def save_schema(blog_id):
    """Save user-edited schema JSON to a blog (after preview/edit)."""
    import json as json_mod
    data = request.get_json(force=True)
    schemas = data.get("schemas", [])

    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    Blog.update(blog_id, {"schema_json": json_mod.dumps(schemas)})

    updated = Blog.get_by_id(blog_id)
    new_score = calculate_seo_score(updated)
    Blog.update(blog_id, {"seo_score": str(new_score["score"])})

    AuditLog.log("blog", blog_id, "schema_saved", "Saved schema after review")
    return jsonify({"blog_id": blog_id, "schemas": schemas, "seo_score": new_score})


@blogs_bp.route("/<blog_id>/seo-score", methods=["GET"])
def get_seo_score(blog_id):
    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404
    score = calculate_seo_score(blog)
    score = {**score, "improvements": build_seo_improvements(blog, score, limit=10)}
    return jsonify(score)


@blogs_bp.route("/<blog_id>/duplicate", methods=["POST"])
def duplicate_blog(blog_id):
    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    from utils.slug import ensure_unique_slug
    existing_slugs = Blog.get_all_values("slug")
    new_slug = ensure_unique_slug(blog["slug"] + "-copy", existing_slugs)

    new_data = {k: v for k, v in blog.items() if k not in ("id", "created_at", "updated_at")}
    new_data["slug"] = new_slug
    new_data["status"] = "draft"
    new_data["published_at"] = ""
    new_data["scheduled_at"] = ""
    new_data["views"] = "0"
    new_data["clicks"] = "0"
    new_data["avg_time_on_page"] = "0"
    new_data["title"] = blog.get("title", "") + " (Copy)"
    new_data["parent_version_id"] = ""
    new_data["translated_id"] = ""

    # New slug: do not carry URL-bound or structured SEO from the source.
    new_data["canonical_url"] = ""
    new_data["hreflang_en"] = ""
    new_data["hreflang_ar"] = ""
    new_data["schema_json"] = ""
    new_data["faq_json"] = ""
    new_data["headings_json"] = ""
    new_data["internal_links_json"] = ""
    new_data["external_links_json"] = ""
    new_data["seo_score"] = "0"
    new_data["featured_image"] = ""
    new_data["image_alt_text"] = ""
    new_data["og_image"] = ""

    new_blog = Blog.create(new_data)
    AuditLog.log("blog", new_blog["id"], "duplicated", f"Duplicated from {blog_id}")
    return jsonify(new_blog), 201


@blogs_bp.route("/stats", methods=["GET"])
def blog_stats():
    return jsonify(Blog.get_stats())

