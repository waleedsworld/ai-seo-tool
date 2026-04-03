from models.base_model import BaseModel


class Campaign(BaseModel):
    CSV_FILE = "campaigns.csv"
    COLUMNS = [
        "id", "name", "slug", "brand_id", "template_id",
        "category_ids",  # comma-separated
        "location_ids",  # comma-separated
        "keyword_ids",  # comma-separated
        "target_keywords",  # comma-separated raw keywords
        "tone", "language", "blog_length",
        "total_blogs", "completed_blogs", "failed_blogs",
        "status",  # pending, running, completed, failed, paused
        "started_at", "completed_at",
        "auto_publish",  # true/false — if false, campaign creates drafts for review
        "last_error",  # last generation / fatal error message (truncated)
        "last_error_at",
        "last_heartbeat_at",  # updated while worker runs; stale if too old while status=running
        "created_at", "updated_at",
    ]
    SEARCHABLE = ["name", "target_keywords"]
    SORTABLE = ["name", "created_at", "total_blogs", "status"]


