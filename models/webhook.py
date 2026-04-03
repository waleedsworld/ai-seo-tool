from models.base_model import BaseModel


class Webhook(BaseModel):
    CSV_FILE = "webhooks.csv"
    COLUMNS = [
        "id", "url", "events",  # comma-separated: blog.published,blog.generated,campaign.completed
        "secret", "is_active",
        "last_triggered_at", "last_status_code",
        "failure_count",
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["url", "events"]
    SORTABLE = ["created_at"]


