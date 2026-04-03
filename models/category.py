from models.base_model import BaseModel


class Category(BaseModel):
    CSV_FILE = "categories.csv"
    COLUMNS = [
        "id", "name", "slug", "description", "parent_id",
        "seo_title", "meta_description", "og_image",
        "icon", "display_order", "is_featured",
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["name", "description", "seo_title"]
    SORTABLE = ["name", "display_order", "created_at"]

    @classmethod
    def get_tree(cls):
        """Get categories as a tree structure."""
        all_cats = cls._read().to_dict("records")
        root = [c for c in all_cats if not c.get("parent_id")]
        for cat in root:
            cat["children"] = [c for c in all_cats if c.get("parent_id") == cat["id"]]
        return root

    @classmethod
    def get_children(cls, parent_id):
        return cls.get_by_field("parent_id", parent_id)


