"""SEO Optimizer Agent - optimizes existing content for better SEO."""

from agents.base_agent import BaseAgent


class SEOOptimizerAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert SEO optimizer. You analyze content and improve it for better search engine rankings.
You focus on on-page SEO factors: keyword optimization, heading structure, content quality, internal linking, and readability.
You make minimal but impactful changes to improve SEO without changing the core message."""

    @classmethod
    def optimize(cls, content_html, target_keyword, current_score=None,
                 location_name=None, issues=None, custom_prompt=""):
        """Optimize blog content for better SEO."""
        prompt = f"""Optimize this blog content for SEO:

Target Keyword: {target_keyword}
{f'Industry/Vertical Focus: {location_name}' if location_name else ''}
{f'Current SEO Score: {current_score}/100' if current_score else ''}
{f'Known Issues: {", ".join(issues)}' if issues else ''}

Current Content:
{content_html[:5000]}

Please:
1. Improve keyword placement and density (target 1-2%)
2. Optimize heading hierarchy (H1, H2, H3)
3. Add transition words between sections
4. Improve meta-relevant content in first paragraph
5. Add keyword variations and LSI terms naturally
6. Ensure proper content length and paragraph structure
7. Add relevant internal linking anchor text suggestions
{f'{chr(10)}IMPORTANT - Additional user instructions:{chr(10)}{custom_prompt}' if custom_prompt else ''}

Return the optimized HTML content only."""

        return cls.generate(prompt, max_tokens=8000)

    @classmethod
    def suggest_improvements(cls, content_html, target_keyword, seo_score_breakdown=None):
        """Get AI suggestions for improving SEO."""
        prompt = f"""Analyze this blog content and provide specific SEO improvement suggestions:

Target Keyword: {target_keyword}
{f'Score Breakdown: {seo_score_breakdown}' if seo_score_breakdown else ''}

Content (first 3000 chars):
{content_html[:3000]}

Provide suggestions as JSON:
{{
  "critical": ["suggestion1", ...],
  "important": ["suggestion1", ...],
  "nice_to_have": ["suggestion1", ...],
  "keyword_suggestions": ["kw1", "kw2", ...],
  "heading_suggestions": ["h2 idea 1", "h2 idea 2", ...],
  "estimated_score_improvement": 15
}}"""

        return cls.generate_json(prompt)


