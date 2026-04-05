"""Analytics and traffic tracking API routes."""

from flask import Blueprint, request, jsonify
from services.analytics_service import AnalyticsService

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


# --- Event Tracking ---

@analytics_bp.route("/track", methods=["POST"])
def track_event():
    """Track a single analytics event (pageview, click, scroll, swipe, etc.)."""
    data = request.get_json(force=True)
    if not data.get("event_type"):
        return jsonify({"error": "event_type is required"}), 400

    # Auto-detect some fields from request
    if not data.get("user_agent"):
        data["user_agent"] = request.headers.get("User-Agent", "")
    if not data.get("referrer"):
        data["referrer"] = request.headers.get("Referer", "")

    event = AnalyticsService.track_event(data)
    return jsonify({"tracked": True, "event_id": event.get("id")}), 201


@analytics_bp.route("/track-batch", methods=["POST"])
def track_batch():
    """Track multiple events at once."""
    data = request.get_json(force=True)
    events = data.get("events", [])
    if not events:
        return jsonify({"error": "events array required"}), 400

    ua = request.headers.get("User-Agent", "")
    ref = request.headers.get("Referer", "")
    for e in events:
        if not e.get("user_agent"):
            e["user_agent"] = ua
        if not e.get("referrer"):
            e["referrer"] = ref

    results = AnalyticsService.track_batch(events)
    return jsonify({"tracked": len(results)}), 201


# --- Reporting ---

@analytics_bp.route("/dashboard", methods=["GET"])
def dashboard():
    """Admin dashboard - complete analytics overview."""
    return jsonify(AnalyticsService.get_dashboard())


@analytics_bp.route("/blogs/<blog_id>", methods=["GET"])
def blog_analytics(blog_id):
    """Detailed analytics for a specific blog."""
    return jsonify(AnalyticsService.get_blog_analytics(blog_id))


@analytics_bp.route("/top-blogs", methods=["GET"])
def top_blogs():
    limit = int(request.args.get("limit", 20))
    return jsonify(AnalyticsService.get_top_blogs(limit))


@analytics_bp.route("/top-locations", methods=["GET"])
def top_locations():
    limit = int(request.args.get("limit", 20))
    return jsonify(AnalyticsService.get_top_locations(limit))


@analytics_bp.route("/top-referrers", methods=["GET"])
def top_referrers():
    limit = int(request.args.get("limit", 20))
    return jsonify(AnalyticsService.get_top_referrers(limit))


@analytics_bp.route("/events-by-type", methods=["GET"])
def events_by_type():
    blog_id = request.args.get("blog_id") or None
    return jsonify(AnalyticsService.get_events_by_type(blog_id=blog_id))


@analytics_bp.route("/real-time", methods=["GET"])
def real_time():
    minutes = int(request.args.get("minutes", 5))
    return jsonify(AnalyticsService.get_real_time(minutes))


@analytics_bp.route("/heatmap/<blog_id>", methods=["GET"])
def heatmap(blog_id):
    """Click heatmap data for a blog."""
    return jsonify(AnalyticsService.get_heatmap_data(blog_id))


@analytics_bp.route("/scroll-depth/<blog_id>", methods=["GET"])
def scroll_depth(blog_id):
    """Scroll depth distribution for a blog."""
    return jsonify(AnalyticsService.get_scroll_depth_data(blog_id))

