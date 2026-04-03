from models.base_model import BaseModel


class Schedule(BaseModel):
    CSV_FILE = "schedules.csv"
    COLUMNS = [
        "id", "blog_id", "brand_id",
        "action",  # publish, unpublish, refresh, regenerate
        "scheduled_at", "executed_at",
        "recurrence",  # once, daily, weekly, monthly
        "status",  # pending, executed, failed, cancelled
        "error_message",
        "created_at", "updated_at",
    ]
    SEARCHABLE = ["action", "status"]
    SORTABLE = ["scheduled_at", "created_at"]


