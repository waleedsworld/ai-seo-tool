"""
AI SEO Tool API
===============
A comprehensive Flask REST API for AI-powered SEO blog generation,
focused on local SEO for UAE regions.

Run: python app.py
Test providers: python tests/test_providers.py
"""

import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS

from config import Config

# Ensure CSV DB directory exists
os.makedirs(Config.CSV_DB_PATH, exist_ok=True)


def create_app():
    app = Flask(__name__,
                template_folder="templates",
                static_folder="static")
    app.config.from_object(Config)

    # Enable CORS for all routes
    CORS(app, resources={r"/*": {"origins": "*"}})

    # --- Register all blueprints ---

    from routes.brands import brands_bp
    from routes.categories import categories_bp
    from routes.locations import locations_bp
    from routes.blogs import blogs_bp
    from routes.keywords import keywords_bp
    from routes.templates import templates_bp
    from routes.campaigns import campaigns_bp
    from routes.tags import tags_bp
    from routes.authors import authors_bp
    from routes.competitors import competitors_bp
    from routes.seo_tools import seo_tools_bp
    from routes.analytics import analytics_bp
    from routes.internal_links import internal_links_bp
    from routes.schema_markup import schema_markup_bp
    from routes.redirects import redirects_bp
    from routes.schedules import schedules_bp
    from routes.ab_tests import ab_tests_bp
    from routes.webhooks import webhooks_bp
    from routes.export_import import export_import_bp
    from routes.sitemap import sitemap_bp
    from routes.hosting import hosting_bp
    from routes.admin import admin_bp

    app.register_blueprint(brands_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(locations_bp)
    app.register_blueprint(blogs_bp)
    app.register_blueprint(keywords_bp)
    app.register_blueprint(templates_bp)
    app.register_blueprint(campaigns_bp)
    app.register_blueprint(tags_bp)
    app.register_blueprint(authors_bp)
    app.register_blueprint(competitors_bp)
    app.register_blueprint(seo_tools_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(internal_links_bp)
    app.register_blueprint(schema_markup_bp)
    app.register_blueprint(redirects_bp)
    app.register_blueprint(schedules_bp)
    app.register_blueprint(ab_tests_bp)
    app.register_blueprint(webhooks_bp)
    app.register_blueprint(export_import_bp)
    app.register_blueprint(sitemap_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(hosting_bp)  # Must be last (catch-all slug routes)

    # --- Scheduler setup ---
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from services.scheduler_service import SchedulerService

        scheduler = BackgroundScheduler()
        scheduler.add_job(
            func=SchedulerService.check_and_execute,
            trigger="interval",
            minutes=1,
            id="blog_scheduler",
            replace_existing=True,
        )
        scheduler.start()
        app.scheduler = scheduler
    except Exception as e:
        print(f"[WARN] Scheduler not started: {e}")

    # --- Root / health / API index routes ---

    @app.route("/")
    def index():
        return jsonify({
            "app": "AI SEO Tool API",
            "version": "1.0.0",
            "status": "running",
            "docs": f"{Config.BASE_URL}/api",
            "endpoints": _get_endpoint_list(),
        })

    @app.route("/api")
    def api_index():
        return jsonify({
            "message": "AI SEO Tool API",
            "endpoints": _get_full_endpoint_docs(),
        })

    @app.route("/health")
    def health():
        from utils.csv_helpers import get_db_stats
        return jsonify({
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "providers": {
                "kiro": bool(Config.KIRO_API_KEY),
                "groq": bool(Config.GROQ_API_KEY),
                "openrouter": bool(Config.OPENROUTER_API_KEY),
                "openai": bool(Config.OPENAI_API_KEY),
                "firecrawl": bool(Config.FIRECRAWL_API_KEY),
            },
            "db_stats": get_db_stats(),
        })

    @app.route("/api/providers/test", methods=["POST"])
    def test_providers():
        """Quick provider health check."""
        results = {}

        if Config.KIRO_API_KEY:
            try:
                import requests as req
                resp = req.post(
                    f"{Config.KIRO_BASE_URL}/messages",
                    headers={
                        "Content-Type": "application/json",
                        "x-api-key": Config.KIRO_API_KEY,
                        "anthropic-version": "2023-06-01",
                    },
                    json={
                        "model": Config.KIRO_MODEL,
                        "max_tokens": 50,
                        "messages": [{"role": "user", "content": "Say OK"}],
                    },
                    timeout=30,
                )
                results["kiro"] = {"status": "ok" if resp.status_code == 200 else "error",
                                   "code": resp.status_code, "model": Config.KIRO_MODEL}
            except Exception as e:
                results["kiro"] = {"status": "error", "error": str(e)}
        else:
            results["kiro"] = {"status": "not_configured"}

        if Config.OPENAI_API_KEY:
            try:
                import requests as req
                resp = req.post(
                    f"{Config.OPENAI_BASE_URL}/chat/completions",
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {Config.OPENAI_API_KEY}",
                    },
                    json={
                        "model": Config.OPENAI_MODEL,
                        "max_tokens": 50,
                        "messages": [{"role": "user", "content": "Say OK"}],
                    },
                    timeout=30,
                )
                results["openai"] = {"status": "ok" if resp.status_code == 200 else "error",
                                     "code": resp.status_code, "model": Config.OPENAI_MODEL}
            except Exception as e:
                results["openai"] = {"status": "error", "error": str(e)}
        else:
            results["openai"] = {"status": "not_configured"}

        for name, key, base_url, model in [
            ("groq", Config.GROQ_API_KEY, Config.GROQ_BASE_URL, Config.GROQ_MODEL),
            ("openrouter", Config.OPENROUTER_API_KEY, Config.OPENROUTER_BASE_URL, Config.OPENROUTER_MODEL),
        ]:
            if key:
                try:
                    import requests as req
                    resp = req.post(
                        f"{base_url}/chat/completions",
                        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
                        json={"model": model, "max_tokens": 50,
                              "messages": [{"role": "user", "content": "Say OK"}]},
                        timeout=30,
                    )
                    results[name] = {"status": "ok" if resp.status_code == 200 else "error",
                                     "code": resp.status_code, "model": model}
                except Exception as e:
                    results[name] = {"status": "error", "error": str(e)}
            else:
                results[name] = {"status": "not_configured"}

        if Config.FIRECRAWL_API_KEY:
            results["firecrawl"] = {"status": "configured", "base_url": Config.FIRECRAWL_BASE_URL}
        else:
            results["firecrawl"] = {"status": "not_configured"}

        return jsonify(results)

    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Endpoint not found"}), 404
        return jsonify({"error": "Page not found"}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "Internal server error", "details": str(e)}), 500

    return app


def _get_endpoint_list():
    """Get compact endpoint list."""
    return {
        "brands": "/api/brands",
        "categories": "/api/categories",
        "locations": "/api/locations",
        "blogs": "/api/blogs",
        "keywords": "/api/keywords",
        "templates": "/api/templates",
        "campaigns": "/api/campaigns",
        "tags": "/api/tags",
        "authors": "/api/authors",
        "competitors": "/api/competitors",
        "seo_tools": "/api/seo",
        "analytics": "/api/analytics",
        "internal_links": "/api/internal-links",
        "schema_markup": "/api/schema",
        "redirects": "/api/redirects",
        "schedules": "/api/schedules",
        "ab_tests": "/api/ab-tests",
        "webhooks": "/api/webhooks",
        "export": "/api/export",
        "import": "/api/import",
        "sitemap": "/api/sitemap",
        "sitemap_xml": "/sitemap.xml",
        "robots_txt": "/robots.txt",
        "health": "/health",
        "providers_test": "/api/providers/test",
        "db_stats": "/api/db/stats",
        "db_backup": "/api/db/backup",
    }


def _get_full_endpoint_docs():
    """Get detailed endpoint documentation."""
    return [
        # Brands
        {"method": "GET", "path": "/api/brands", "desc": "List all brands (filter, search, paginate)"},
        {"method": "POST", "path": "/api/brands", "desc": "Create a brand"},
        {"method": "GET", "path": "/api/brands/<id>", "desc": "Get brand details"},
        {"method": "PUT", "path": "/api/brands/<id>", "desc": "Update brand"},
        {"method": "DELETE", "path": "/api/brands/<id>", "desc": "Delete brand"},
        {"method": "GET", "path": "/api/brands/<id>/blogs", "desc": "Get all blogs for a brand"},
        {"method": "GET", "path": "/api/brands/<id>/stats", "desc": "Brand analytics summary"},

        # Categories
        {"method": "GET", "path": "/api/categories", "desc": "List categories (add ?tree=true for tree view)"},
        {"method": "POST", "path": "/api/categories", "desc": "Create category"},
        {"method": "POST", "path": "/api/categories/bulk", "desc": "Bulk create categories"},
        {"method": "GET", "path": "/api/categories/<id>", "desc": "Get category with children"},
        {"method": "PUT", "path": "/api/categories/<id>", "desc": "Update category"},
        {"method": "DELETE", "path": "/api/categories/<id>", "desc": "Delete category"},
        {"method": "GET", "path": "/api/categories/<id>/blogs", "desc": "Blogs in category"},

        # Locations
        {"method": "GET", "path": "/api/locations", "desc": "List all locations"},
        {"method": "POST", "path": "/api/locations", "desc": "Add location"},
        {"method": "POST", "path": "/api/locations/seed-uae", "desc": "Auto-seed all UAE emirates/cities/areas"},
        {"method": "GET", "path": "/api/locations/emirates", "desc": "List all 7 emirates with sub-areas"},
        {"method": "GET", "path": "/api/locations/uae-data", "desc": "Get raw UAE data (landmarks, metro, etc.)"},
        {"method": "GET", "path": "/api/locations/<id>", "desc": "Get location"},
        {"method": "PUT", "path": "/api/locations/<id>", "desc": "Update location"},
        {"method": "DELETE", "path": "/api/locations/<id>", "desc": "Delete location"},
        {"method": "GET", "path": "/api/locations/<id>/blogs", "desc": "Blogs for location"},

        # Blogs
        {"method": "GET", "path": "/api/blogs", "desc": "List blogs (filter by brand, category, location, status)"},
        {"method": "GET", "path": "/api/blogs/<id>", "desc": "Get blog with full content"},
        {"method": "PUT", "path": "/api/blogs/<id>", "desc": "Update blog"},
        {"method": "POST", "path": "/api/blogs/<id>/upload-image", "desc": "Upload featured or inline image (multipart file)"},
        {"method": "DELETE", "path": "/api/blogs/<id>", "desc": "Delete blog"},
        {"method": "POST", "path": "/api/blogs/generate", "desc": "Generate single blog via AI"},
        {"method": "POST", "path": "/api/blogs/generate-bulk", "desc": "Bulk generate blogs"},
        {"method": "POST", "path": "/api/blogs/<id>/publish", "desc": "Publish blog"},
        {"method": "POST", "path": "/api/blogs/<id>/unpublish", "desc": "Unpublish blog"},
        {"method": "POST", "path": "/api/blogs/<id>/regenerate", "desc": "Regenerate blog content"},
        {"method": "POST", "path": "/api/blogs/<id>/optimize", "desc": "AI SEO optimization"},
        {"method": "POST", "path": "/api/blogs/<id>/add-faqs", "desc": "Generate FAQ section"},
        {"method": "POST", "path": "/api/blogs/<id>/add-schema", "desc": "Generate JSON-LD schema"},
        {"method": "POST", "path": "/api/blogs/<id>/translate", "desc": "Translate blog (EN/AR)"},
        {"method": "POST", "path": "/api/blogs/<id>/rewrite", "desc": "AI rewrite content"},
        {"method": "POST", "path": "/api/blogs/<id>/duplicate", "desc": "Duplicate blog"},
        {"method": "GET", "path": "/api/blogs/<id>/seo-score", "desc": "Get SEO score breakdown and prioritized improvements"},
        {"method": "GET", "path": "/api/blogs/<id>/hosted-link-audit", "desc": "Audit body links vs public hosting routes"},
        {"method": "GET", "path": "/api/blogs/stats", "desc": "Blog statistics"},

        # Keywords
        {"method": "GET", "path": "/api/keywords", "desc": "List saved keywords"},
        {"method": "POST", "path": "/api/keywords", "desc": "Save keyword"},
        {"method": "DELETE", "path": "/api/keywords/<id>", "desc": "Delete keyword"},
        {"method": "POST", "path": "/api/keywords/research", "desc": "AI keyword research"},
        {"method": "POST", "path": "/api/keywords/suggest", "desc": "Get LSI/related keywords"},
        {"method": "POST", "path": "/api/keywords/long-tail", "desc": "Generate long-tail variants"},
        {"method": "POST", "path": "/api/keywords/cluster", "desc": "Cluster keywords by topic"},
        {"method": "POST", "path": "/api/keywords/local", "desc": "Generate local keyword variants"},
        {"method": "GET", "path": "/api/keywords/gaps", "desc": "Find keyword gaps"},

        # Templates
        {"method": "GET", "path": "/api/templates", "desc": "List templates"},
        {"method": "GET", "path": "/api/templates/presets", "desc": "Template structure presets (metadata)"},
        {"method": "GET", "path": "/api/templates/presets/<id>", "desc": "Single preset outline JSON"},
        {"method": "POST", "path": "/api/templates", "desc": "Create template (validates structure_json)"},
        {"method": "GET", "path": "/api/templates/<id>", "desc": "Get template"},
        {"method": "PUT", "path": "/api/templates/<id>", "desc": "Update template (validates structure_json when sent)"},
        {"method": "DELETE", "path": "/api/templates/<id>", "desc": "Delete template"},

        # Campaigns
        {"method": "GET", "path": "/api/campaigns", "desc": "List campaigns"},
        {"method": "POST", "path": "/api/campaigns", "desc": "Create campaign"},
        {"method": "GET", "path": "/api/campaigns/<id>", "desc": "Get campaign progress"},
        {"method": "POST", "path": "/api/campaigns/<id>/execute", "desc": "Execute campaign"},
        {"method": "DELETE", "path": "/api/campaigns/<id>", "desc": "Delete campaign"},
        {"method": "GET", "path": "/api/campaigns/<id>/blogs", "desc": "Get campaign blogs"},

        # Tags
        {"method": "GET", "path": "/api/tags", "desc": "List tags"},
        {"method": "POST", "path": "/api/tags", "desc": "Create tag"},
        {"method": "GET", "path": "/api/tags/<id>", "desc": "Get tag"},
        {"method": "PUT", "path": "/api/tags/<id>", "desc": "Update tag"},
        {"method": "DELETE", "path": "/api/tags/<id>", "desc": "Delete tag"},
        {"method": "GET", "path": "/api/tags/<id>/blogs", "desc": "Blogs by tag"},
        {"method": "POST", "path": "/api/tags/auto-generate/<blog_id>", "desc": "AI auto-tag blog"},

        # Authors
        {"method": "GET", "path": "/api/authors", "desc": "List authors"},
        {"method": "POST", "path": "/api/authors", "desc": "Create author"},
        {"method": "GET", "path": "/api/authors/<id>", "desc": "Get author"},
        {"method": "PUT", "path": "/api/authors/<id>", "desc": "Update author"},
        {"method": "DELETE", "path": "/api/authors/<id>", "desc": "Delete author"},
        {"method": "POST", "path": "/api/authors/generate-bio", "desc": "AI generate author bio"},

        # Competitors
        {"method": "GET", "path": "/api/competitors", "desc": "List competitors"},
        {"method": "POST", "path": "/api/competitors", "desc": "Add competitor"},
        {"method": "GET", "path": "/api/competitors/<id>", "desc": "Get competitor"},
        {"method": "DELETE", "path": "/api/competitors/<id>", "desc": "Delete competitor"},
        {"method": "POST", "path": "/api/competitors/analyze", "desc": "AI analyze competitor page"},
        {"method": "POST", "path": "/api/competitors/gap-analysis", "desc": "Content gap analysis"},
        {"method": "POST", "path": "/api/competitors/scrape", "desc": "Scrape page to markdown"},

        # SEO Tools
        {"method": "POST", "path": "/api/seo/audit/<blog_id>", "desc": "Full SEO audit"},
        {"method": "POST", "path": "/api/seo/audit-all", "desc": "Audit all published blogs"},
        {"method": "POST", "path": "/api/seo/audit-hosted-links", "desc": "Bulk audit: dead on-site routes in HTML"},
        {"method": "GET", "path": "/api/seo/scores", "desc": "All blog SEO scores ranked (includes breakdown + improvements)"},
        {"method": "POST", "path": "/api/seo/readability/<blog_id>", "desc": "Readability analysis"},
        {"method": "POST", "path": "/api/seo/keyword-density/<blog_id>", "desc": "Keyword density check"},
        {"method": "POST", "path": "/api/seo/heading-analysis/<blog_id>", "desc": "Heading structure analysis"},
        {"method": "POST", "path": "/api/seo/meta-generate", "desc": "Generate meta title/description"},
        {"method": "POST", "path": "/api/seo/headlines", "desc": "Generate headline variants"},
        {"method": "POST", "path": "/api/seo/cannibalization-check", "desc": "Keyword cannibalization detection"},
        {"method": "POST", "path": "/api/seo/content-gap", "desc": "Content gap analysis"},
        {"method": "POST", "path": "/api/seo/topical-map", "desc": "Generate topical authority map"},
        {"method": "GET", "path": "/api/seo/serp-preview/<blog_id>", "desc": "SERP snippet preview"},
        {"method": "GET", "path": "/api/seo/suggestions/<blog_id>", "desc": "AI SEO suggestions"},
        {"method": "POST", "path": "/api/seo/competitor-analysis", "desc": "Competitor content analysis"},

        # Analytics & Traffic
        {"method": "POST", "path": "/api/analytics/track", "desc": "Track event (pageview, click, scroll, swipe, etc.)"},
        {"method": "POST", "path": "/api/analytics/track-batch", "desc": "Track multiple events"},
        {"method": "GET", "path": "/api/analytics/dashboard", "desc": "Admin analytics dashboard (includes swipes, site-wide scroll funnel)"},
        {"method": "GET", "path": "/api/analytics/blogs/<blog_id>", "desc": "Blog-specific analytics"},
        {"method": "GET", "path": "/api/analytics/top-blogs", "desc": "Top blogs by views"},
        {"method": "GET", "path": "/api/analytics/top-locations", "desc": "Top locations"},
        {"method": "GET", "path": "/api/analytics/top-referrers", "desc": "Top referrers"},
        {"method": "GET", "path": "/api/analytics/events-by-type", "desc": "Events breakdown (optional ?blog_id=)"},
        {"method": "GET", "path": "/api/analytics/real-time", "desc": "Real-time analytics"},
        {"method": "GET", "path": "/api/analytics/heatmap/<blog_id>", "desc": "Click scatter data + detail rows (bounds, text, href)"},
        {"method": "GET", "path": "/api/analytics/scroll-depth/<blog_id>", "desc": "Scroll depth data"},

        # Internal Links
        {"method": "GET", "path": "/api/internal-links", "desc": "List all internal link mappings"},
        {"method": "POST", "path": "/api/internal-links/suggest", "desc": "AI suggest internal links"},
        {"method": "POST", "path": "/api/internal-links/auto-link", "desc": "Auto-insert internal links"},
        {"method": "POST", "path": "/api/internal-links/orphan-check", "desc": "Find orphan pages"},

        # Schema Markup
        {"method": "POST", "path": "/api/schema/article/<blog_id>", "desc": "Generate Article schema"},
        {"method": "POST", "path": "/api/schema/faq/<blog_id>", "desc": "Generate FAQ schema"},
        {"method": "POST", "path": "/api/schema/local-business/<brand_id>", "desc": "Generate LocalBusiness schema"},
        {"method": "POST", "path": "/api/schema/breadcrumb/<blog_id>", "desc": "Generate Breadcrumb schema"},
        {"method": "POST", "path": "/api/schema/how-to/<blog_id>", "desc": "Generate HowTo schema"},

        # Redirects
        {"method": "GET", "path": "/api/redirects", "desc": "List redirects"},
        {"method": "POST", "path": "/api/redirects", "desc": "Create redirect"},
        {"method": "GET", "path": "/api/redirects/<id>", "desc": "Get redirect"},
        {"method": "PUT", "path": "/api/redirects/<id>", "desc": "Update redirect"},
        {"method": "DELETE", "path": "/api/redirects/<id>", "desc": "Delete redirect"},

        # Schedules
        {"method": "GET", "path": "/api/schedules", "desc": "List schedules"},
        {"method": "POST", "path": "/api/schedules", "desc": "Schedule blog publish"},
        {"method": "DELETE", "path": "/api/schedules/<id>", "desc": "Cancel schedule"},
        {"method": "GET", "path": "/api/schedules/pending", "desc": "Get pending schedules"},
        {"method": "POST", "path": "/api/schedules/execute-now", "desc": "Manually trigger scheduler"},

        # A/B Tests
        {"method": "GET", "path": "/api/ab-tests", "desc": "List A/B tests"},
        {"method": "POST", "path": "/api/ab-tests", "desc": "Create A/B test"},
        {"method": "GET", "path": "/api/ab-tests/<id>", "desc": "Get test details"},
        {"method": "POST", "path": "/api/ab-tests/<id>/record", "desc": "Record view/click"},
        {"method": "GET", "path": "/api/ab-tests/<id>/results", "desc": "Get test results"},
        {"method": "POST", "path": "/api/ab-tests/<id>/complete", "desc": "Complete test"},

        # Webhooks
        {"method": "GET", "path": "/api/webhooks", "desc": "List webhooks"},
        {"method": "POST", "path": "/api/webhooks", "desc": "Register webhook"},
        {"method": "GET", "path": "/api/webhooks/<id>", "desc": "Get webhook"},
        {"method": "PUT", "path": "/api/webhooks/<id>", "desc": "Update webhook"},
        {"method": "DELETE", "path": "/api/webhooks/<id>", "desc": "Delete webhook"},
        {"method": "POST", "path": "/api/webhooks/test/<id>", "desc": "Test webhook"},

        # Export/Import
        {"method": "GET", "path": "/api/export/blogs", "desc": "Export blogs (JSON or CSV)"},
        {"method": "POST", "path": "/api/import/blogs", "desc": "Import blogs"},
        {"method": "GET", "path": "/api/export/keywords", "desc": "Export keywords"},
        {"method": "POST", "path": "/api/import/keywords", "desc": "Import keywords"},
        {"method": "GET", "path": "/api/export/sitemap-urls", "desc": "Export all live URLs"},

        # Database
        {"method": "POST", "path": "/api/db/backup", "desc": "Backup all CSV files"},
        {"method": "GET", "path": "/api/db/stats", "desc": "Database statistics"},

        # Sitemap
        {"method": "GET", "path": "/sitemap.xml", "desc": "XML sitemap"},
        {"method": "GET", "path": "/robots.txt", "desc": "robots.txt"},
        {"method": "GET", "path": "/api/sitemap", "desc": "List sitemap entries"},
        {"method": "POST", "path": "/api/sitemap/rebuild", "desc": "Rebuild entire sitemap"},
        {"method": "GET", "path": "/api/sitemap/stats", "desc": "Sitemap statistics"},
        {"method": "GET", "path": "/api/sitemap/urls", "desc": "All indexed URLs"},
        {"method": "POST", "path": "/api/sitemap/add", "desc": "Add sitemap entry"},
        {"method": "DELETE", "path": "/api/sitemap/<id>", "desc": "Remove sitemap entry"},

        # Providers
        {"method": "POST", "path": "/api/providers/test", "desc": "Test LLM provider connections"},

        # Hosting
        {"method": "GET", "path": "/<brand_slug>/<blog_slug>", "desc": "View published blog"},
        {"method": "GET", "path": "/<brand_slug>/<blog_slug>/amp", "desc": "AMP version"},
        {"method": "GET", "path": "/<brand_slug>", "desc": "Brand blog index"},
        {"method": "GET", "path": "/category/<category_slug>", "desc": "Category page"},
        {"method": "GET", "path": "/location/<location_slug>", "desc": "Location page"},
    ]


if __name__ == "__main__":
    app = create_app()
    print(f"\n{'='*60}")
    print(f"  AI SEO Tool API")
    print(f"  Running at: http://{Config.HOST}:{Config.PORT}")
    print(f"  API docs:   http://{Config.HOST}:{Config.PORT}/api")
    print(f"  Health:     http://{Config.HOST}:{Config.PORT}/health")
    print(f"{'='*60}\n")
    app.run(
        host=Config.HOST,
        port=Config.PORT,
        debug=Config.DEBUG,
    )
