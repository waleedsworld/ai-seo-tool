from models.base_model import BaseModel


class Author(BaseModel):
    CSV_FILE = "authors.csv"
    COLUMNS = [
        "id", "name", "slug", "bio", "avatar_url",
        "email", "website", "social_twitter", "social_linkedin",
        "expertise", "brand_id",
        "schema_json",  # Person schema
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["name", "bio", "expertise"]
    SORTABLE = ["name", "created_at"]


