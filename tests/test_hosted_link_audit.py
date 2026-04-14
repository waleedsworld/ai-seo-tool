"""ISS-05: in-content links must map to routes served by hosting.py."""

import unittest
from unittest.mock import patch

from utils import hosted_link_audit as hla


class TestNormalizeHref(unittest.TestCase):
    def test_external_skipped(self):
        self.assertIsNone(
            hla._normalize_href_to_path("https://example.com/foo", "http://localhost:8000"),
        )

    def test_relative_path(self):
        self.assertEqual(hla._normalize_href_to_path("/pricing", "http://localhost:8000"), "/pricing")


class TestExtractHrefs(unittest.TestCase):
    def test_basic(self):
        html = '<p><a href="/a">x</a> and <a href=\'/b\'>y</a></p>'
        self.assertEqual(hla.extract_hrefs_from_html(html), ["/a", "/b"])


class TestValidatePublicPath(unittest.TestCase):
    @patch("models.redirect.Redirect.find_redirect", return_value=None)
    @patch("models.brand.Brand.get_by_field", return_value=[])
    def test_unknown_top_level(self, _mock_brand, _mock_redir):
        ok, msg = hla.validate_public_path("/pricing")
        self.assertFalse(ok)
        self.assertIn("not a brand", msg.lower())

    @patch("models.redirect.Redirect.find_redirect", return_value=None)
    @patch("models.blog.Blog.get_by_slug", return_value=None)
    @patch("models.brand.Brand.get_by_field", return_value=[{"id": "b1", "slug": "acme"}])
    def test_unknown_blog_slug(self, _mock_brand, _mock_blog, _mock_redir):
        ok, msg = hla.validate_public_path("/acme/missing-post")
        self.assertFalse(ok)


class TestAuditHtml(unittest.TestCase):
    @patch("utils.hosted_link_audit.validate_public_path")
    def test_collects_same_site_paths(self, mock_val):
        mock_val.return_value = (False, "no route")
        r = hla.audit_html_hosted_links('<a href="/contact">c</a>', "http://localhost:8000")
        self.assertFalse(r["ok"])
        self.assertEqual(len(r["broken_links"]), 1)
        self.assertEqual(r["broken_links"][0]["path"], "/contact")


if __name__ == "__main__":
    unittest.main()
