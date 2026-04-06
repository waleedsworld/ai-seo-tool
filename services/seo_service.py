"""SEO Service - analysis, scoring, and audit orchestration."""

import json
from models.blog import Blog
from models.brand import Brand
from models.location import Location
from models.keyword import Keyword

from agents.audit_agent import AuditAgent
from agents.seo_optimizer import SEOOptimizerAgent
from agents.keyword_researcher import KeywordResearcherAgent
from agents.topical_authority import TopicalAuthorityAgent

from utils.seo_helpers import (
    calculate_seo_score, calculate_keyword_density,
    analyze_headings, detect_keyword_cannibalization,
    find_content_gaps, generate_serp_preview, extract_text_from_html,
    build_seo_improvements,
)
from utils.text_analysis import calculate_readability, analyze_content_quality


class SEOService:
    """SEO analysis and optimization service."""

    @staticmethod
    def audit_blog(blog_id):
        """Full SEO audit for a single blog."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None

        brand = Brand.get_by_id(blog["brand_id"]) if blog.get("brand_id") else None
        location = Location.get_by_id(blog["location_id"]) if blog.get("location_id") else None

        # Calculate programmatic scores
        score = calculate_seo_score(blog)
        heading_analysis = analyze_headings(blog.get("content_html", ""))
        plain_text = extract_text_from_html(blog.get("content_html", ""))
        readability = calculate_readability(plain_text)
        content_quality = analyze_content_quality(plain_text)
        density = calculate_keyword_density(plain_text, blog.get("target_keyword", ""))

        # AI audit
        ai_audit = None
        try:
            result = AuditAgent.full_audit(blog, brand, location)
            ai_audit = result.get("parsed", {})
        except Exception:
            pass

        return {
            "blog_id": blog_id,
            "programmatic_score": score,
            "heading_analysis": heading_analysis,
            "readability": readability,
            "content_quality": content_quality,
            "keyword_density": density,
            "ai_audit": ai_audit,
        }

    @staticmethod
    def audit_all():
        """Audit all published blogs."""
        blogs = Blog.get_published()
        results = []
        for blog in blogs:
            score = calculate_seo_score(blog)
            results.append({
                "blog_id": blog["id"],
                "title": blog.get("title", ""),
                "slug": blog.get("slug", ""),
                "seo_score": score["score"],
                "grade": score["grade"],
                "keyword": blog.get("target_keyword", ""),
            })
        results.sort(key=lambda x: x["seo_score"], reverse=True)
        return results

    @staticmethod
    def get_all_scores():
        """Get SEO scores for all blogs, ranked."""
        data = Blog.list_all(per_page=9999)
        blogs = data["items"]
        scores = []
        for blog in blogs:
            score = calculate_seo_score(blog)
            improvements = build_seo_improvements(blog, score, limit=8)
            scores.append({
                "blog_id": blog["id"],
                "title": blog.get("title", ""),
                "slug": blog.get("slug", ""),
                "status": blog.get("status", ""),
                "seo_score": score["score"],
                "max_score": score["max_score"],
                "grade": score["grade"],
                "target_keyword": blog.get("target_keyword", ""),
                "word_count": blog.get("word_count", "0"),
                "breakdown": score["breakdown"],
                "improvements": improvements,
            })
        scores.sort(key=lambda x: x["seo_score"], reverse=True)
        return scores

    @staticmethod
    def readability_analysis(blog_id):
        """Detailed readability analysis."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None
        plain_text = extract_text_from_html(blog.get("content_html", ""))
        return calculate_readability(plain_text)

    @staticmethod
    def keyword_density_check(blog_id):
        """Check keyword density."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None
        plain_text = extract_text_from_html(blog.get("content_html", ""))
        kw = blog.get("target_keyword", "")
        density = calculate_keyword_density(plain_text, kw)
        return {
            "blog_id": blog_id,
            "keyword": kw,
            "density": density,
            "status": "good" if 1.0 <= density <= 3.0 else "warning" if 0.5 <= density <= 4.0 else "bad",
            "recommendation": "Keyword density is optimal." if 1.0 <= density <= 3.0 else "Consider adjusting keyword usage.",
        }

    @staticmethod
    def heading_analysis(blog_id):
        """Analyze heading structure."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None
        return analyze_headings(blog.get("content_html", ""))

    @staticmethod
    def cannibalization_check(brand_id=None):
        """Check for keyword cannibalization across blogs."""
        if brand_id:
            blogs = Blog.get_by_brand(brand_id)
        else:
            blogs = Blog.list_all(per_page=9999)["items"]
        return detect_keyword_cannibalization(blogs)

    @staticmethod
    def content_gap_analysis(brand_id=None, suggested_keywords=None):
        """Find content gaps."""
        if brand_id:
            blogs = Blog.get_by_brand(brand_id)
        else:
            blogs = Blog.list_all(per_page=9999)["items"]

        existing_kws = [b.get("target_keyword", "") for b in blogs if b.get("target_keyword")]

        if not suggested_keywords:
            # Get from keywords DB
            kw_data = Keyword.list_all(per_page=9999)
            suggested_keywords = [k.get("keyword", "") for k in kw_data["items"]]

        return find_content_gaps(existing_kws, suggested_keywords)

    @staticmethod
    def serp_preview(blog_id):
        """Generate SERP snippet preview."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None
        return generate_serp_preview(
            title=blog.get("meta_title") or blog.get("title", ""),
            url=blog.get("canonical_url", ""),
            description=blog.get("meta_description", ""),
        )

    @staticmethod
    def generate_topical_map(topic, location=None, brand_id=None):
        """Generate topical authority map via AI."""
        existing_blogs = None
        if brand_id:
            existing_blogs = Blog.get_by_brand(brand_id)

        try:
            result = TopicalAuthorityAgent.generate_topical_map(
                main_topic=topic,
                location=location,
                existing_blogs=existing_blogs,
            )
            return result.get("parsed", {})
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def get_seo_suggestions(blog_id):
        """Get AI-powered SEO improvement suggestions."""
        blog = Blog.get_by_id(blog_id)
        if not blog:
            return None

        score = calculate_seo_score(blog)
        try:
            result = SEOOptimizerAgent.suggest_improvements(
                content_html=blog.get("content_html", ""),
                target_keyword=blog.get("target_keyword", ""),
                seo_score_breakdown=json.dumps(score["breakdown"]),
            )
            return result.get("parsed", {})
        except Exception as e:
            return {"error": str(e)}

