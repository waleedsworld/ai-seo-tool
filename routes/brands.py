"""Brand CRUD API routes."""

from flask import Blueprint, request, jsonify
from models.brand import Brand
from models.blog import Blog
from models.audit_log import AuditLog
from utils.slug import generate_slug, ensure_unique_slug

brands_bp = Blueprint("brands", __name__, url_prefix="/api/brands")


@brands_bp.route("", methods=["GET"])
def list_brands():
    filters = {}
    for key in ["status", "emirate", "city", "industry"]:
        val = request.args.get(key)
        if val:
            filters[key] = val

    result = Brand.list_all(
        filters=filters,
        search=request.args.get("search"),
        sort_by=request.args.get("sort_by"),
        sort_order=request.args.get("sort_order", "asc"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@brands_bp.route("", methods=["POST"])
def create_brand():
    data = request.get_json(force=True)
    if not data.get("name"):
        return jsonify({"error": "name is required"}), 400

    existing_slugs = Brand.get_all_values("slug")
    data["slug"] = ensure_unique_slug(data["name"], existing_slugs)
    data["status"] = data.get("status", "active")

    brand = Brand.create(data)
    AuditLog.log("brand", brand["id"], "created", f"Brand created: {brand['name']}")
    return jsonify(brand), 201


@brands_bp.route("/<brand_id>", methods=["GET"])
def get_brand(brand_id):
    brand = Brand.get_by_id(brand_id)
    if not brand:
        return jsonify({"error": "Brand not found"}), 404
    return jsonify(brand)


@brands_bp.route("/<brand_id>", methods=["PUT"])
def update_brand(brand_id):
    data = request.get_json(force=True)
    prev = Brand.get_by_id(brand_id)
    if not prev:
        return jsonify({"error": "Brand not found"}), 404
    if data.get("name"):
        prev_slug = (prev.get("slug") or "").strip()
        existing_slugs = [s for s in Brand.get_all_values("slug") if s and s != prev_slug]
        data["slug"] = ensure_unique_slug(data["name"], existing_slugs)
    brand = Brand.update(brand_id, data)
    if not brand:
        return jsonify({"error": "Brand not found"}), 404
    AuditLog.log("brand", brand_id, "updated", f"Brand updated: {brand.get('name', '')}")
    return jsonify(brand)


@brands_bp.route("/<brand_id>", methods=["DELETE"])
def delete_brand(brand_id):
    deleted = Brand.delete(brand_id)
    if not deleted:
        return jsonify({"error": "Brand not found"}), 404
    AuditLog.log("brand", brand_id, "deleted", "Brand deleted")
    return jsonify({"deleted": True})


@brands_bp.route("/<brand_id>/blogs", methods=["GET"])
def brand_blogs(brand_id):
    blogs = Blog.get_by_brand(brand_id)
    return jsonify({"items": blogs, "total": len(blogs)})


@brands_bp.route("/<brand_id>/stats", methods=["GET"])
def brand_stats(brand_id):
    brand = Brand.get_by_id(brand_id)
    if not brand:
        return jsonify({"error": "Brand not found"}), 404
    blogs = Blog.get_by_brand(brand_id)
    published = [b for b in blogs if b.get("status") == "published"]
    total_views = sum(int(b.get("views") or 0) for b in blogs)
    avg_seo = sum(float(b.get("seo_score") or 0) for b in blogs) / max(1, len(blogs))
    return jsonify({
        "brand_id": brand_id,
        "total_blogs": len(blogs),
        "published_blogs": len(published),
        "total_views": total_views,
        "avg_seo_score": round(avg_seo, 1),
    })

