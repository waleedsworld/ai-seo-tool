"""Tag CRUD API routes."""

from flask import Blueprint, request, jsonify
from models.tag import Tag
from models.blog import Blog
from agents.base_agent import LLMProvider
from utils.slug import generate_slug, ensure_unique_slug

tags_bp = Blueprint("tags", __name__, url_prefix="/api/tags")


@tags_bp.route("", methods=["GET"])
def list_tags():
    result = Tag.list_all(
        search=request.args.get("search"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 100)),
    )
    return jsonify(result)


@tags_bp.route("", methods=["POST"])
def create_tag():
    data = request.get_json(force=True)
    if not data.get("name"):
        return jsonify({"error": "name is required"}), 400
    existing = Tag.get_all_values("slug")
    data["slug"] = ensure_unique_slug(data["name"], existing)
    data["status"] = data.get("status", "active")
    tag = Tag.create(data)
    return jsonify(tag), 201


@tags_bp.route("/<tag_id>", methods=["GET"])
def get_tag(tag_id):
    tag = Tag.get_by_id(tag_id)
    if not tag:
        return jsonify({"error": "Tag not found"}), 404
    return jsonify(tag)


@tags_bp.route("/<tag_id>", methods=["PUT"])
def update_tag(tag_id):
    data = request.get_json(force=True)
    tag = Tag.update(tag_id, data)
    if not tag:
        return jsonify({"error": "Tag not found"}), 404
    return jsonify(tag)


@tags_bp.route("/<tag_id>", methods=["DELETE"])
def delete_tag(tag_id):
    if not Tag.delete(tag_id):
        return jsonify({"error": "Tag not found"}), 404
    return jsonify({"deleted": True})


@tags_bp.route("/<tag_id>/blogs", methods=["GET"])
def tag_blogs(tag_id):
    tag = Tag.get_by_id(tag_id)
    if not tag:
        return jsonify({"error": "Tag not found"}), 404
    tag_name = tag.get("name", "").lower()
    all_blogs = Blog.list_all(per_page=9999)
    matched = [b for b in all_blogs["items"] if tag_name in b.get("tags", "").lower()]
    return jsonify({"items": matched, "total": len(matched)})


@tags_bp.route("/auto-generate/<blog_id>", methods=["POST"])
def auto_generate_tags(blog_id):
    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    from utils.seo_helpers import extract_text_from_html
    text = extract_text_from_html(blog.get("content_html", ""))[:1000]
    keyword = blog.get("target_keyword", "")

    try:
        result = LLMProvider.call_json(
            prompt=f'Generate 5-8 SEO tags for a blog about "{keyword}". '
                   f'Content preview: {text[:500]}. '
                   f'Output as JSON: {{"tags": ["tag1", "tag2", ...]}}',
            system_prompt="You generate concise, relevant SEO tags for blog posts.",
        )
        tags = result.get("parsed", {}).get("tags", [])
        Blog.update(blog_id, {"tags": ", ".join(tags)})
        return jsonify({"blog_id": blog_id, "tags": tags})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

