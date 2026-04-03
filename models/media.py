from models.base_model import BaseModel


class Media(BaseModel):
    CSV_FILE = "media.csv"
    COLUMNS = [
        "id", "filename", "url", "alt_text", "caption",
        "mime_type", "file_size", "width", "height",
        "brand_id", "blog_id",
        "seo_title", "description",
        "is_featured", "tags",
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["filename", "alt_text", "caption", "tags"]
    SORTABLE = ["filename", "created_at"]


