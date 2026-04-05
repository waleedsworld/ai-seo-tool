"""Schedule management API routes."""

from flask import Blueprint, request, jsonify
from services.scheduler_service import SchedulerService
from models.schedule import Schedule

schedules_bp = Blueprint("schedules", __name__, url_prefix="/api/schedules")


@schedules_bp.route("", methods=["GET"])
def list_schedules():
    result = Schedule.list_all(
        filters={"status": request.args.get("status")} if request.args.get("status") else None,
        sort_by="scheduled_at",
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@schedules_bp.route("", methods=["POST"])
def create_schedule():
    data = request.get_json(force=True)
    if not data.get("blog_id") or not data.get("scheduled_at"):
        return jsonify({"error": "blog_id and scheduled_at are required"}), 400

    schedule = SchedulerService.create_schedule(
        blog_id=data["blog_id"],
        action=data.get("action", "publish"),
        scheduled_at=data["scheduled_at"],
        recurrence=data.get("recurrence", "once"),
    )
    if not schedule:
        return jsonify({"error": "Blog not found"}), 404
    return jsonify(schedule), 201


@schedules_bp.route("/<schedule_id>", methods=["DELETE"])
def cancel_schedule(schedule_id):
    result = SchedulerService.cancel_schedule(schedule_id)
    if not result:
        return jsonify({"error": "Schedule not found"}), 404
    return jsonify({"cancelled": True})


@schedules_bp.route("/pending", methods=["GET"])
def pending_schedules():
    return jsonify(SchedulerService.get_pending())


@schedules_bp.route("/execute-now", methods=["POST"])
def execute_now():
    """Manually trigger scheduled task execution."""
    result = SchedulerService.check_and_execute()
    return jsonify(result)

