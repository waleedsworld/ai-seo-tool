"""Outline Generator Agent - creates blog post outlines."""

from agents.base_agent import BaseAgent


class OutlineGeneratorAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert content strategist who creates detailed blog outlines.
Your outlines are optimized for SEO with proper heading hierarchy and comprehensive topic coverage.
You ensure each outline covers the topic thoroughly while maintaining reader engagement."""

    @classmethod
    def generate_outline(cls, keyword, location=None, category=None,
                         word_count=1500, tone="professional",
                         competitor_titles=None):
        """Generate a detailed blog outline."""
        prompt = f"""Create a detailed SEO blog outline for:
Target Keyword: {keyword}
{f'Location: {location}, UAE' if location else ''}
{f'Category: {category}' if category else ''}
Target Word Count: {word_count}
Tone: {tone}
{f'Competitor Titles to Beat: {", ".join(competitor_titles[:5])}' if competitor_titles else ''}

Output as JSON:
{{
  "title": "...",
  "meta_title": "...",
  "h1": "...",
  "sections": [
    {{
      "heading": "...",
      "heading_level": "h2",
      "key_points": ["point1", "point2"],
      "target_word_count": 200,
      "keywords_to_include": ["kw1"]
    }}
  ],
  "faq_topics": ["q1", "q2"],
  "cta_suggestion": "...",
  "internal_link_opportunities": ["topic1", "topic2"]
}}"""

        return cls.generate_json(prompt)


