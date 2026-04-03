from models.base_model import BaseModel


class ABTest(BaseModel):
    CSV_FILE = "ab_tests.csv"
    COLUMNS = [
        "id", "name", "blog_id", "brand_id",
        "variant_a_title", "variant_a_meta_desc",
        "variant_b_title", "variant_b_meta_desc",
        "variant_a_views", "variant_a_clicks", "variant_a_ctr",
        "variant_b_views", "variant_b_clicks", "variant_b_ctr",
        "winner",  # a, b, none
        "test_type",  # title, meta, content
        "status",  # running, completed, paused
        "started_at", "ended_at",
        "created_at", "updated_at",
    ]
    SEARCHABLE = ["name", "test_type"]
    SORTABLE = ["name", "created_at", "status"]


