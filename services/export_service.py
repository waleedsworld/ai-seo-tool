"""Export/Import Service - handles data export and import."""

import json
import csv
import io
from models.blog import Blog
from models.keyword import Keyword
from models.brand import Brand
from models.category import Category
from models.sitemap import SitemapEntry


class ExportService:
    """Handles data export and import operations."""

    @staticmethod
    def export_blogs(format="json", filters=None):
        """Export all blogs."""
        data = Blog.list_all(filters=filters, per_page=99999)
        items = data["items"]

        if format == "csv":
            return ExportService._to_csv(items)
        return items

    @staticmethod
    def export_keywords(format="json"):
        """Export all keywords."""
        data = Keyword.list_all(per_page=99999)
        items = data["items"]
        if format == "csv":
            return ExportService._to_csv(items)
        return items

    @staticmethod
    def export_urls():
        """Export all live blog URLs."""
        entries = SitemapEntry.get_indexed()
        return [{"url": e.get("url", ""), "page_type": e.get("page_type", ""),
                 "blog_id": e.get("blog_id", "")} for e in entries]

    @staticmethod
    def import_blogs(records):
        """Import blogs from list of dicts."""
        return Blog.import_records(records)

    @staticmethod
    def import_keywords(records):
        """Import keywords from list of dicts."""
        return Keyword.import_records(records)

    @staticmethod
    def _to_csv(items):
        """Convert list of dicts to CSV string."""
        if not items:
            return ""
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=items[0].keys())
        writer.writeheader()
        writer.writerows(items)
        return output.getvalue()

