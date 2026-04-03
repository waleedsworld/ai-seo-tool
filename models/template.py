from models.base_model import BaseModel


class Template(BaseModel):
    CSV_FILE = "templates.csv"
    COLUMNS = [
        "id", "name", "slug", "description",
        "structure_json",  # JSON defining sections like intro, body, conclusion, faq
        "prompt_template",  # The actual prompt template with placeholders
        "default_tone", "default_length", "default_language",
        "category_id", "tags",
        "includes_faq", "includes_schema", "includes_table",
        "includes_images", "includes_cta",
        "seo_focus",  # local, general, product, service
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["name", "description", "seo_focus"]
    SORTABLE = ["name", "created_at"]


