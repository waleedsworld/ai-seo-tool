"""Product SEO Agent - specialized in SEO optimization for software and SaaS products."""

from agents.base_agent import BaseAgent


class LocalSEOAgent(BaseAgent):
    SYSTEM_PROMPT = """You are a product SEO expert specializing in software and SaaS markets.
You understand conversion-focused content, product-led growth, feature page optimization,
and how to target buyers at every stage of the software purchase funnel.
You know how to position software products, highlight ROI, and write content that converts."""

    @classmethod
    def enhance_for_local(cls, content_html, location_name, emirate,
                          landmarks=None, brand_nap=None):
        """Enhance content with product/vertical SEO signals."""
        prompt = f"""Enhance this blog content with product SEO signals for the {location_name}{f' ({emirate})' if emirate else ''} market segment:

{f'Key Features/Integrations: {landmarks}' if landmarks else ''}
{f'Brand Info: Name={brand_nap.get("name","")}, Website={brand_nap.get("address","")}, Contact={brand_nap.get("phone","")}' if brand_nap else ''}

Content (first 4000 chars):
{content_html[:4000]}

Enhancements to make:
1. Naturally mention {location_name} use cases 2-3 more times
2. Reference relevant integrations, workflows, or tools common in this segment
3. Add product-specific context (e.g., "teams using {location_name} workflows..." or "designed for {location_name} professionals")
4. If brand info is provided, add a branded CTA footer section
5. Highlight relevant ROI metrics or efficiency gains for this segment
6. Include segment-specific pain points that the software solves

Output the enhanced HTML content only."""

        return cls.generate(prompt, max_tokens=8000)

    @classmethod
    def generate_location_content(cls, keyword, location_name, emirate, landmarks=None):
        """Generate a vertical/segment-specific content section."""
        prompt = f"""Generate a short (150-200 word) industry-specific section for a blog about "{keyword}" targeting {location_name}{f' ({emirate})' if emirate else ''} professionals.

{f'Relevant features/integrations: {landmarks}' if landmarks else ''}

The section should:
- Explain why this software/topic is uniquely valuable for {location_name} teams
- Reference relevant workflows, tools, or integrations in this segment
- Include natural keyword variations relevant to this vertical
- Be written in a helpful, solutions-focused tone

Output as HTML (h3 heading + paragraphs)."""

        return cls.generate(prompt, max_tokens=1000)

    @classmethod
    def audit_local_seo(cls, blog_data, brand_data=None, location_data=None):
        """Audit a blog's product SEO signals."""
        prompt = f"""Audit the product SEO signals for this software/SaaS blog:

Title: {blog_data.get('title', '')}
Keyword: {blog_data.get('target_keyword', '')}
Target Vertical: {location_data.get('name', '') if location_data else 'Not set'}
Software Category: {location_data.get('emirate', '') if location_data else 'Not set'}
Has Schema: {'Yes' if blog_data.get('schema_json') else 'No'}
Has Structured Data: {'Yes' if blog_data.get('geo_region') else 'No'}
Has Hreflang: {'Yes' if blog_data.get('hreflang_en') else 'No'}
Brand CTA Set: {'Yes' if brand_data and brand_data.get('nap_name') else 'No'}

Content Preview:
{blog_data.get('content_html', '')[:1000]}

Provide a product SEO audit as JSON:
{{
  "seo_score": 0-100,
  "issues": ["issue1", "issue2"],
  "recommendations": ["rec1", "rec2"],
  "missing_signals": ["signal1", "signal2"],
  "product_mentions_count": N,
  "has_cta": true/false,
  "has_product_schema": true/false,
  "has_structured_data": true/false,
  "has_buyer_intent_keywords": true/false
}}"""

        return cls.generate_json(prompt)


