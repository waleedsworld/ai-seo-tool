"""Sitemap Service - generates and manages XML sitemaps."""

from datetime import datetime, timezone
from models.sitemap import SitemapEntry
from models.blog import Blog
from models.brand import Brand
from models.category import Category
from models.location import Location
from config import Config


class SitemapService:
    """Manages sitemap generation and updates."""

    @staticmethod
    def generate_xml():
        """Generate full XML sitemap."""
        entries = SitemapEntry.get_indexed()

        xml_parts = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        ]

        # Add homepage
        xml_parts.append(f"""  <url>
    <loc>{Config.BASE_URL}</loc>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>""")

        for entry in entries:
            if not entry.get("url"):
                continue
            xml_parts.append(f"""  <url>
    <loc>{entry['url']}</loc>
    <lastmod>{entry.get('lastmod', '')}</lastmod>
    <changefreq>{entry.get('changefreq', 'weekly')}</changefreq>
    <priority>{entry.get('priority', '0.8')}</priority>
  </url>""")

        xml_parts.append("</urlset>")
        return "\n".join(xml_parts)

    @staticmethod
    def rebuild_sitemap():
        """Rebuild entire sitemap from published blogs, brands, categories, locations."""
        count = 0

        # Remove non-blog entries to avoid duplicates on rebuild
        SitemapEntry.delete_by_field("page_type", "brand")
        SitemapEntry.delete_by_field("page_type", "category")
        SitemapEntry.delete_by_field("page_type", "location")

        # Add all published blogs (upsert handles duplicates)
        blogs = Blog.get_published()
        for blog in blogs:
            brand = Brand.get_by_id(blog["brand_id"]) if blog.get("brand_id") else None
            brand_slug = brand.get("slug", "blog") if brand else "blog"
            url = f"{Config.BASE_URL}/{brand_slug}/{blog['slug']}"
            SitemapEntry.upsert_for_blog(blog["id"], url, blog.get("brand_id", ""))
            count += 1

        # Add brand pages
        now = datetime.now(timezone.utc).isoformat()
        brands_data = Brand.list_all(per_page=9999)
        for brand in brands_data["items"]:
            if brand.get("slug"):
                SitemapEntry.create({
                    "url": f"{Config.BASE_URL}/{brand['slug']}",
                    "blog_id": "",
                    "brand_id": brand["id"],
                    "page_type": "brand",
                    "changefreq": "weekly",
                    "priority": "0.7",
                    "lastmod": now,
                    "is_indexed": "true",
                })
                count += 1

        # Add category pages
        cats_data = Category.list_all(per_page=9999)
        for cat in cats_data["items"]:
            if cat.get("slug"):
                SitemapEntry.create({
                    "url": f"{Config.BASE_URL}/category/{cat['slug']}",
                    "blog_id": "",
                    "brand_id": "",
                    "page_type": "category",
                    "changefreq": "weekly",
                    "priority": "0.6",
                    "lastmod": now,
                    "is_indexed": "true",
                })
                count += 1

        # Add location pages
        locs_data = Location.list_all(per_page=9999)
        for loc in locs_data["items"]:
            if loc.get("slug"):
                SitemapEntry.create({
                    "url": f"{Config.BASE_URL}/location/{loc['slug']}",
                    "blog_id": "",
                    "brand_id": "",
                    "page_type": "location",
                    "changefreq": "monthly",
                    "priority": "0.5",
                    "lastmod": now,
                    "is_indexed": "true",
                })
                count += 1

        return {"rebuilt": True, "total_entries": count}

    @staticmethod
    def get_stats():
        """Get sitemap statistics."""
        all_entries = SitemapEntry.list_all(per_page=9999)
        entries = all_entries["items"]
        indexed = [e for e in entries if e.get("is_indexed") == "true"]

        type_counts = {}
        for e in indexed:
            pt = e.get("page_type", "unknown")
            type_counts[pt] = type_counts.get(pt, 0) + 1

        return {
            "total_entries": len(entries),
            "indexed_entries": len(indexed),
            "by_type": type_counts,
        }

    @staticmethod
    def get_all_urls():
        """Get all indexed URLs."""
        entries = SitemapEntry.get_indexed()
        return [{"url": e.get("url", ""), "page_type": e.get("page_type", ""),
                 "lastmod": e.get("lastmod", "")} for e in entries]

