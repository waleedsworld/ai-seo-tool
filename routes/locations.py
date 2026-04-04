"""Location/Region CRUD API routes (UAE focused)."""

from flask import Blueprint, request, jsonify
from models.location import Location
from models.blog import Blog
from models.audit_log import AuditLog
from utils.slug import generate_slug, ensure_unique_slug
from utils.uae_data import get_all_locations_flat, get_all_emirates, get_emirate_data

locations_bp = Blueprint("locations", __name__, url_prefix="/api/locations")


@locations_bp.route("", methods=["GET"])
def list_locations():
    filters = {}
    for key in ["emirate", "city", "status"]:
        val = request.args.get(key)
        if val:
            filters[key] = val

    result = Location.list_all(
        filters=filters,
        search=request.args.get("search"),
        sort_by=request.args.get("sort_by", "emirate"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 100)),
    )
    return jsonify(result)


@locations_bp.route("", methods=["POST"])
def create_location():
    data = request.get_json(force=True)
    if not data.get("name"):
        return jsonify({"error": "name is required"}), 400

    existing_slugs = Location.get_all_values("slug")
    data["slug"] = ensure_unique_slug(data["name"], existing_slugs)
    data["status"] = data.get("status", "active")

    loc = Location.create(data)
    AuditLog.log("location", loc["id"], "created", f"Location created: {loc['name']}")
    return jsonify(loc), 201


@locations_bp.route("/seed-uae", methods=["POST"])
def seed_uae():
    """Seed all UAE locations from built-in data."""
    all_locs = get_all_locations_flat()
    existing_slugs = set(Location.get_all_values("slug"))

    for loc in all_locs:
        slug = ensure_unique_slug(loc["name"], existing_slugs)
        loc["slug"] = slug
        loc["status"] = "active"
        existing_slugs.add(slug)

    created = Location.bulk_create(all_locs)
    AuditLog.log("location", "", "seeded", f"Seeded {len(created)} UAE locations")
    return jsonify({"seeded": len(created), "message": "UAE locations seeded successfully"}), 201


@locations_bp.route("/emirates", methods=["GET"])
def list_emirates():
    """List all 7 emirates with location counts."""
    emirates = Location.get_emirates()
    if not emirates:
        # Return from static data if DB empty
        static_emirates = get_all_emirates()
        return jsonify([{"emirate": e, "locations": [], "count": 0} for e in static_emirates])
    return jsonify(emirates)


@locations_bp.route("/uae-data", methods=["GET"])
def get_uae_data():
    """Get raw UAE data (emirates, cities, areas, landmarks)."""
    emirate = request.args.get("emirate")
    if emirate:
        return jsonify(get_emirate_data(emirate))
    from utils.uae_data import UAE_DATA
    return jsonify(UAE_DATA)


@locations_bp.route("/<loc_id>", methods=["GET"])
def get_location(loc_id):
    loc = Location.get_by_id(loc_id)
    if not loc:
        return jsonify({"error": "Location not found"}), 404
    return jsonify(loc)


@locations_bp.route("/<loc_id>", methods=["PUT"])
def update_location(loc_id):
    data = request.get_json(force=True)
    prev = Location.get_by_id(loc_id)
    if not prev:
        return jsonify({"error": "Location not found"}), 404
    if data.get("name"):
        prev_slug = (prev.get("slug") or "").strip()
        existing_slugs = [
            s for s in Location.get_all_values("slug")
            if s and s != prev_slug
        ]
        data["slug"] = ensure_unique_slug(data["name"], existing_slugs)
    loc = Location.update(loc_id, data)
    if not loc:
        return jsonify({"error": "Location not found"}), 404
    AuditLog.log("location", loc_id, "updated", f"Location updated: {loc.get('name', '')}")
    return jsonify(loc)


@locations_bp.route("/<loc_id>", methods=["DELETE"])
def delete_location(loc_id):
    deleted = Location.delete(loc_id)
    if not deleted:
        return jsonify({"error": "Location not found"}), 404
    return jsonify({"deleted": True})


@locations_bp.route("/<loc_id>/blogs", methods=["GET"])
def location_blogs(loc_id):
    blogs = Blog.get_by_location(loc_id)
    return jsonify({"items": blogs, "total": len(blogs)})

