from models.base_model import BaseModel


class Redirect(BaseModel):
    CSV_FILE = "redirects.csv"
    COLUMNS = [
        "id", "source_path", "target_path", "redirect_type",  # 301, 302
        "brand_id", "reason",
        "hits", "last_hit_at",
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["source_path", "target_path", "reason"]
    SORTABLE = ["created_at", "hits"]

    @classmethod
    def find_redirect(cls, path):
        """Find redirect for a given path."""
        records = cls.get_by_field("source_path", path)
        active = [r for r in records if r.get("status") != "disabled"]
        return active[0] if active else None


