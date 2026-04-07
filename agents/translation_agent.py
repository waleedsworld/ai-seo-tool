"""Translation Agent - translates content between English and Arabic."""

from agents.base_agent import BaseAgent


class TranslationAgent(BaseAgent):
    SYSTEM_PROMPT = """You are an expert translator specializing in English-Arabic translation for business content.
You maintain SEO value during translation, keeping keyword intent and structure.
You understand UAE business culture and use appropriate Arabic dialect (Gulf Arabic / Modern Standard Arabic)."""

    @classmethod
    def translate(cls, content_html, source_lang="en", target_lang="ar", custom_prompt=""):
        """Translate blog content while maintaining HTML structure and SEO."""
        lang_names = {"en": "English", "ar": "Arabic"}
        prompt = f"""Translate this blog content from {lang_names.get(source_lang, source_lang)} to {lang_names.get(target_lang, target_lang)}.

Requirements:
- Maintain all HTML tags and structure exactly
- Translate all text content including headings, paragraphs, list items
- Keep proper nouns, brand names, and location names as-is (or transliterate if common)
- Maintain SEO keyword placement in translated versions
- Use Modern Standard Arabic with Gulf Arabic influence
- Keep URLs and code as-is
- If target is Arabic, add dir="rtl" to the outermost container
{f'{chr(10)}IMPORTANT - Additional user instructions:{chr(10)}{custom_prompt}' if custom_prompt else ''}

Content:
{content_html[:6000]}

Output the translated HTML content only."""

        return cls.generate(prompt, max_tokens=8000)

    @classmethod
    def translate_meta(cls, meta_title, meta_description, source_lang="en", target_lang="ar"):
        """Translate meta tags."""
        prompt = f"""Translate these SEO meta tags from {source_lang} to {target_lang}:

Meta Title: {meta_title}
Meta Description: {meta_description}

Output as JSON:
{{"meta_title": "...", "meta_description": "..."}}"""

        return cls.generate_json(prompt)


