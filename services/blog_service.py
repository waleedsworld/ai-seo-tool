"""
Blog Service - Orchestrates multi-agent blog generation pipeline.
This is the core service that ties all agents together to produce
fully SEO-optimized blog posts.
"""

import json
import re
from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from models.blog import Blog
from models.brand import Brand
from models.category import Category
from models.location import Location
from models.keyword import Keyword
from models.author import Author
from models.template import Template
from models.sitemap import SitemapEntry
from models.audit_log import AuditLog

from agents.blog_writer import BlogWriterAgent
from agents.seo_optimizer import SEOOptimizerAgent
from agents.meta_generator import MetaGeneratorAgent
from agents.faq_generator import FAQGeneratorAgent
from agents.outline_generator import OutlineGeneratorAgent
from utils.template_structure import template_structure_instruction


def _apply_template_to_generation(
    template: Optional[dict[str, Any]],
    tone: str,
    language: str,
    word_count: int,
    additional_context: str,
) -> Tuple[str, str, int, str]:
    """
    When a template is selected, apply its defaults and prepend stored
    instructions (description, SEO focus, prompt_template) to additional_context.
    """
    gen_tone = tone
    gen_language = language
    gen_word_count = word_count
    merged = (additional_context or "").strip()

    if not template:
        return gen_tone, gen_language, gen_word_count, merged

    dt = (template.get("default_tone") or "").strip()
    if dt:
        gen_tone = dt
    dlang = (template.get("default_language") or "").strip()
    if dlang:
        gen_language = dlang
    dl = template.get("default_length")
    if dl is not None and str(dl).strip():
        try:
            gen_word_count = int(float(str(dl).strip()))
        except (TypeError, ValueError):
            pass

    extra: list[str] = []
    desc = (template.get("description") or "").strip()
    if desc:
        extra.append(f"Template brief: {desc}")
    sf = (template.get("seo_focus") or "").strip()
    if sf:
        extra.append(f"SEO focus for this content: {sf}")
    pt = (template.get("prompt_template") or "").strip()
    if pt:
        extra.append(f"Additional author instructions from template:\n{pt}")
    if extra:
        prefix = "\n\n".join(extra)
        merged = f"{prefix}\n\n{merged}" if merged else prefix

    return gen_tone, gen_language, gen_word_count, merged
from agents.local_seo_agent import LocalSEOAgent
from agents.schema_generator import SchemaGeneratorAgent
from agents.internal_linker import InternalLinkerAgent
from agents.content_rewriter import ContentRewriterAgent
from agents.translation_agent import TranslationAgent
from agents.image_agent import ImageAgent

from utils.slug import generate_seo_slug, ensure_unique_slug, generate_blog_url
from utils.seo_helpers import calculate_seo_score, calculate_keyword_density, calculate_reading_time, extract_text_from_html
from utils.hosted_link_audit import audit_html_hosted_links
from utils.text_analysis import calculate_readability
from utils.local_seo import (
    generate_geo_meta_tags, generate_nap_html,
    generate_article_schema, generate_faq_schema,
    generate_breadcrumb_schema, generate_local_business_schema,
    generate_hreflang_tags,
)
from config import Config


