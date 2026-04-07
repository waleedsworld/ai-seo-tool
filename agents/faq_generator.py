"""FAQ Generator Agent - generates FAQ sections for blogs."""

from agents.base_agent import BaseAgent


class FAQGeneratorAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert at generating FAQ sections for blog posts.
You create questions that real users would search for, optimized for Google's People Also Ask feature.
You write concise, informative answers that directly address the questions."""

    @classmethod
    def generate_faqs(cls, keyword, location=None, category=None, count=5,
                      existing_content_summary="", custom_prompt=""):
        """Generate FAQ section for a blog post."""
        prompt = f"""Generate {count} FAQ questions and answers for:
Topic/Keyword: {keyword}
{f'Location: {location}, UAE' if location else ''}
{f'Category: {category}' if category else ''}
{f'Blog Context: {existing_content_summary[:500]}' if existing_content_summary else ''}

Requirements:
- Questions should match "People Also Ask" style queries
- Answers should be 2-4 sentences, concise and informative
- Include location-specific questions if location is provided
- Include at least one "How much" and one "Where" question
- Naturally include the target keyword in some answers
{f'{chr(10)}IMPORTANT - Additional user instructions:{chr(10)}{custom_prompt}' if custom_prompt else ''}

Output as JSON:
[{{"question": "...", "answer": "..."}}]"""

        return cls.generate_json(prompt)


