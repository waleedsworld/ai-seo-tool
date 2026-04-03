from models.base_model import BaseModel


class Competitor(BaseModel):
    CSV_FILE = "competitors.csv"
    COLUMNS = [
        "id", "name", "domain", "brand_id",
        "description", "analysis_json",
        "keywords_json", "content_gaps_json",
        "last_analyzed_at",
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["name", "domain"]
    SORTABLE = ["name", "created_at", "last_analyzed_at"]


