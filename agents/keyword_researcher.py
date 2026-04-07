"""Keyword Research Agent - AI-powered keyword discovery."""

from agents.base_agent import BaseAgent


class KeywordResearcherAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert SEO keyword researcher specializing in B2B software, SaaS, and technology markets.
You understand software buyer search behavior, product-led growth keywords, and commercial intent signals.
You provide actionable keyword research with realistic search volume estimates tailored to software sales funnels."""

    @classmethod
    def research(cls, topic, location=None, industry=None, count=20):
        """Research keywords for a topic + industry/vertical."""
        prompt = f"""Research SEO keywords for:
Topic: {topic}
{f'Industry/Vertical: {location}' if location else 'Market: B2B Software / SaaS'}
{f'Software Category: {industry}' if industry else ''}

Provide {count} keywords as JSON:
{{
  "primary_keywords": [
    {{"keyword": "...", "search_volume_estimate": "high/medium/low", "difficulty": "easy/medium/hard", "intent": "informational/transactional/navigational/commercial"}}
  ],
  "long_tail_keywords": [
    {{"keyword": "...", "search_volume_estimate": "...", "difficulty": "...", "intent": "..."}}
  ],
  "buyer_intent_keywords": [
    {{"keyword": "...", "search_volume_estimate": "...", "funnel_stage": "awareness/consideration/decision"}}
  ],
  "lsi_keywords": ["kw1", "kw2", ...],
  "question_keywords": ["question1?", "question2?", ...]
}}"""

        return cls.generate_json(prompt)

    @classmethod
    def generate_long_tail(cls, seed_keyword, location=None, count=15):
        """Generate long-tail keyword variations."""
        prompt = f"""Generate {count} long-tail keyword variations for:
Seed Keyword: {seed_keyword}
{f'Industry/Vertical: {location}' if location else ''}

Include:
- Question-based keywords (how, what, why, best, when)
- Industry + keyword combos
- Intent-based variations (buy, try, pricing, free trial, demo, best, top, alternative)
- Comparison keywords (vs, alternative, review, competitor)

Output as JSON array:
[{{"keyword": "...", "type": "question/local/intent/comparison", "estimated_volume": "high/medium/low"}}]"""

        return cls.generate_json(prompt)

    @classmethod
    def cluster_keywords(cls, keywords):
        """Cluster keywords into topical groups."""
        prompt = f"""Cluster these keywords into topical groups:

Keywords: {', '.join(keywords[:50])}

Output as JSON:
{{
  "clusters": [
    {{
      "cluster_name": "...",
      "pillar_keyword": "...",
      "keywords": ["kw1", "kw2", ...],
      "suggested_content_type": "pillar/cluster/support"
    }}
  ]
}}"""

        return cls.generate_json(prompt)

    @classmethod
    def generate_local_variants(cls, keyword, locations):
        """Generate keyword + industry/vertical combinations."""
        prompt = f"""Generate SEO keyword variants by combining:
Keyword: {keyword}
Industries/Verticals: {', '.join(locations[:20])}

For each vertical, create natural keyword variants like:
- "keyword for [industry]"
- "best keyword for [industry]"
- "keyword [industry] software"
- "[industry] keyword solution"

Output as JSON array:
[{{"keyword": "...", "location": "...", "variant_type": "for/best/software/solution"}}]"""

        return cls.generate_json(prompt)


