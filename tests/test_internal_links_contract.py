"""Regression tests for internal link suggest / auto-link contract (ISS-03)."""

import unittest
from unittest.mock import patch

from routes import internal_links as il
from utils.internal_link_html import insert_internal_links_fallback, links_verified_in_html


class TestBuildLinksToInsert(unittest.TestCase):
    """build_links_to_insert respects selection order and skips invalid rows."""

    def setUp(self):
        self.blog_a = {
            "id": "src-blog",
            "title": "Source",
            "slug": "source",
            "brand_id": "br1",
            "status": "published",
        }
        self.blog_b = {
            "id": "tgt-1",
            "title": "Target One",
            "slug": "target-one",
            "brand_id": "br1",
            "status": "published",
        }
        self.blog_c = {
            "id": "tgt-2",
            "title": "Target Two",
            "slug": "target-two",
            "brand_id": "br1",
            "status": "published",
        }

    def _fake_get_by_id(self, bid):
        m = {"tgt-1": self.blog_b, "tgt-2": self.blog_c, "draft-x": {
            "id": "draft-x",
            "title": "Draft",
            "slug": "draft-slug",
            "brand_id": "br1",
            "status": "draft",
        }}
        return m.get(bid)

    @patch.object(il, "Config")
    @patch.object(il.Blog, "get_by_id")
    def test_selected_subset_order_and_dedupe(self, mock_get, mock_config):
        mock_config.BASE_URL = "http://test.example"
        mock_get.side_effect = self._fake_get_by_id

        with patch.object(il, "_brand_slug_for_blog", return_value="acme"):
            selected = [
                {"target_blog_id": "tgt-2", "anchor_text": "Second anchor"},
                {"target_blog_id": "tgt-1", "anchor_text": "First anchor"},
                {"target_blog_id": "tgt-2", "anchor_text": "Duplicate id"},
            ]
            out = il.build_links_to_insert("src-blog", selected, limit=10)

        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["target_blog_id"], "tgt-2")
        self.assertEqual(out[0]["anchor_text"], "Second anchor")
        self.assertIn("target-two", out[0]["url"])
        self.assertEqual(out[1]["target_blog_id"], "tgt-1")
        self.assertEqual(out[1]["anchor_text"], "First anchor")

    @patch.object(il.Blog, "get_by_id")
    def test_skips_source_and_draft(self, mock_get):
        mock_get.side_effect = self._fake_get_by_id
        with patch.object(il, "_brand_slug_for_blog", return_value="acme"), patch.object(il, "Config") as mock_config:
            mock_config.BASE_URL = "http://test.example"
            selected = [
                {"target_blog_id": "src-blog", "anchor_text": "Self"},
                {"target_blog_id": "draft-x", "anchor_text": "Draft"},
            ]
            out = il.build_links_to_insert("src-blog", selected, limit=10)
        self.assertEqual(out, [])


class TestNormalizeLinkSuggestion(unittest.TestCase):
    @patch.object(il.Blog, "get_by_id")
    @patch.object(il, "_brand_slug_for_blog")
    @patch.object(il, "Config")
    def test_agent_field_names(self, mock_config, mock_brand_slug, mock_get):
        mock_config.BASE_URL = "http://x.test"
        mock_brand_slug.return_value = "brand"
        mock_get.return_value = {
            "id": "kid",
            "title": "Hello",
            "slug": "hello-slug",
            "brand_id": "b",
            "status": "published",
        }
        raw = {"target_blog_id": "kid", "anchor_text": "read more", "relevance": "high"}
        norm = il.normalize_link_suggestion(raw)
        self.assertEqual(norm["anchor_text"], "read more")
        self.assertEqual(norm["target_blog_id"], "kid")
        self.assertEqual(norm["target_title"], "Hello")
        self.assertEqual(norm["url"], "http://x.test/brand/hello-slug")

    @patch.object(il.Blog, "get_by_id")
    def test_legacy_anchor_alias(self, mock_get):
        mock_get.return_value = None
        raw = {"target_blog_id": "missing", "anchor": "legacy anchor"}
        norm = il.normalize_link_suggestion(raw)
        self.assertEqual(norm["anchor_text"], "legacy anchor")


class TestCoerceSuggestionsList(unittest.TestCase):
    def test_list_passthrough(self):
        self.assertEqual(il._coerce_suggestions_list([{"a": 1}]), [{"a": 1}])

    def test_dict_wrappers(self):
        self.assertEqual(
            il._coerce_suggestions_list({"links": [{"x": 1}]}),
            [{"x": 1}],
        )
        self.assertEqual(
            il._coerce_suggestions_list({"suggestions": [{"y": 2}]}),
            [{"y": 2}],
        )


class TestLinksVerifiedInHtml(unittest.TestCase):
    def test_full_url_in_href(self):
        html = '<p><a href="https://ex.com/a/b">x</a></p>'
        links = [{"url": "https://ex.com/a/b", "anchor_text": "x"}]
        self.assertEqual(len(links_verified_in_html(html, links)), 1)

    def test_path_only_href(self):
        html = '<p><a href="/brand/slug">x</a></p>'
        links = [{"url": "http://localhost:8000/brand/slug", "anchor_text": "x"}]
        self.assertEqual(len(links_verified_in_html(html, links)), 1)

    def test_no_href_no_match(self):
        html = "<p>just text https://ex.com no anchor</p>"
        links = [{"url": "https://ex.com", "anchor_text": "x"}]
        self.assertEqual(links_verified_in_html(html, links), [])


class TestInsertInternalLinksFallback(unittest.TestCase):
    def test_inserts_first_anchor(self):
        html = "<p>Read more about software testing best practices here.</p>"
        links = [{"anchor_text": "software testing best practices", "url": "https://ex/u", "target_blog_id": "1"}]
        out, inserted = insert_internal_links_fallback(html, links)
        self.assertIn('href="https://ex/u"', out)
        self.assertIn("<a ", out)
        self.assertEqual(len(inserted), 1)

    def test_skips_when_already_linked(self):
        html = '<p>See <a href="https://ex/u">software testing best practices</a> today.</p>'
        links = [{"anchor_text": "software testing best practices", "url": "https://ex/u", "target_blog_id": "1"}]
        out, inserted = insert_internal_links_fallback(html, links)
        self.assertEqual(inserted, [])
        self.assertEqual(out.count('href="https://ex/u"'), html.count('href="https://ex/u"'))


if __name__ == "__main__":
    unittest.main()
