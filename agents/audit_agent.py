"""SEO Audit Agent - comprehensive SEO auditing."""

from agents.base_agent import BaseAgent


class AuditAgent(BaseAgent):
    SYSTEM_PROMPT = """You are a thorough SEO auditor who examines every aspect of on-page SEO.
You provide detailed scores, issues, and actionable fixes.
You check title tags, meta descriptions, headings, content quality, keyword usage,
internal links, schema markup, images, and more."""

    @classmethod
    def full_audit(cls, blog_data, brand_data=None, location_data=None):
        """Perform comprehensive SEO audit."""
        prompt = f"""Perform a comprehensive SEO audit on this blog:

Title: {blog_data.get('title', '')}
Meta Title: {blog_data.get('meta_title', '')}
Meta Description: {blog_data.get('meta_description', '')}
Target Keyword: {blog_data.get('target_keyword', '')}
URL/Slug: {blog_data.get('slug', '')}
Word Count: {blog_data.get('word_count', '')}
Has Schema: {'Yes' if blog_data.get('schema_json') else 'No'}
Has FAQ: {'Yes' if blog_data.get('faq_json') else 'No'}
Has Featured Image: {'Yes' if blog_data.get('featured_image') else 'No'}
Image Alt Text: {blog_data.get('image_alt_text', 'Not set')}
{f'Location: {location_data.get("name", "")}' if location_data else ''}

Content (first 2000 chars):
{blog_data.get('content_html', '')[:2000]}

Provide a detailed audit as JSON:
{{
  "overall_score": 0-100,
  "grade": "A+/A/B/C/D/F",
  "categories": {{
    "title_tag": {{"score": N, "max": 15, "issues": [], "fixes": []}},
    "meta_description": {{"score": N, "max": 10, "issues": [], "fixes": []}},
    "content_quality": {{"score": N, "max": 20, "issues": [], "fixes": []}},
    "keyword_usage": {{"score": N, "max": 15, "issues": [], "fixes": []}},
    "headings": {{"score": N, "max": 10, "issues": [], "fixes": []}},
    "internal_links": {{"score": N, "max": 5, "issues": [], "fixes": []}},
    "schema_markup": {{"score": N, "max": 10, "issues": [], "fixes": []}},
    "images": {{"score": N, "max": 5, "issues": [], "fixes": []}},
    "local_seo": {{"score": N, "max": 10, "issues": [], "fixes": []}}
  }},
  "priority_fixes": ["fix1", "fix2", "fix3"],
  "quick_wins": ["win1", "win2"]
}}"""

        return cls.generate_json(prompt)


