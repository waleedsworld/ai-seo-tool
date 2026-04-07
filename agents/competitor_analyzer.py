"""Competitor Analysis Agent - analyzes competitor content."""

import requests as req
from agents.base_agent import BaseAgent
from config import Config


class CompetitorAnalyzerAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert SEO competitor analyst.
You identify content strategies, keyword gaps, and ranking opportunities.
You provide actionable insights for outranking competitors."""

    @classmethod
    def scrape_to_markdown(cls, url):
        """Scrape a URL to markdown. Tries requests first, then firecrawl."""
        # Try requests + BeautifulSoup first
        try:
            from bs4 import BeautifulSoup
            from markdownify import markdownify
            resp = req.get(url, timeout=15, headers={
                "User-Agent": "Mozilla/5.0 (compatible; SEOBot/1.0)"
            })
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                    tag.decompose()
                md = markdownify(str(soup.body or soup), heading_style="ATX")
                if len(md.strip()) > 100:
                    return {"markdown": md, "method": "requests"}
        except Exception:
            pass

        # Fallback to firecrawl
        if Config.FIRECRAWL_API_KEY:
            try:
                resp = req.post(
                    f"{Config.FIRECRAWL_BASE_URL}/scrape",
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {Config.FIRECRAWL_API_KEY}",
                    },
                    json={"url": url, "formats": ["markdown"]},
                    timeout=30,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    md = data.get("data", {}).get("markdown", "")
                    return {"markdown": md, "method": "firecrawl"}
            except Exception:
                pass

        return {"markdown": "", "method": "failed"}

    @classmethod
    def analyze_competitor(cls, url, our_keyword=None):
        """Analyze a competitor's page content."""
        scraped = cls.scrape_to_markdown(url)
        if not scraped["markdown"]:
            return {"error": "Could not scrape competitor page"}

        prompt = f"""Analyze this competitor content for SEO:

URL: {url}
{f'Our Target Keyword: {our_keyword}' if our_keyword else ''}

Competitor Content:
{scraped['markdown'][:4000]}

Provide analysis as JSON:
{{
  "title": "...",
  "target_keyword_guess": "...",
  "word_count_estimate": N,
  "headings": ["h2_1", "h2_2"],
  "strengths": ["strength1", "strength2"],
  "weaknesses": ["weakness1", "weakness2"],
  "content_gaps_we_can_fill": ["gap1", "gap2"],
  "keywords_used": ["kw1", "kw2"],
  "content_type": "blog/landing/service",
  "has_faq": true/false,
  "has_schema": true/false,
  "estimated_seo_quality": "high/medium/low",
  "outrank_strategy": ["strategy1", "strategy2"]
}}"""

        return cls.generate_json(prompt)

    @classmethod
    def gap_analysis(cls, our_blogs_summary, competitor_content_summary):
        """Find content gaps between us and competitor."""
        prompt = f"""Perform a content gap analysis:

Our Content Topics:
{our_blogs_summary[:2000]}

Competitor Content Topics:
{competitor_content_summary[:2000]}

Output as JSON:
{{
  "gaps": [{{"topic": "...", "priority": "high/medium/low", "keyword_suggestion": "...", "content_type": "blog/guide/comparison"}}],
  "our_unique_advantages": ["adv1"],
  "competitor_unique_content": ["topic1"],
  "recommended_content_plan": [{{"title": "...", "keyword": "...", "priority": N}}]
}}"""

        return cls.generate_json(prompt)


