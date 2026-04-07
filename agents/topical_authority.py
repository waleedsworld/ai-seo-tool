"""Topical Authority Agent - builds topical clusters and pillar content strategy."""

from agents.base_agent import BaseAgent


class TopicalAuthorityAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert in topical authority and content clustering for SEO.
You design pillar-cluster content strategies that establish domain authority on specific topics.
You understand how search engines evaluate topical relevance and authority."""

    @classmethod
    def generate_topical_map(cls, main_topic, location=None, existing_blogs=None):
        """Generate a topical authority map."""
        existing = ""
        if existing_blogs:
            existing = "Existing blogs:\n" + "\n".join([
                f"- {b.get('title', '')} (keyword: {b.get('target_keyword', '')})"
                for b in existing_blogs[:20]
            ])

        prompt = f"""Create a topical authority map for:
Main Topic: {main_topic}
{f'Location: {location}, UAE' if location else ''}
{existing}

Output as JSON:
{{
  "pillar_pages": [
    {{
      "title": "...",
      "target_keyword": "...",
      "type": "pillar",
      "word_count": 3000,
      "cluster_articles": [
        {{
          "title": "...",
          "target_keyword": "...",
          "type": "cluster",
          "word_count": 1500,
          "internal_link_to_pillar": "suggested anchor text"
        }}
      ]
    }}
  ],
  "support_articles": [
    {{"title": "...", "target_keyword": "...", "type": "support", "links_to": "pillar keyword"}}
  ],
  "total_articles_needed": N,
  "estimated_time_to_authority": "X months",
  "content_calendar_suggestion": ["week1: article1", "week2: article2"]
}}"""

        return cls.generate_json(prompt)

    @classmethod
    def suggest_next_article(cls, existing_blogs, main_topic):
        """Suggest the next best article to write for topical authority."""
        blog_list = "\n".join([
            f"- {b.get('title', '')} (keyword: {b.get('target_keyword', '')})"
            for b in existing_blogs[:30]
        ])

        prompt = f"""Based on existing content, suggest the next best article to write for topical authority on "{main_topic}":

Existing articles:
{blog_list}

Output as JSON:
{{
  "suggested_title": "...",
  "target_keyword": "...",
  "article_type": "pillar/cluster/support",
  "reason": "...",
  "links_to_existing": [{{"blog_title": "...", "anchor_text": "..."}}],
  "expected_impact": "high/medium/low"
}}"""

        return cls.generate_json(prompt)


