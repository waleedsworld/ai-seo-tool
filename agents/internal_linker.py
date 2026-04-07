"""Internal Linking Agent - suggests and creates internal links."""

from agents.base_agent import BaseAgent


class InternalLinkerAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert at internal linking strategy for SEO.
You understand how to build topical authority through strategic internal links.
You suggest natural anchor texts and relevant link targets."""

    @classmethod
    def suggest_links(cls, blog_content_summary, blog_keyword, available_blogs):
        """Suggest internal links for a blog post."""
        blog_list = "\n".join([
            f"- ID: {b['id']}, Title: {b.get('title', '')}, Keyword: {b.get('target_keyword', '')}, Slug: {b.get('slug', '')}"
            for b in available_blogs[:30]
        ])

        prompt = f"""Suggest internal links for this blog:
Blog Keyword: {blog_keyword}
Blog Summary: {blog_content_summary[:500]}

Available blogs to link to:
{blog_list}

Suggest relevant internal links as JSON:
[{{
  "target_blog_id": "...",
  "anchor_text": "natural anchor text to use",
  "relevance": "high/medium/low",
  "link_type": "contextual/related/see-also",
  "suggested_placement": "intro/body/conclusion/sidebar"
}}]"""

        return cls.generate_json(prompt)

    @classmethod
    def auto_insert_links(cls, content_html, links_to_insert):
        """Insert internal links into existing content."""
        link_instructions = "\n".join([
            f"- Insert link to {l['url']} with anchor text '{l['anchor_text']}'"
            for l in links_to_insert[:10]
        ])

        prompt = f"""Insert these internal links naturally into the content:

Links to insert:
{link_instructions}

Content:
{content_html[:5000]}

Rules:
- Find natural places in the text to insert each link
- Use the exact anchor text provided
- Don't force links where they don't fit naturally
- Maximum 1 link per paragraph
- Wrap with <a href="url">anchor text</a>

Output the updated HTML content only."""

        return cls.generate(prompt, max_tokens=8000)


