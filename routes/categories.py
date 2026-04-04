"""Category CRUD API routes."""

from flask import Blueprint, request, jsonify
from models.category import Category
from models.blog import Blog
from models.audit_log import AuditLog
from utils.slug import generate_slug, ensure_unique_slug

categories_bp = Blueprint("categories", __name__, url_prefix="/api/categories")


@categories_bp.route("", methods=["GET"])
def list_categories():
    if request.args.get("tree") == "true":
        return jsonify(Category.get_tree())

    result = Category.list_all(
        filters={"status": request.args.get("status")} if request.args.get("status") else None,
        search=request.args.get("search"),
        sort_by=request.args.get("sort_by", "display_order"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@categories_bp.route("", methods=["POST"])
def create_category():
    data = request.get_json(force=True)
    if not data.get("name"):
        return jsonify({"error": "name is required"}), 400

    existing_slugs = Category.get_all_values("slug")
    data["slug"] = ensure_unique_slug(data["name"], existing_slugs)
    data["status"] = data.get("status", "active")

    category = Category.create(data)
    AuditLog.log("category", category["id"], "created", f"Category created: {category['name']}")
    return jsonify(category), 201


@categories_bp.route("/bulk", methods=["POST"])
def bulk_create():
    data = request.get_json(force=True)
    items = data.get("categories", [])
    if not items:
        return jsonify({"error": "categories array required"}), 400

    existing_slugs = set(Category.get_all_values("slug"))
    for item in items:
        slug = ensure_unique_slug(item.get("name", ""), existing_slugs)
        item["slug"] = slug
        item["status"] = item.get("status", "active")
        existing_slugs.add(slug)

    created = Category.bulk_create(items)
    return jsonify({"created": len(created), "items": created}), 201


@categories_bp.route("/<cat_id>", methods=["GET"])
def get_category(cat_id):
    cat = Category.get_by_id(cat_id)
    if not cat:
        return jsonify({"error": "Category not found"}), 404
    cat["children"] = Category.get_children(cat_id)
    return jsonify(cat)


@categories_bp.route("/<cat_id>", methods=["PUT"])
def update_category(cat_id):
    data = request.get_json(force=True)
    if data.get("name"):
        existing_slugs = Category.get_all_values("slug")
        data["slug"] = ensure_unique_slug(data["name"], existing_slugs)
    cat = Category.update(cat_id, data)
    if not cat:
        return jsonify({"error": "Category not found"}), 404
    return jsonify(cat)


@categories_bp.route("/<cat_id>", methods=["DELETE"])
def delete_category(cat_id):
    deleted = Category.delete(cat_id)
    if not deleted:
        return jsonify({"error": "Category not found"}), 404
    AuditLog.log("category", cat_id, "deleted", "Category deleted")
    return jsonify({"deleted": True})


@categories_bp.route("/<cat_id>/blogs", methods=["GET"])
def category_blogs(cat_id):
    blogs = Blog.get_by_category(cat_id)
    return jsonify({"items": blogs, "total": len(blogs)})

