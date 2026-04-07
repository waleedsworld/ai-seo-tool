"""Content Rewriter Agent - rewrites/spins content while maintaining SEO."""

from agents.base_agent import BaseAgent


class ContentRewriterAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert content rewriter who can rephrase content while maintaining its SEO value.
You keep the same structure, keywords, and intent while making the content unique.
You improve readability and engagement while preserving keyword placement."""

    @classmethod
    def rewrite(cls, content_html, target_keyword, style="improve", custom_prompt=""):
        """Rewrite content. style: improve, simplify, professional, casual, unique."""
        prompt = f"""Rewrite this blog content with style: {style}
Target Keyword (keep in content): {target_keyword}

Content:
{content_html[:5000]}

Requirements:
- Maintain the same heading structure and keyword placement
- Make the content completely unique while keeping the same information
- {'Improve readability and engagement' if style == 'improve' else ''}
- {'Simplify language for wider audience' if style == 'simplify' else ''}
- {'Make tone more professional and authoritative' if style == 'professional' else ''}
- {'Make tone more casual and conversational' if style == 'casual' else ''}
- Keep all SEO elements intact
{f'{chr(10)}IMPORTANT - Additional user instructions:{chr(10)}{custom_prompt}' if custom_prompt else ''}

Output the rewritten HTML content only."""

        return cls.generate(prompt, max_tokens=8000)


