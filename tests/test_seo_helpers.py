"""Unit tests for SEO scoring helpers."""

from utils.seo_helpers import calculate_seo_score, build_seo_improvements


def test_build_seo_improvements_sparse_blog():
    blog = {
        "title": "",
        "meta_title": "",
        "meta_description": "",
        "content_html": "<p>short</p>",
        "target_keyword": "",
        "slug": "",
        "internal_links_json": "",
        "schema_json": "",
        "faq_json": "",
    }
    result = calculate_seo_score(blog)
    improvements = build_seo_improvements(blog, result, limit=20)
    assert isinstance(improvements, list)
    assert len(improvements) >= 1
    keys = {item["key"] for item in improvements}
    assert "title" in keys or "meta_description" in keys
    for item in improvements:
        assert "lost" in item and item["lost"] > 0
        assert "hint" in item and item["hint"]
        assert "action" in item and item["action"]


def test_build_seo_improvements_sorted_by_lost_desc():
    blog = {
        "title": "x",
        "meta_title": "x",
        "meta_description": "",
        "content_html": "<p>hi</p>",
        "target_keyword": "kw",
        "slug": "post",
    }
    result = calculate_seo_score(blog)
    improvements = build_seo_improvements(blog, result, limit=20)
    losses = [item["lost"] for item in improvements]
    assert losses == sorted(losses, reverse=True)