class BlogService:
    """Orchestrates the full blog generation pipeline."""

    @staticmethod
    def attach_current_seo_score(blog, persist=True):
        """
        Recompute overall SEO score from the full blog row (same rules as GET /blogs/:id/seo-score).
        Returned dict has updated seo_score; if persist, CSV is updated when the stored value differs.
        """
        if not blog or not blog.get("id"):
            return blog
        blog_id = blog["id"]
        try:
            live = int(calculate_seo_score(blog)["score"])
        except Exception:
            return blog
        out = dict(blog)
        out["seo_score"] = str(live)
        if not persist:
            return out
        try:
            prev = (blog.get("seo_score") or "").strip()
            prev_int = int(float(prev)) if prev else None
        except (TypeError, ValueError):
            prev_int = None
        if prev_int is None or prev_int != live:
            try:
                Blog.update(blog_id, {"seo_score": str(live)})
            except Exception:
                pass
        return out

    @staticmethod
    def generate_blog(brand_id, category_id=None, location_id=None,
                      target_keyword="", tone="professional", language="en",
                      word_count=1500, template_id=None, author_id=None,
                      campaign_id=None, additional_context="",
                      auto_publish=False):
        """
        Full agentic blog generation pipeline:
        1. Load context (brand, category, location)
        2. Generate outline
        3. Write full blog
        4. Enhance with local SEO
        5. Generate meta tags
        6. Generate FAQ
        7. Generate schema markup
        8. Calculate SEO score
        9. Save to CSV
        10. Update sitemap
        11. Return blog with URL
        """

        # 1. Load context
        brand = Brand.get_by_id(brand_id) if brand_id else None
        category = Category.get_by_id(category_id) if category_id else None
        location = Location.get_by_id(location_id) if location_id else None
        author = Author.get_by_id(author_id) if author_id else None
        template = Template.get_by_id(template_id) if template_id else None

        gen_tone, gen_language, gen_word_count, merged_context = _apply_template_to_generation(
            template, tone, language, word_count, additional_context
        )

        brand_name = brand.get("name", "") if brand else ""
        category_name = category.get("name", "") if category else ""
        location_name = location.get("name", "") if location else ""
        emirate = location.get("emirate", "") if location else ""
        landmarks = location.get("landmarks", "") if location else ""

        structure_instruction = None
        if template and template.get("structure_json"):
            structure_instruction = template_structure_instruction(template.get("structure_json"))

        # 2. Write full blog via agent
        result = BlogWriterAgent.write_blog(
            keyword=target_keyword,
            location_name=location_name or None,
            emirate=emirate or None,
            brand_name=brand_name or None,
            category=category_name or None,
            tone=gen_tone,
            language=gen_language,
            word_count=gen_word_count,
            template_structure=structure_instruction,
            additional_context=merged_context,
        )

        raw_content = result["content"]

        # Parse out the JSON metadata block if present
        content_html, blog_meta = _parse_blog_output(raw_content)

        # 3. Enhance with local SEO if location exists
        if location:
            try:
                brand_nap = None
                if brand:
                    brand_nap = {
                        "name": brand.get("nap_name") or brand.get("name", ""),
                        "address": brand.get("nap_address") or brand.get("address", ""),
                        "phone": brand.get("nap_phone") or brand.get("phone", ""),
                    }
                local_result = LocalSEOAgent.enhance_for_local(
                    content_html=content_html,
                    location_name=location_name,
                    emirate=emirate,
                    landmarks=landmarks or None,
                    brand_nap=brand_nap,
                )
                content_html = local_result["content"]
            except Exception:
                pass  # Local enhancement is optional

        # 4. Generate meta tags
        meta_data = {}
        try:
            meta_result = MetaGeneratorAgent.generate_meta(
                title=blog_meta.get("meta_title", target_keyword),
                keyword=target_keyword,
                location=location_name or None,
                brand=brand_name or None,
                content_summary=extract_text_from_html(content_html)[:500],
            )
            meta_data = meta_result.get("parsed", {})
        except Exception:
            meta_data = blog_meta  # Fallback to inline meta from blog writer

        # 5. Generate FAQ if not already in content
        faq_data = blog_meta.get("faq", [])
        if not faq_data:
            try:
                faq_result = FAQGeneratorAgent.generate_faqs(
                    keyword=target_keyword,
                    location=location_name or None,
                    category=category_name or None,
                    count=5,
                )
                faq_data = faq_result.get("parsed", [])
                if isinstance(faq_data, dict):
                    faq_data = faq_data.get("faqs", faq_data.get("faq", faq_data.get("questions", [])))
            except Exception:
                faq_data = []

        # 6. Build schema markup
        schemas = []
        try:
            # Article schema
            article_schema = generate_article_schema(
                blog_data={"title": meta_data.get("meta_title", target_keyword),
                           "meta_description": meta_data.get("meta_description", ""),
                           "featured_image": "", "word_count": len(content_html.split())},
                brand_data=brand,
                author_data=author,
            )
            schemas.append(article_schema)

            # FAQ schema
            if faq_data:
                faq_schema = generate_faq_schema(faq_data)
                if faq_schema:
                    schemas.append(faq_schema)

            # Local business schema
            if brand and location:
                local_schema = generate_local_business_schema(brand, location)
                schemas.append(local_schema)

            # Breadcrumb schema
            breadcrumbs = [{"name": "Home", "url": Config.BASE_URL}]
            if brand:
                breadcrumbs.append({"name": brand_name, "url": f"{Config.BASE_URL}/{brand.get('slug', '')}"})
            if category:
                breadcrumbs.append({"name": category_name, "url": f"{Config.BASE_URL}/category/{category.get('slug', '')}"})
            breadcrumbs.append({"name": meta_data.get("meta_title", target_keyword), "url": ""})
            schemas.append(generate_breadcrumb_schema(breadcrumbs))
        except Exception:
            pass

        # 7. Generate slug
        existing_slugs = Blog.get_all_values("slug")
        blog_slug = ensure_unique_slug(
            generate_seo_slug(target_keyword, location_name or None),
            existing_slugs,
        )

        # 8. Calculate SEO score
        plain_text = extract_text_from_html(content_html)
        wc = len(plain_text.split())

        blog_record = {
            "title": meta_data.get("meta_title") or meta_data.get("og_title") or target_keyword,
            "slug": blog_slug,
            "brand_id": brand_id or "",
            "category_id": category_id or "",
            "location_id": location_id or "",
            "author_id": author_id or "",
            "campaign_id": campaign_id or "",
            "template_id": template_id or "",
            "content_html": content_html,
            "content_markdown": "",
            "excerpt": meta_data.get("excerpt", blog_meta.get("excerpt", "")),
            "target_keyword": target_keyword,
            "secondary_keywords": ", ".join(blog_meta.get("secondary_keywords", meta_data.get("secondary_keywords", []))),
            "lsi_keywords": ", ".join(blog_meta.get("lsi_keywords", meta_data.get("lsi_keywords", []))),
            "meta_title": meta_data.get("meta_title", ""),
            "meta_description": meta_data.get("meta_description", ""),
            "og_title": meta_data.get("og_title", meta_data.get("meta_title", "")),
            "og_description": meta_data.get("og_description", meta_data.get("meta_description", "")),
            "og_image": "",
            "canonical_url": "",
            "hreflang_en": "",
            "hreflang_ar": "",
            "schema_json": json.dumps(schemas) if schemas else "",
            "faq_json": json.dumps(faq_data) if faq_data else "",
            "word_count": str(wc),
            "reading_time": str(calculate_reading_time(wc)),
            "seo_score": "0",
            "keyword_density": str(calculate_keyword_density(plain_text, target_keyword)),
            "readability_score": "",
            "headings_json": "",
            "internal_links_json": "",
            "external_links_json": "",
            "tags": ", ".join(blog_meta.get("suggested_tags", [])),
            "featured_image": "",
            "image_alt_text": "",
            "tone": gen_tone,
            "language": gen_language,
            "translated_id": "",
            "status": "published" if auto_publish else "draft",
            "published_at": datetime.now(timezone.utc).isoformat() if auto_publish else "",
            "scheduled_at": "",
            "version": "1",
            "parent_version_id": "",
            "views": "0",
            "clicks": "0",
            "avg_time_on_page": "0",
            "geo_region": location.get("geo_region", "AE") if location else "",
            "geo_placename": location.get("geo_placename", location_name) if location else "",
            "geo_position": f"{location.get('lat', '')};{location.get('lng', '')}" if location and location.get("lat") else "",
            "amp_enabled": "true",
        }

        # Calculate readability (does not depend on canonical URL)
        try:
            readability = calculate_readability(plain_text)
            blog_record["readability_score"] = str(readability.get("flesch_reading_ease", ""))
        except Exception:
            pass

        # Set canonical URL (must exist before SEO score — local_seo / URL breakdown uses it)
        brand_slug = brand.get("slug", "brand") if brand else "blog"
        blog_url = generate_blog_url(Config.BASE_URL, brand_slug, blog_slug)
        blog_record["canonical_url"] = blog_url
        blog_record["hreflang_en"] = blog_url

        # SEO score after URLs, schema, FAQs, geo — matches list view & GET /blogs/:id/seo-score
        seo_result = calculate_seo_score(blog_record)
        blog_record["seo_score"] = str(seo_result["score"])

        # 9. Save to CSV
        saved = Blog.create(blog_record)

        # 10. Update sitemap
        if auto_publish:
            SitemapEntry.upsert_for_blog(saved["id"], blog_url, brand_id or "")

        # 11. Audit log
        AuditLog.log("blog", saved["id"], "created",
                      f"Generated blog: {saved['title']}")

        return {
            "blog": saved,
            "url": blog_url,
            "seo_score": seo_result,
            "provider": result.get("provider", "unknown"),
            "model": result.get("model", "unknown"),
        }

    @staticmethod
    def publish_blog(blog_id, force=False):
        """Publish a blog and update sitemap. Blocks if HTML has dead on-site links unless force=True."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None

        if not force:
            audit = audit_html_hosted_links(
                blog.get("content_html") or "",
                Config.BASE_URL,
                source_blog=blog,
            )
            if not audit.get("ok"):
                return {
                    "blocked": True,
                    "blog_id": blog_id,
                    "message": (
                        "Publish blocked: the article links to URLs that are not served on the public "
                        "blog host (see hosting routes). Fix the links or publish with confirmation."
                    ),
                    "broken_links": audit.get("broken_links") or [],
                    "audit": audit,
                }

        now = datetime.now(timezone.utc).isoformat()
        Blog.update(blog_id, {
            "status": "published",
            "published_at": now,
        })

        # Build URL
        brand = Brand.get_by_id(blog["brand_id"]) if blog.get("brand_id") else None
        brand_slug = brand.get("slug", "blog") if brand else "blog"
        blog_url = generate_blog_url(Config.BASE_URL, brand_slug, blog["slug"])

        Blog.update(blog_id, {"canonical_url": blog_url, "hreflang_en": blog_url})

        # Update sitemap
        SitemapEntry.upsert_for_blog(blog_id, blog_url, blog.get("brand_id", ""))

        AuditLog.log("blog", blog_id, "published", f"Published: {blog['title']}")

        return {"blog_id": blog_id, "url": blog_url, "status": "published"}

    @staticmethod
    def unpublish_blog(blog_id):
        """Unpublish a blog and remove from sitemap."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None

        Blog.update(blog_id, {"status": "draft", "published_at": ""})
        SitemapEntry.remove_for_blog(blog_id)
        AuditLog.log("blog", blog_id, "unpublished", f"Unpublished: {blog['title']}")
        return {"blog_id": blog_id, "status": "draft"}

    @staticmethod
    def regenerate_blog(blog_id):
        """Regenerate content for an existing blog."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None

        # Keep a version reference
        version = int(blog.get("version", "1")) + 1

        result = BlogService.generate_blog(
            brand_id=blog.get("brand_id"),
            category_id=blog.get("category_id"),
            location_id=blog.get("location_id"),
            target_keyword=blog.get("target_keyword", ""),
            tone=blog.get("tone", "professional"),
            language=blog.get("language", "en"),
            word_count=int(blog.get("word_count", 1500)),
            template_id=blog.get("template_id"),
            author_id=blog.get("author_id"),
            campaign_id=blog.get("campaign_id"),
        )

        # Update the version info on the new blog
        if result and result.get("blog"):
            Blog.update(result["blog"]["id"], {
                "version": str(version),
                "parent_version_id": blog_id,
            })

        return result

    @staticmethod
    def optimize_blog(blog_id, custom_prompt="", preview=False):
        """Run SEO optimizer agent on a blog. If preview=True, return result without saving."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None

        seo_score = calculate_seo_score(blog)
        issues = []
        for cat, data in seo_score.get("breakdown", {}).items():
            if data.get("score", 0) < data.get("max", 0) * 0.6:
                issues.append(f"Low {cat} score")

        location = Location.get_by_id(blog["location_id"]) if blog.get("location_id") else None

        try:
            result = SEOOptimizerAgent.optimize(
                content_html=blog.get("content_html", ""),
                target_keyword=blog.get("target_keyword", ""),
                current_score=seo_score["score"],
                location_name=location.get("name") if location else None,
                issues=issues,
                custom_prompt=custom_prompt,
            )

            optimized_html = result["content"]

            if preview:
                return {
                    "preview": True,
                    "blog_id": blog_id,
                    "original_html": blog.get("content_html", ""),
                    "optimized_html": optimized_html,
                    "old_score": seo_score,
                    "provider": result.get("provider", "unknown"),
                }

            plain_text = extract_text_from_html(optimized_html)
            wc = len(plain_text.split())

            Blog.update(blog_id, {
                "content_html": optimized_html,
                "word_count": str(wc),
                "keyword_density": str(calculate_keyword_density(plain_text, blog.get("target_keyword", ""))),
            })

            # Recalculate score
            updated_blog = Blog.get_by_id(blog_id)
            new_score = calculate_seo_score(updated_blog)
            Blog.update(blog_id, {"seo_score": str(new_score["score"])})

            AuditLog.log("blog", blog_id, "optimized",
                         f"SEO optimized: {seo_score['score']} -> {new_score['score']}")

            return {
                "blog_id": blog_id,
                "old_score": seo_score,
                "new_score": new_score,
                "improvement": new_score["score"] - seo_score["score"],
            }
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def add_faqs(blog_id, count=5, custom_prompt="", preview=False):
        """Generate and add FAQ section to a blog. If preview=True, return without saving."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None

        location = Location.get_by_id(blog["location_id"]) if blog.get("location_id") else None
        category = Category.get_by_id(blog["category_id"]) if blog.get("category_id") else None

        try:
            result = FAQGeneratorAgent.generate_faqs(
                keyword=blog.get("target_keyword", ""),
                location=location.get("name") if location else None,
                category=category.get("name") if category else None,
                count=count,
                existing_content_summary=extract_text_from_html(blog.get("content_html", ""))[:500],
                custom_prompt=custom_prompt,
            )

            faqs = result.get("parsed", [])
            if isinstance(faqs, dict):
                faqs = faqs.get("faqs", faqs.get("faq", faqs.get("questions", [])))

            if preview:
                return {"preview": True, "blog_id": blog_id, "faqs": faqs}

            # Update blog
            Blog.update(blog_id, {"faq_json": json.dumps(faqs)})

            # Update schema with FAQ schema
            existing_schemas = []
            if blog.get("schema_json"):
                try:
                    existing_schemas = json.loads(blog["schema_json"])
                except (json.JSONDecodeError, TypeError):
                    pass

            faq_schema = generate_faq_schema(faqs)
            if faq_schema:
                existing_schemas.append(faq_schema)
                Blog.update(blog_id, {"schema_json": json.dumps(existing_schemas)})

            # Recalculate SEO score
            updated = Blog.get_by_id(blog_id)
            new_score = calculate_seo_score(updated)
            Blog.update(blog_id, {"seo_score": str(new_score["score"])})

            return {"blog_id": blog_id, "faqs": faqs, "seo_score": new_score}
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def translate_blog(blog_id, target_lang="ar", custom_prompt="", preview=False):
        """Translate a blog to another language. If preview=True, return without saving."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None

        source_lang = blog.get("language", "en")
        try:
            result = TranslationAgent.translate(
                content_html=blog.get("content_html", ""),
                source_lang=source_lang,
                target_lang=target_lang,
                custom_prompt=custom_prompt,
            )

            meta_result = TranslationAgent.translate_meta(
                meta_title=blog.get("meta_title", ""),
                meta_description=blog.get("meta_description", ""),
                source_lang=source_lang,
                target_lang=target_lang,
            )
            translated_meta = meta_result.get("parsed", {})

            if preview:
                return {
                    "preview": True,
                    "blog_id": blog_id,
                    "original_html": blog.get("content_html", ""),
                    "translated_html": result["content"],
                    "original_meta": {"meta_title": blog.get("meta_title", ""), "meta_description": blog.get("meta_description", "")},
                    "translated_meta": translated_meta,
                    "source_lang": source_lang,
                    "target_lang": target_lang,
                }

            # Create new translated blog
            brand = Brand.get_by_id(blog["brand_id"]) if blog.get("brand_id") else None
            existing_slugs = Blog.get_all_values("slug")
            new_slug = ensure_unique_slug(blog["slug"] + f"-{target_lang}", existing_slugs)

            translated_blog = Blog.create({
                "title": translated_meta.get("meta_title", blog["title"]),
                "slug": new_slug,
                "brand_id": blog.get("brand_id", ""),
                "category_id": blog.get("category_id", ""),
                "location_id": blog.get("location_id", ""),
                "author_id": blog.get("author_id", ""),
                "content_html": result["content"],
                "target_keyword": blog.get("target_keyword", ""),
                "meta_title": translated_meta.get("meta_title", ""),
                "meta_description": translated_meta.get("meta_description", ""),
                "language": target_lang,
                "translated_id": blog_id,
                "status": "draft",
                "tone": blog.get("tone", ""),
                "word_count": str(len(result["content"].split())),
                "version": "1",
                "views": "0",
                "clicks": "0",
                "amp_enabled": "true",
            })

            # Link the two versions
            brand_slug = brand.get("slug", "blog") if brand else "blog"
            translated_url = generate_blog_url(Config.BASE_URL, brand_slug, new_slug)
            original_url = blog.get("canonical_url", "")

            Blog.update(blog_id, {f"hreflang_{target_lang}": translated_url})
            Blog.update(translated_blog["id"], {
                "canonical_url": translated_url,
                "hreflang_en": original_url,
                f"hreflang_{target_lang}": translated_url,
            })

            return {
                "original_id": blog_id,
                "translated_id": translated_blog["id"],
                "translated_url": translated_url,
                "language": target_lang,
            }
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def rewrite_blog(blog_id, style="improve", custom_prompt="", preview=False):
        """Rewrite blog content. If preview=True, return result without saving."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None

        try:
            result = ContentRewriterAgent.rewrite(
                content_html=blog.get("content_html", ""),
                target_keyword=blog.get("target_keyword", ""),
                style=style,
                custom_prompt=custom_prompt,
            )

            if preview:
                return {
                    "preview": True,
                    "blog_id": blog_id,
                    "original_html": blog.get("content_html", ""),
                    "rewritten_html": result["content"],
                    "style": style,
                    "provider": result.get("provider", "unknown"),
                }

            plain_text = extract_text_from_html(result["content"])
            wc = len(plain_text.split())
            version = int(blog.get("version", "1")) + 1

            Blog.update(blog_id, {
                "content_html": result["content"],
                "word_count": str(wc),
                "keyword_density": str(calculate_keyword_density(plain_text, blog.get("target_keyword", ""))),
                "version": str(version),
            })

            updated = Blog.get_by_id(blog_id)
            new_score = calculate_seo_score(updated)
            Blog.update(blog_id, {"seo_score": str(new_score["score"])})

            AuditLog.log("blog", blog_id, "rewritten", f"Rewritten with style: {style}")

            return {"blog_id": blog_id, "style": style, "new_word_count": wc, "seo_score": new_score}
        except Exception as e:
            return {"error": str(e)}


def _parse_blog_output(raw_content):
    """Parse blog writer output into HTML content and JSON metadata."""
    content_html = raw_content
    meta = {}

    # Try to find JSON block at the end
    json_patterns = [
        r'\n\s*```json\s*\n(.*?)\n\s*```',
        r'\n\s*```\s*\n(\{.*?\})\s*\n\s*```',
        r'\n(\{[^{]*?"meta_title".*?\})\s*$',
    ]

    for pattern in json_patterns:
        match = re.search(pattern, raw_content, re.DOTALL)
        if match:
            try:
                meta = json.loads(match.group(1))
                content_html = raw_content[:match.start()].strip()
                break
            except json.JSONDecodeError:
                continue

    return content_html, meta

