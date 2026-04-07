"""Headline Generator Agent - creates click-worthy headlines."""

from agents.base_agent import BaseAgent


class HeadlineGeneratorAgent(BaseAgent):
    SYSTEM_PROMPT = """You are a headline writing expert who creates click-worthy, SEO-optimized titles.
You understand what makes people click while maintaining keyword relevance.
You use proven headline formulas: numbers, questions, how-tos, power words."""

    @classmethod
    def generate_headlines(cls, keyword, count=10, location=None, style=None, custom_prompt=""):
        """Generate multiple headline variants."""
        prompt = f"""Generate {count} headline variants for:
Keyword: {keyword}
{f'Location: {location}' if location else ''}
{f'Style preference: {style}' if style else ''}
{f'{chr(10)}IMPORTANT - Additional user instructions:{chr(10)}{custom_prompt}' if custom_prompt else ''}

Include mix of:
- Numbered lists ("7 Best...", "Top 10...")
- How-to ("How to...", "A Complete Guide to...")
- Questions ("What is...", "Why Should You...")
- Power words ("Ultimate", "Essential", "Proven")
- Year-tagged ("{keyword} in 2026")
- Location-specific if location provided

Output as JSON:
[{{"headline": "...", "type": "list/howto/question/power/year", "char_count": N, "keyword_in_title": true}}]"""

        return cls.generate_json(prompt)


