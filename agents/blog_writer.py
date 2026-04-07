"""Blog Writer Agent - generates full blog posts."""

from agents.base_agent import BaseAgent


class BlogWriterAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert SEO blog writer specializing in B2B software and SaaS content.
You write engaging, informative, and SEO-optimized blog posts that rank well on Google.
You naturally incorporate target keywords without keyword stuffing.
You use proper heading hierarchy (H1, H2, H3) and include relevant internal linking opportunities.
You write in a way that appeals to both search engines and human readers — particularly software buyers, developers, and business decision-makers.
Always output blog content in clean HTML format with proper semantic tags."""

    @classmethod
    def write_blog(cls, keyword, location_name=None, emirate=None,
                   brand_name=None, category=None, tone="professional",
                   language="en", word_count=1500, template_structure=None,
                   additional_context=""):
        """Generate a full blog post."""

        location_context = ""
        if location_name:
            location_context = f"""
Industry/Vertical Focus: {location_name}{f', {emirate}' if emirate else ''}
- Tailor the content to this specific software market segment or industry vertical
- Reference relevant use cases, integrations, and workflows for this segment
- Include segment-specific pain points and how the software addresses them"""

        brand_context = ""
        if brand_name:
            brand_context = f"\nBrand: {brand_name} - Subtly reference the brand where appropriate without being overly promotional."

        structure = ""
        if template_structure:
            # Expect a plain-language outline string from template_structure_instruction()
            structure = f"\nFollow this outline and section order closely:\n{template_structure}"

        prompt = f"""Write a comprehensive, SEO-optimized blog post with these specifications:

Target Keyword: {keyword}
Word Count: approximately {word_count} words
Tone: {tone}
Language: {'English' if language == 'en' else language}
{f'Category: {category}' if category else ''}
{brand_context}
{location_context}
{structure}
{f'Additional Context: {additional_context}' if additional_context else ''}

Requirements:
1. Start with a compelling H1 title that includes the target keyword
2. Write a hook introduction (2-3 sentences) that addresses a pain point or business need
3. Use H2 and H3 subheadings to organize content (at least 4-5 H2 sections)
4. Naturally include the target keyword 3-5 times throughout the article
5. Include LSI (Latent Semantic Indexing) keywords related to the topic
6. Add a FAQ section at the end with 4-5 relevant questions and answers
7. Include a compelling meta title (under 60 chars) and meta description (under 160 chars)
8. Write a concise excerpt (2-3 sentences)
9. Suggest 3-5 internal linking anchor texts and topics
10. End with a clear software-focused call-to-action (free trial, demo, pricing, etc.)

Output as clean HTML with proper semantic tags (h1, h2, h3, p, ul, ol, strong, em).
Do NOT include <html>, <head>, or <body> tags - just the article content.

After the HTML content, on a new line, output a JSON block with:
{{
  "meta_title": "...",
  "meta_description": "...",
  "excerpt": "...",
  "suggested_tags": ["tag1", "tag2", ...],
  "secondary_keywords": ["kw1", "kw2", ...],
  "lsi_keywords": ["lsi1", "lsi2", ...],
  "internal_link_suggestions": [{{"anchor": "...", "topic": "..."}}],
  "faq": [{{"question": "...", "answer": "..."}}]
}}"""

        return cls.generate(prompt, max_tokens=8000)

    @classmethod
    def write_from_outline(cls, outline, keyword, location_name=None,
                           tone="professional", language="en"):
        """Write blog content from a pre-generated outline."""
        prompt = f"""Write a full SEO-optimized blog post based on this outline:

{outline}

Target Keyword: {keyword}
{f'Industry/Vertical: {location_name}' if location_name else ''}
Tone: {tone}
Language: {'English' if language == 'en' else language}

Expand each section into detailed, informative content targeting software buyers and decision-makers.
Include the target keyword naturally throughout.
Output as clean HTML with proper semantic tags."""

        return cls.generate(prompt, max_tokens=8000)


