"""ISS-12: duplicate clears URL-bound SEO; topical-map derives topic from brand when omitted."""

import unittest
from unittest.mock import patch

from app import create_app


class TestIss12DuplicateSeo(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    @patch("routes.blogs.AuditLog")
    @patch("routes.blogs.Blog.create")
    @patch("utils.slug.ensure_unique_slug")
    @patch("routes.blogs.Blog.get_all_values")
    @patch("routes.blogs.Blog.get_by_id")
    def test_duplicate_strips_canonical_and_schema(
        self, mock_get, mock_all_slugs, mock_slug, mock_create, _audit
    ):
        mock_get.return_value = {
            "id": "src-1",
            "slug": "my-post",
            "title": "Hello",
            "canonical_url": "https://example.com/old",
            "hreflang_en": "https://en",
            "hreflang_ar": "https://ar",
            "schema_json": '{"@type":"Article"}',
            "faq_json": "[]",
            "headings_json": "{}",
            "internal_links_json": "[]",
            "external_links_json": "[]",
            "seo_score": "88",
            "featured_image": "/img.jpg",
            "image_alt_text": "alt",
            "og_image": "/og.jpg",
        }
        mock_all_slugs.return_value = []
        mock_slug.return_value = "my-post-copy-uniq"

        def capture_create(data):
            self.assertEqual(data["canonical_url"], "")
            self.assertEqual(data["hreflang_en"], "")
            self.assertEqual(data["hreflang_ar"], "")
            self.assertEqual(data["schema_json"], "")
            self.assertEqual(data["faq_json"], "")
            self.assertEqual(data["headings_json"], "")
            self.assertEqual(data["internal_links_json"], "")
            self.assertEqual(data["external_links_json"], "")
            self.assertEqual(data["seo_score"], "0")
            self.assertEqual(data["featured_image"], "")
            self.assertEqual(data["image_alt_text"], "")
            self.assertEqual(data["og_image"], "")
            return {"id": "new-1", "slug": data["slug"]}

        mock_create.side_effect = capture_create

        rv = self.client.post("/api/blogs/src-1/duplicate")
        self.assertEqual(rv.status_code, 201, rv.get_data(as_text=True))
        mock_create.assert_called_once()


class TestIss12TopicalMap(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    @patch("routes.seo_tools.SEOService.generate_topical_map")
    @patch("routes.seo_tools.Brand.get_by_id")
    def test_brand_id_only_derives_topic(self, mock_brand, mock_gen):
        mock_brand.return_value = {"name": "Acme", "industry": "Plumbing"}
        mock_gen.return_value = {"clusters": []}
        rv = self.client.post("/api/seo/topical-map", json={"brand_id": "b1"})
        self.assertEqual(rv.status_code, 200, rv.get_data(as_text=True))
        mock_gen.assert_called_once()
        topic, location, brand_id = mock_gen.call_args[0]
        self.assertIn("Acme", topic)
        self.assertIn("Plumbing", topic)
        self.assertIsNone(location)
        self.assertEqual(brand_id, "b1")

    def test_no_topic_and_no_usable_brand_returns_400(self):
        rv = self.client.post("/api/seo/topical-map", json={})
        self.assertEqual(rv.status_code, 400)

    @patch("routes.seo_tools.Brand.get_by_id")
    def test_brand_without_name_still_400(self, mock_brand):
        mock_brand.return_value = {"name": "", "industry": ""}
        rv = self.client.post("/api/seo/topical-map", json={"brand_id": "b1"})
        self.assertEqual(rv.status_code, 400)


if __name__ == "__main__":
    unittest.main()
