"""Image Agent - generates alt text and captions for images."""

from agents.base_agent import BaseAgent


class ImageAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert at writing SEO-optimized image alt text and captions.
You create descriptive, keyword-rich alt text that improves accessibility and SEO.
You keep alt text concise (under 125 characters) and naturally include target keywords."""

    @classmethod
    def generate_alt_text(cls, keyword, blog_title, image_context="", count=3):
        """Generate alt text options for a blog's featured image."""
        prompt = f"""Generate {count} SEO-optimized alt text options for a blog featured image:

Blog Title: {blog_title}
Target Keyword: {keyword}
{f'Image Context: {image_context}' if image_context else ''}

Requirements:
- Under 125 characters each
- Include target keyword naturally
- Be descriptive and specific
- Improve accessibility

Output as JSON:
[{{"alt_text": "...", "char_count": N}}]"""

        return cls.generate_json(prompt)

    @classmethod
    def generate_image_suggestions(cls, keyword, blog_title):
        """Suggest images that would enhance the blog."""
        prompt = f"""Suggest images for this blog:
Title: {blog_title}
Keyword: {keyword}

Output as JSON:
[{{"description": "what the image should show", "alt_text": "...", "placement": "header/body/infographic", "type": "photo/illustration/chart/infographic"}}]"""

        return cls.generate_json(prompt)


