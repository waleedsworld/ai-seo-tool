"""Schema Markup Generator Agent - generates structured data."""

from agents.base_agent import BaseAgent


class SchemaGeneratorAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert in Schema.org structured data markup.
You generate valid JSON-LD schemas that help content appear in rich snippets.
You know all relevant schema types: Article, FAQPage, HowTo, LocalBusiness, BreadcrumbList, etc."""

    @classmethod
    def generate_all_schemas(cls, blog_data, brand_data=None, author_data=None, faqs=None):
        """Generate all applicable schemas for a blog post."""
        prompt = f"""Generate all applicable JSON-LD schemas for this blog post:

Title: {blog_data.get('title', '')}
Keyword: {blog_data.get('target_keyword', '')}
Published: {blog_data.get('published_at', '')}
Updated: {blog_data.get('updated_at', '')}
URL: {blog_data.get('canonical_url', '')}
Image: {blog_data.get('featured_image', '')}
Word Count: {blog_data.get('word_count', '')}
{f'Author: {author_data.get("name", "")}' if author_data else ''}
{f'Brand: {brand_data.get("name", "")}' if brand_data else ''}
{f'FAQs: {len(faqs)} questions' if faqs else 'No FAQs'}

Generate as JSON array with all applicable schemas:
- Article schema
- BreadcrumbList schema
{f'- FAQPage schema (include FAQ content)' if faqs else ''}
{f'- LocalBusiness schema' if brand_data else ''}

Output as JSON array of schema objects: [{{...}}, {{...}}]"""

        return cls.generate_json(prompt)


