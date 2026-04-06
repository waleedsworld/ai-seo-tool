"""Scheduler Service - scheduled blog publishing."""

from datetime import datetime, timezone
from models.schedule import Schedule
from models.blog import Blog
from services.blog_service import BlogService
from models.audit_log import AuditLog


class SchedulerService:
    """Manages scheduled blog publishing and actions."""

    @staticmethod
    def check_and_execute():
        """Check for pending schedules and execute them. Called periodically."""
        now = datetime.now(timezone.utc).isoformat()
        pending = Schedule.list_all(
            filters={"status": "pending"},
            per_page=9999,
        )

        executed = 0
        for schedule in pending.get("items", []):
            scheduled_at = schedule.get("scheduled_at", "")
            if scheduled_at and scheduled_at <= now:
                try:
                    action = schedule.get("action", "publish")
                    blog_id = schedule.get("blog_id", "")

                    if action == "publish":
                        pub = BlogService.publish_blog(blog_id)
                        if pub and pub.get("blocked"):
                            Schedule.update(schedule["id"], {
                                "status": "failed",
                                "error_message": (pub.get("message") or "dead links")[:500],
                            })
                            continue
                        if not pub:
                            Schedule.update(schedule["id"], {
                                "status": "failed",
                                "error_message": "Blog not found",
                            })
                            continue
                    elif action == "unpublish":
                        BlogService.unpublish_blog(blog_id)
                    elif action == "regenerate":
                        BlogService.regenerate_blog(blog_id)

                    Schedule.update(schedule["id"], {
                        "status": "executed",
                        "executed_at": now,
                    })
                    executed += 1
                    AuditLog.log("schedule", schedule["id"], "executed",
                                 f"Executed scheduled {action} for blog {blog_id}")
                except Exception as e:
                    Schedule.update(schedule["id"], {
                        "status": "failed",
                        "error_message": str(e),
                    })

        return {"checked": len(pending.get("items", [])), "executed": executed}

    @staticmethod
    def create_schedule(blog_id, action, scheduled_at, recurrence="once"):
        """Create a new schedule."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None

        return Schedule.create({
            "blog_id": blog_id,
            "brand_id": blog.get("brand_id", ""),
            "action": action,
            "scheduled_at": scheduled_at,
            "recurrence": recurrence,
            "status": "pending",
        })

    @staticmethod
    def cancel_schedule(schedule_id):
        """Cancel a pending schedule."""
        return Schedule.update(schedule_id, {"status": "cancelled"})

    @staticmethod
    def get_pending():
        """Get all pending schedules."""
        return Schedule.list_all(filters={"status": "pending"}, per_page=9999)

