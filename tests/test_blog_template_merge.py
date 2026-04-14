"""Tests for template defaults merged into blog generation."""

from services.blog_service import _apply_template_to_generation


def test_merge_no_template():
    t, lang, wc, ctx = _apply_template_to_generation(None, "casual", "en", 800, "user note")
    assert t == "casual" and lang == "en" and wc == 800 and ctx == "user note"


def test_merge_template_defaults_and_context():
    tpl = {
        "default_tone": "authoritative",
        "default_language": "ar",
        "default_length": "2200",
        "description": "For clinicians",
        "seo_focus": "service",
        "prompt_template": "Cite guidelines",
    }
    t, lang, wc, ctx = _apply_template_to_generation(tpl, "casual", "en", 800, "user note")
    assert t == "authoritative"
    assert lang == "ar"
    assert wc == 2200
    assert "For clinicians" in ctx
    assert "service" in ctx
    assert "guidelines" in ctx
    assert ctx.endswith("user note")
