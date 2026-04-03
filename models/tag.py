from models.base_model import BaseModel


class Tag(BaseModel):
    CSV_FILE = "tags.csv"
    COLUMNS = [
        "id", "name", "slug", "description",
        "tag_type",  # topic, location, service, product
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["name", "description"]
    SORTABLE = ["name", "created_at"]


