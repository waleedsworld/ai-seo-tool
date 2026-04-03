import pandas as pd
from models.base_model import BaseModel


class Blog(BaseModel):
    CSV_FILE = "blogs.csv"
    COLUMNS = [
        "id", "title", "slug", "brand_id", "category_id", "location_id",
        "author_id", "campaign_id", "template_id",
        "content_html", "content_markdown", "excerpt",
        "target_keyword", "secondary_keywords", "lsi_keywords",
        "meta_title", "meta_description", "og_title", "og_description", "og_image",
        "canonical_url", "hreflang_en", "hreflang_ar",
        "schema_json", "faq_json",
        "word_count", "reading_time", "seo_score",
        "keyword_density", "readability_score",
        "headings_json",  # JSON list of headings structure
        "internal_links_json", "external_links_json",
        "tags", "featured_image", "image_alt_text",
        "tone", "language", "translated_id",
        "status",  # draft, published, archived, scheduled
        "published_at", "scheduled_at",
        "version", "parent_version_id",
        "views", "clicks", "avg_time_on_page",
        "geo_region", "geo_placename", "geo_position",
        "amp_enabled",
        "created_at", "updated_at",
    ]
    SEARCHABLE = [
        "title", "target_keyword", "excerpt", "meta_title",
        "content_markdown", "tags",
    ]
    SORTABLE = [
        "title", "created_at", "published_at", "seo_score",
        "views", "word_count",
    ]

    @classmethod
    def get_published(cls):
        return cls.get_by_field("status", "published")

    @classmethod
    def get_by_brand(cls, brand_id):
        return cls.get_by_field("brand_id", brand_id)

    @classmethod
    def get_by_category(cls, category_id):
        return cls.get_by_field("category_id", category_id)

    @classmethod
    def get_by_location(cls, location_id):
        return cls.get_by_field("location_id", location_id)

    @classmethod
    def get_by_slug(cls, brand_slug, blog_slug):
        """Find blog by brand_slug + blog_slug combo."""
        from models.brand import Brand
        brands = Brand.get_by_field("slug", brand_slug)
        if not brands:
            return None
        brand_id = brands[0]["id"]
        df = cls._read()
        match = df[(df["brand_id"] == brand_id) & (df["slug"] == blog_slug) & (df["status"] == "published")]
        if match.empty:
            return None
        return match.iloc[0].to_dict()

    @classmethod
    def get_by_campaign(cls, campaign_id):
        return cls.get_by_field("campaign_id", campaign_id)

    @classmethod
    def get_stats(cls):
        """Get blog statistics."""
        df = cls._read()
        return {
            "total": len(df),
            "published": len(df[df["status"] == "published"]),
            "draft": len(df[df["status"] == "draft"]),
            "archived": len(df[df["status"] == "archived"]),
            "scheduled": len(df[df["status"] == "scheduled"]),
            "avg_seo_score": pd.to_numeric(df["seo_score"], errors="coerce").mean() if len(df) > 0 else 0,
            "total_views": int(pd.to_numeric(df["views"], errors="coerce").sum()) if len(df) > 0 else 0,
        }


