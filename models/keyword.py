from models.base_model import BaseModel


class Keyword(BaseModel):
    CSV_FILE = "keywords.csv"
    COLUMNS = [
        "id", "keyword", "slug", "brand_id", "category_id", "location_id",
        "search_volume", "difficulty", "cpc",
        "keyword_type",  # primary, secondary, lsi, long_tail, local
        "intent",  # informational, transactional, navigational, commercial
        "parent_keyword_id", "cluster_id",
        "is_local", "local_variant",  # e.g. "keyword + in Dubai"
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["keyword", "local_variant", "keyword_type", "intent"]
    SORTABLE = ["keyword", "search_volume", "difficulty", "created_at"]

    @classmethod
    def get_by_cluster(cls, cluster_id):
        return cls.get_by_field("cluster_id", cluster_id)

    @classmethod
    def get_local_keywords(cls):
        return cls.get_by_field("is_local", "true")


