from models.base_model import BaseModel


class InternalLink(BaseModel):
    CSV_FILE = "internal_links.csv"
    COLUMNS = [
        "id", "source_blog_id", "target_blog_id",
        "anchor_text", "link_url",
        "link_type",  # contextual, related, pillar, sidebar, footer
        "is_auto_generated",
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["anchor_text", "link_type"]
    SORTABLE = ["created_at"]

    @classmethod
    def get_links_from(cls, blog_id):
        return cls.get_by_field("source_blog_id", blog_id)

    @classmethod
    def get_links_to(cls, blog_id):
        return cls.get_by_field("target_blog_id", blog_id)

    @classmethod
    def get_orphan_blogs(cls):
        """Find blogs with no incoming internal links."""
        from models.blog import Blog
        df = cls._read()
        linked_ids = set(df["target_blog_id"].unique())
        all_blogs = Blog.get_published()
        orphans = [b for b in all_blogs if b["id"] not in linked_ids]
        return orphans


