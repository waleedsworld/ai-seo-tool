from models.base_model import BaseModel


class SitemapEntry(BaseModel):
    CSV_FILE = "sitemap.csv"
    COLUMNS = [
        "id", "url", "blog_id", "brand_id",
        "page_type",  # blog, category, brand, location
        "changefreq",  # always, hourly, daily, weekly, monthly, yearly, never
        "priority",  # 0.0 - 1.0
        "lastmod",
        "is_indexed",  # whether to include in sitemap
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["url", "page_type"]
    SORTABLE = ["created_at", "priority", "lastmod"]

    @classmethod
    def get_indexed(cls):
        """Get all indexed entries for sitemap generation."""
        return cls.get_by_field("is_indexed", "true")

    @classmethod
    def upsert_for_blog(cls, blog_id, url, brand_id=""):
        """Create or update sitemap entry for a blog."""
        existing = cls.get_by_field("blog_id", blog_id)
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        if existing:
            return cls.update(existing[0]["id"], {
                "url": url,
                "lastmod": now,
                "is_indexed": "true",
            })
        else:
            return cls.create({
                "url": url,
                "blog_id": blog_id,
                "brand_id": brand_id,
                "page_type": "blog",
                "changefreq": "weekly",
                "priority": "0.8",
                "lastmod": now,
                "is_indexed": "true",
            })

    @classmethod
    def remove_for_blog(cls, blog_id):
        """Remove sitemap entry when blog is unpublished."""
        existing = cls.get_by_field("blog_id", blog_id)
        for entry in existing:
            cls.update(entry["id"], {"is_indexed": "false"})


