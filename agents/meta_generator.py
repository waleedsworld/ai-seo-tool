"""Meta Tag Generator Agent - generates optimized titles, descriptions, OG tags."""

from agents.base_agent import BaseAgent


class MetaGeneratorAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert at writing SEO meta tags that maximize click-through rates in search results.
You craft compelling titles under 60 characters and descriptions under 160 characters.
You include target keywords naturally while making the text appealing to users."""

    @classmethod
    def generate_meta(cls, title, keyword, location=None, brand=None, content_summary="", custom_prompt=""):
        """Generate optimized meta title, description, and OG tags."""
        prompt = f"""Generate SEO-optimized meta tags for:
Blog Title: {title}
Target Keyword: {keyword}
{f'Target Vertical/Industry: {location}' if location else ''}
{f'Brand: {brand}' if brand else ''}
{f'Content Summary: {content_summary[:500]}' if content_summary else ''}
{f'{chr(10)}IMPORTANT - Additional user instructions:{chr(10)}{custom_prompt}' if custom_prompt else ''}

Output as JSON:
{{
  "meta_title": "... (max 60 chars, include keyword)",
  "meta_description": "... (max 160 chars, include keyword, compelling CTA)",
  "og_title": "... (can be slightly longer, more engaging)",
  "og_description": "... (max 200 chars, social-friendly)",
  "title_variants": ["variant1", "variant2", "variant3"]
}}"""

        return cls.generate_json(prompt)

    @classmethod
    def generate_headlines(cls, keyword, count=5, location=None, custom_prompt=""):
        """Generate multiple headline variants for A/B testing."""
        prompt = f"""Generate {count} compelling blog headline variants:
Keyword: {keyword}
{f'Location: {location}' if location else ''}
{f'{chr(10)}IMPORTANT - Additional user instructions:{chr(10)}{custom_prompt}' if custom_prompt else ''}

Each headline should:
- Be under 60 characters
- Include the target keyword
- Use power words to drive clicks
- Be unique in approach (question, how-to, list, statement, comparison)

Output as JSON:
[{{"headline": "...", "type": "question/howto/listicle/statement/comparison", "char_count": N}}]"""

        return cls.generate_json(prompt)


