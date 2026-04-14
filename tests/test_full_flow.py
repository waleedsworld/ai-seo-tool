"""
Full API Flow Test - Tests every endpoint in the system.
Run: python tests/test_full_flow.py
"""

import os
import sys
import json
import time
import requests

BASE = os.getenv("TEST_BASE_URL", "http://localhost:5050")
PASS = 0
FAIL = 0
SKIP = 0
RESULTS = []


def test(name, method, path, json_data=None, expected_status=None, check_fn=None, files=None):
    """Run a single API test. Use files= for multipart POST (e.g. image upload)."""
    global PASS, FAIL, SKIP
    url = f"{BASE}{path}"
    try:
        if method == "GET":
            r = requests.get(url, timeout=30)
        elif method == "POST":
            if files is not None:
                r = requests.post(url, files=files, timeout=60)
            else:
                r = requests.post(url, json=json_data, timeout=60)
        elif method == "PUT":
            r = requests.put(url, json=json_data, timeout=30)
        elif method == "DELETE":
            r = requests.delete(url, timeout=30)
        else:
            SKIP += 1
            return None

        ok = True
        details = ""

        if expected_status and r.status_code != expected_status:
            ok = False
            details = f"Expected {expected_status}, got {r.status_code}"

        if ok and r.status_code < 400:
            try:
                data = r.json()
                if check_fn:
                    check_result = check_fn(data)
                    if check_result is not True:
                        ok = False
                        details = str(check_result)
            except Exception:
                data = r.text[:200]

        if ok and r.status_code < 400:
            PASS += 1
            status = "PASS"
        elif r.status_code < 500:
            if expected_status and r.status_code == expected_status:
                PASS += 1
                status = "PASS"
            else:
                FAIL += 1
                status = "FAIL"
                details = details or f"Status {r.status_code}: {r.text[:100]}"
        else:
            FAIL += 1
            status = "FAIL"
            details = f"Status {r.status_code}: {r.text[:150]}"

        icon = "✓" if status == "PASS" else "✗"
        detail_str = f" -- {details}" if details else ""
        print(f"  {icon} [{method:6}] {name}{detail_str}")
        RESULTS.append({"name": name, "status": status, "method": method, "path": path, "http_status": r.status_code})

        try:
            return r.json()
        except Exception:
            return r.text
    except Exception as e:
        FAIL += 1
        print(f"  ✗ [{method:6}] {name} -- ERROR: {e}")
        RESULTS.append({"name": name, "status": "ERROR", "error": str(e)})
        return None


def main():
    global PASS, FAIL

    print("=" * 70)
    print("  FULL API FLOW TEST")
    print(f"  Base URL: {BASE}")
    print("=" * 70)

    # ====================================================================
    print("\n--- 0. SETUP (Seed UAE Locations) ---")
    # ====================================================================
    test("Seed UAE locations", "POST", "/api/locations/seed-uae",
         check_fn=lambda d: True if d.get("seeded", 0) >= 100 else f"Only seeded {d.get('seeded', 0)}")

    # ====================================================================
    print("\n--- 1. HEALTH & ROOT ---")
    # ====================================================================
    test("Root endpoint", "GET", "/",
         check_fn=lambda d: True if d.get("status") == "running" else "Not running")
    test("Health check", "GET", "/health",
         check_fn=lambda d: True if d.get("status") == "healthy" else "Not healthy")
    test("API index", "GET", "/api",
         check_fn=lambda d: True if d.get("endpoints") else "No endpoints")
    test("Provider test", "POST", "/api/providers/test")
    test("DB stats", "GET", "/api/db/stats")

    # ====================================================================
    print("\n--- 2. BRANDS ---")
    # ====================================================================
    brand1 = test("Create brand 1", "POST", "/api/brands", {
        "name": "Dubai Tech Solutions",
        "description": "Premier technology consulting firm in Dubai",
        "emirate": "Dubai", "city": "Dubai",
        "phone": "+971-4-555-1234",
        "website": "https://dubaitechsolutions.ae",
        "nap_name": "Dubai Tech Solutions",
        "nap_address": "Office 1205, Business Bay, Dubai, UAE",
        "nap_phone": "+971-4-555-1234",
        "industry": "Technology",
        "social_instagram": "https://instagram.com/dubaitech",
        "social_linkedin": "https://linkedin.com/company/dubaitech",
    }, expected_status=201,
       check_fn=lambda d: True if d.get("id") and d.get("slug") == "dubai-tech-solutions" else f"Bad brand: {d.get('slug')}")
    brand1_id = brand1["id"] if brand1 else None

    brand2 = test("Create brand 2", "POST", "/api/brands", {
        "name": "Abu Dhabi Cleaning Co",
        "description": "Professional cleaning services in Abu Dhabi",
        "emirate": "Abu Dhabi", "city": "Abu Dhabi",
        "phone": "+971-2-555-6789",
        "nap_name": "Abu Dhabi Cleaning Co",
        "nap_address": "Al Reem Island, Abu Dhabi, UAE",
        "nap_phone": "+971-2-555-6789",
        "industry": "Cleaning Services",
    }, expected_status=201)
    brand2_id = brand2["id"] if brand2 else None

    test("List brands", "GET", "/api/brands",
         check_fn=lambda d: True if d.get("total", 0) >= 2 else f"Expected >=2, got {d.get('total')}")
    test("Get brand 1", "GET", f"/api/brands/{brand1_id}",
         check_fn=lambda d: True if d.get("name") == "Dubai Tech Solutions" else "Wrong name")
    test("Update brand 1", "PUT", f"/api/brands/{brand1_id}",
         {"tagline": "Innovation meets excellence"})
    test("Brand 1 stats", "GET", f"/api/brands/{brand1_id}/stats",
         check_fn=lambda d: True if "total_blogs" in d else "Missing stats")
    test("Search brands", "GET", "/api/brands?search=dubai",
         check_fn=lambda d: True if d.get("total", 0) >= 1 else "Search failed")

    # ====================================================================
    print("\n--- 3. CATEGORIES ---")
    # ====================================================================
    cat1 = test("Create category 1", "POST", "/api/categories", {
        "name": "Web Development",
        "description": "Web development services and guides",
        "seo_title": "Web Development Services in UAE",
        "meta_description": "Professional web development guides for UAE businesses",
    }, expected_status=201)
    cat1_id = cat1["id"] if cat1 else None

    cat2 = test("Create category 2", "POST", "/api/categories", {
        "name": "Digital Marketing",
        "description": "Digital marketing strategies and tips",
    }, expected_status=201)
    cat2_id = cat2["id"] if cat2 else None

    cat3 = test("Create sub-category", "POST", "/api/categories", {
        "name": "SEO Services",
        "description": "Search engine optimization",
        "parent_id": cat2_id or "",
    }, expected_status=201)
    cat3_id = cat3["id"] if cat3 else None

    test("Bulk create categories", "POST", "/api/categories/bulk", {
        "categories": [
            {"name": "Mobile App Development", "description": "iOS and Android apps"},
            {"name": "Cloud Services", "description": "AWS, Azure, GCP services"},
            {"name": "Cybersecurity", "description": "Security services"},
        ]
    }, expected_status=201,
       check_fn=lambda d: True if d.get("created") == 3 else f"Expected 3, got {d.get('created')}")

    test("List categories", "GET", "/api/categories",
         check_fn=lambda d: True if d.get("total", 0) >= 5 else f"Expected >=5, got {d.get('total')}")
    test("Category tree", "GET", "/api/categories?tree=true",
         check_fn=lambda d: True if isinstance(d, list) else "Not a list")
    test("Get category with children", "GET", f"/api/categories/{cat2_id}",
         check_fn=lambda d: True if "children" in d else "No children field")
    test("Update category", "PUT", f"/api/categories/{cat1_id}",
         {"is_featured": "true"})
    test("Category blogs (empty)", "GET", f"/api/categories/{cat1_id}/blogs",
         check_fn=lambda d: True if d.get("total") == 0 else "Should be 0")

    # ====================================================================
    print("\n--- 4. LOCATIONS ---")
    # ====================================================================
    test("List locations", "GET", "/api/locations?per_page=5",
         check_fn=lambda d: True if d.get("total", 0) >= 100 else f"Expected >=100, got {d.get('total')}")
    test("List emirates", "GET", "/api/locations/emirates",
         check_fn=lambda d: True if len(d) == 7 else f"Expected 7 emirates, got {len(d)}")
    test("Filter by emirate", "GET", "/api/locations?emirate=Dubai&per_page=5",
         check_fn=lambda d: True if d.get("total", 0) >= 50 else f"Expected >=50 Dubai locs, got {d.get('total')}")
    test("Get UAE data", "GET", "/api/locations/uae-data",
         check_fn=lambda d: True if "Dubai" in d and "Abu Dhabi" in d else "Missing emirates")
    test("Get UAE data for Dubai", "GET", "/api/locations/uae-data?emirate=Dubai",
         check_fn=lambda d: True if "areas" in d and "landmarks" in d else "Missing data")

    # Get a location ID for later use
    locs = test("Get Dubai locations", "GET", "/api/locations?emirate=Dubai&per_page=3")
    loc1_id = locs["items"][0]["id"] if locs and locs.get("items") else None

    loc_new = test("Create custom location", "POST", "/api/locations", {
        "name": "Dubai Hills Mall Area",
        "emirate": "Dubai",
        "city": "Dubai",
        "area": "Dubai Hills",
        "landmarks": "Dubai Hills Mall, Dubai Hills Park",
    }, expected_status=201)
    loc_new_id = loc_new["id"] if loc_new else None

    test("Get location", "GET", f"/api/locations/{loc1_id}")
    test("Update location", "PUT", f"/api/locations/{loc_new_id}",
         {"description": "New upscale residential community"})
    test("Location blogs (empty)", "GET", f"/api/locations/{loc1_id}/blogs")

    # ====================================================================
    print("\n--- 5. AUTHORS ---")
    # ====================================================================
    author1 = test("Create author", "POST", "/api/authors", {
        "name": "Ahmed Al Maktoum",
        "bio": "Senior tech writer with 10+ years in UAE digital landscape",
        "expertise": "Technology, Digital Marketing",
        "email": "ahmed@dubaitech.ae",
    }, expected_status=201)
    author1_id = author1["id"] if author1 else None

    test("List authors", "GET", "/api/authors",
         check_fn=lambda d: True if d.get("total", 0) >= 1 else "No authors")
    test("Get author", "GET", f"/api/authors/{author1_id}")
    test("Update author", "PUT", f"/api/authors/{author1_id}",
         {"social_linkedin": "https://linkedin.com/in/ahmed"})

    # ====================================================================
    print("\n--- 6. TAGS ---")
    # ====================================================================
    tag1 = test("Create tag 1", "POST", "/api/tags", {
        "name": "Dubai",
        "tag_type": "location",
    }, expected_status=201)
    tag1_id = tag1["id"] if tag1 else None

    tag2 = test("Create tag 2", "POST", "/api/tags", {
        "name": "Web Design",
        "tag_type": "topic",
    }, expected_status=201)

    test("List tags", "GET", "/api/tags",
         check_fn=lambda d: True if d.get("total", 0) >= 2 else "Missing tags")
    test("Get tag", "GET", f"/api/tags/{tag1_id}")
    test("Update tag", "PUT", f"/api/tags/{tag1_id}", {"description": "Dubai UAE"})
    test("Tag blogs (empty)", "GET", f"/api/tags/{tag1_id}/blogs")

    # ====================================================================
    print("\n--- 7. TEMPLATES ---")
    # ====================================================================
    tpl1 = test("Create template", "POST", "/api/templates", {
        "name": "Local Service Blog",
        "description": "Template for local service-focused blog posts",
        "structure_json": json.dumps({
            "sections": ["introduction", "what_is", "benefits", "how_it_works",
                         "why_choose_us", "areas_we_serve", "faq", "conclusion"]
        }),
        "default_tone": "professional",
        "default_length": "1500",
        "seo_focus": "local",
        "includes_faq": "true",
        "includes_schema": "true",
    }, expected_status=201)
    tpl1_id = tpl1["id"] if tpl1 else None

    test("List templates", "GET", "/api/templates",
         check_fn=lambda d: True if d.get("total", 0) >= 1 else "No templates")
    test("Get template", "GET", f"/api/templates/{tpl1_id}")
    test("Update template", "PUT", f"/api/templates/{tpl1_id}",
         {"includes_cta": "true"})
    if tpl1_id:
        test(
            "Update template rejects bad structure JSON",
            "PUT",
            f"/api/templates/{tpl1_id}",
            {"structure_json": "NOT JSON {{{"},
            expected_status=400,
        )

    # ====================================================================
    print("\n--- 8. KEYWORDS ---")
    # ====================================================================
    kw1 = test("Create keyword", "POST", "/api/keywords", {
        "keyword": "web development dubai",
        "keyword_type": "primary",
        "intent": "commercial",
        "brand_id": brand1_id or "",
        "is_local": "true",
    }, expected_status=201)
    kw1_id = kw1["id"] if kw1 else None

    kw2 = test("Create keyword 2", "POST", "/api/keywords", {
        "keyword": "best cleaning service abu dhabi",
        "keyword_type": "long_tail",
        "intent": "transactional",
        "brand_id": brand2_id or "",
        "is_local": "true",
    }, expected_status=201)

    test("List keywords", "GET", "/api/keywords",
         check_fn=lambda d: True if d.get("total", 0) >= 2 else "Missing keywords")
    test("Filter keywords by type", "GET", "/api/keywords?keyword_type=primary")
    test("Keyword gaps", "GET", "/api/keywords/gaps")

    # ====================================================================
    print("\n--- 9. BLOG GENERATION (Core Flow) ---")
    # ====================================================================
    print("  [Generating blog via LLM - this may take 30-60s...]")
    blog1 = test("Generate blog 1 (auto-publish)", "POST", "/api/blogs/generate", {
        "brand_id": brand1_id,
        "category_id": cat1_id,
        "location_id": loc1_id,
        "target_keyword": "web development services in Dubai",
        "tone": "professional",
        "language": "en",
        "word_count": 800,
        "author_id": author1_id,
        "auto_publish": True,
    }, expected_status=201,
       check_fn=lambda d: True if d.get("url") and d.get("blog") else f"Missing url or blog: {list(d.keys())}")
    blog1_id = blog1["blog"]["id"] if blog1 and blog1.get("blog") else None
    blog1_url = blog1.get("url", "") if blog1 else ""

    if blog1:
        print(f"    Blog URL: {blog1_url}")
        print(f"    SEO Score: {blog1.get('seo_score', {}).get('score', '?')}/{blog1.get('seo_score', {}).get('max_score', '?')}")
        print(f"    Provider: {blog1.get('provider', '?')}, Model: {blog1.get('model', '?')}")

    # Generate a second blog (draft)
    print("  [Generating blog 2...]")
    blog2 = test("Generate blog 2 (draft)", "POST", "/api/blogs/generate", {
        "brand_id": brand1_id,
        "category_id": cat2_id,
        "location_id": loc1_id,
        "target_keyword": "digital marketing agency Dubai",
        "tone": "professional",
        "word_count": 800,
        "auto_publish": False,
    }, expected_status=201)
    blog2_id = blog2["blog"]["id"] if blog2 and blog2.get("blog") else None

    # ====================================================================
    print("\n--- 10. BLOG CRUD ---")
    # ====================================================================
    test("List all blogs", "GET", "/api/blogs",
         check_fn=lambda d: True if d.get("total", 0) >= 1 else f"Expected >=1, got {d.get('total')}")
    test("List published blogs", "GET", "/api/blogs?status=published")
    test("List draft blogs", "GET", "/api/blogs?status=draft")
    test("Filter by brand", "GET", f"/api/blogs?brand_id={brand1_id}")
    test("Search blogs", "GET", "/api/blogs?search=dubai")

    if blog1_id:
        test("Get blog 1 full", "GET", f"/api/blogs/{blog1_id}",
             check_fn=lambda d: True if d.get("content_html") and d.get("meta_title") else "Missing content")
        test("Blog 1 SEO score", "GET", f"/api/blogs/{blog1_id}/seo-score",
             check_fn=lambda d: True if "score" in d and "breakdown" in d and "improvements" in d else "Missing score data")

    test("Blog stats", "GET", "/api/blogs/stats",
         check_fn=lambda d: True if "total" in d and "published" in d else "Missing stats")

    if blog2_id:
        test("Update blog", "PUT", f"/api/blogs/{blog2_id}",
             {"tags": "digital marketing, Dubai, SEO"})
        test("Publish blog 2", "POST", f"/api/blogs/{blog2_id}/publish",
             check_fn=lambda d: True if d.get("status") == "published" and d.get("url") else "Not published")
        test("Duplicate blog", "POST", f"/api/blogs/{blog2_id}/duplicate",
             expected_status=201,
             check_fn=lambda d: True if "copy" in d.get("slug", "").lower() or d.get("status") == "draft" else "Not duplicated")

    # ====================================================================
    print("\n--- 11. BLOG OPERATIONS ---")
    # ====================================================================
    if blog1_id:
        import io

        _png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06"
            b"\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4"
            b"\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        test(
            "Blog image upload",
            "POST",
            f"/api/blogs/{blog1_id}/upload-image",
            None,
            201,
            check_fn=lambda d: True if d.get("url") and "/static/uploads/blog/" in d["url"] else "bad upload response",
            files={"file": ("pixel.png", io.BytesIO(_png), "image/png")},
        )
        test("Add FAQs to blog 1", "POST", f"/api/blogs/{blog1_id}/add-faqs", {"count": 3})
        test("Add schema to blog 1", "POST", f"/api/blogs/{blog1_id}/add-schema")

    if blog2_id:
        test("Unpublish blog 2", "POST", f"/api/blogs/{blog2_id}/unpublish",
             check_fn=lambda d: True if d.get("status") == "draft" else "Not unpublished")
        test("Re-publish blog 2", "POST", f"/api/blogs/{blog2_id}/publish")

    # ====================================================================
    print("\n--- 12. SEO TOOLS ---")
    # ====================================================================
    if blog1_id:
        test("SEO audit blog 1", "POST", f"/api/seo/audit/{blog1_id}")
        test("Readability analysis", "POST", f"/api/seo/readability/{blog1_id}")
        test("Keyword density check", "POST", f"/api/seo/keyword-density/{blog1_id}",
             check_fn=lambda d: True if "density" in d else "Missing density")
        test("Heading analysis", "POST", f"/api/seo/heading-analysis/{blog1_id}")
        test("SERP preview", "GET", f"/api/seo/serp-preview/{blog1_id}",
             check_fn=lambda d: True if "title" in d and "url" in d else "Missing SERP data")

    test("SEO audit all", "POST", "/api/seo/audit-all")
    test("All SEO scores", "GET", "/api/seo/scores")
    test("Cannibalization check", "POST", "/api/seo/cannibalization-check", {"brand_id": brand1_id})
    test("Content gap analysis", "POST", "/api/seo/content-gap", {
        "brand_id": brand1_id,
        "suggested_keywords": ["react development dubai", "nodejs development", "ecommerce website uae"],
    })
    test("Generate meta tags", "POST", "/api/seo/meta-generate", {
        "keyword": "web development Dubai",
        "title": "Best Web Development in Dubai",
        "location": "Dubai",
        "brand": "Dubai Tech Solutions",
    })

    # ====================================================================
    print("\n--- 13. SCHEMA MARKUP ---")
    # ====================================================================
    if blog1_id:
        test("Article schema", "POST", f"/api/schema/article/{blog1_id}")
        test("Breadcrumb schema", "POST", f"/api/schema/breadcrumb/{blog1_id}")
    if brand1_id:
        test("LocalBusiness schema", "POST", f"/api/schema/local-business/{brand1_id}", {
            "location_id": loc1_id,
        })
    if blog1_id:
        test("FAQ schema", "POST", f"/api/schema/faq/{blog1_id}")

    # ====================================================================
    print("\n--- 14. INTERNAL LINKS ---")
    # ====================================================================
    test("List internal links", "GET", "/api/internal-links")
    test("Orphan check", "POST", "/api/internal-links/orphan-check")
    if blog1_id:
        test("Suggest internal links", "POST", "/api/internal-links/suggest", {
            "blog_id": blog1_id,
        })

    # ====================================================================
    print("\n--- 15. ANALYTICS & TRAFFIC ---")
    # ====================================================================
    # Track various events
    test("Track pageview", "POST", "/api/analytics/track", {
        "event_type": "pageview",
        "blog_id": blog1_id or "",
        "page_url": blog1_url or "/test-page",
        "session_id": "sess_test_001",
        "device_type": "desktop",
        "browser": "Chrome",
        "os": "Windows",
        "country": "AE",
        "city": "Dubai",
        "referrer": "https://google.com",
    }, expected_status=201)

    test("Track click", "POST", "/api/analytics/track", {
        "event_type": "click",
        "blog_id": blog1_id or "",
        "page_url": blog1_url or "/test-page",
        "session_id": "sess_test_001",
        "click_element": "a.cta-button",
        "click_x": "450",
        "click_y": "320",
        "device_type": "desktop",
    }, expected_status=201)

    test("Track scroll", "POST", "/api/analytics/track", {
        "event_type": "scroll",
        "blog_id": blog1_id or "",
        "page_url": blog1_url or "/test-page",
        "session_id": "sess_test_001",
        "scroll_depth": "75",
        "device_type": "desktop",
    }, expected_status=201)

    test("Track swipe (mobile)", "POST", "/api/analytics/track", {
        "event_type": "swipe",
        "blog_id": blog1_id or "",
        "page_url": blog1_url or "/test-page",
        "session_id": "sess_test_002",
        "swipe_direction": "up",
        "device_type": "mobile",
        "browser": "Safari",
        "os": "iOS",
        "country": "AE",
        "city": "Abu Dhabi",
    }, expected_status=201)

    test("Track time on page", "POST", "/api/analytics/track", {
        "event_type": "time_on_page",
        "blog_id": blog1_id or "",
        "session_id": "sess_test_001",
        "time_on_page": "45",
    }, expected_status=201)

    test("Track CTA click", "POST", "/api/analytics/track", {
        "event_type": "cta_click",
        "blog_id": blog1_id or "",
        "session_id": "sess_test_001",
        "click_element": "button#contact-us",
    }, expected_status=201)

    test("Track form submit", "POST", "/api/analytics/track", {
        "event_type": "form_submit",
        "blog_id": blog1_id or "",
        "session_id": "sess_test_001",
        "event_data": json.dumps({"form_id": "contact-form"}),
    }, expected_status=201)

    test("Track copy event", "POST", "/api/analytics/track", {
        "event_type": "copy",
        "blog_id": blog1_id or "",
        "session_id": "sess_test_001",
    }, expected_status=201)

    test("Batch track events", "POST", "/api/analytics/track-batch", {
        "events": [
            {"event_type": "pageview", "page_url": "/page-2", "session_id": "sess_test_003", "device_type": "tablet", "country": "AE", "city": "Sharjah"},
            {"event_type": "scroll", "page_url": "/page-2", "session_id": "sess_test_003", "scroll_depth": "50"},
            {"event_type": "click", "page_url": "/page-2", "session_id": "sess_test_003", "click_element": "nav.menu"},
        ]
    }, expected_status=201)

    # Analytics reports
    test("Analytics dashboard", "GET", "/api/analytics/dashboard",
         check_fn=lambda d: True if "total_events" in d and d["total_events"] >= 5 else f"Events: {d.get('total_events')}")
    if blog1_id:
        test("Blog analytics", "GET", f"/api/analytics/blogs/{blog1_id}",
             check_fn=lambda d: True if "total_events" in d and "scroll_depth_funnel" in d else "Missing data")
        test("Click heatmap", "GET", f"/api/analytics/heatmap/{blog1_id}",
             check_fn=lambda d: True if isinstance(d, dict) and "clicks" in d else "Missing clicks payload")
        test("Scroll depth data", "GET", f"/api/analytics/scroll-depth/{blog1_id}",
             check_fn=lambda d: True if "avg_depth" in d or isinstance(d, dict) else "Bad format")

    test("Top blogs", "GET", "/api/analytics/top-blogs")
    test("Top locations", "GET", "/api/analytics/top-locations")
    test("Top referrers", "GET", "/api/analytics/top-referrers")
    test("Events by type", "GET", "/api/analytics/events-by-type",
         check_fn=lambda d: True if "pageview" in d else "No pageview type")
    if blog1_id:
        test("Events by type (blog filter)", "GET", f"/api/analytics/events-by-type?blog_id={blog1_id}",
             check_fn=lambda d: True if isinstance(d, dict) else "Bad format")
    test("Real-time analytics", "GET", "/api/analytics/real-time?minutes=60")

    # ====================================================================
    print("\n--- 16. SITEMAP ---")
    # ====================================================================
    test("Sitemap XML", "GET", "/sitemap.xml")
    test("Robots.txt", "GET", "/robots.txt")
    test("List sitemap entries", "GET", "/api/sitemap")
    test("Rebuild sitemap", "POST", "/api/sitemap/rebuild",
         check_fn=lambda d: True if d.get("rebuilt") else "Not rebuilt")
    test("Sitemap stats", "GET", "/api/sitemap/stats",
         check_fn=lambda d: True if "total_entries" in d else "Missing stats")
    test("All indexed URLs", "GET", "/api/sitemap/urls")
    sm_entry = test("Add sitemap entry", "POST", "/api/sitemap/add", {
        "url": f"{BASE}/custom-page",
        "page_type": "custom",
        "priority": "0.5",
    }, expected_status=201)
    sm_entry_id = sm_entry["id"] if sm_entry else None

    # ====================================================================
    print("\n--- 17. REDIRECTS ---")
    # ====================================================================
    redir = test("Create redirect", "POST", "/api/redirects", {
        "source_path": "/old-blog-post",
        "target_path": blog1_url or "/new-blog-post",
        "redirect_type": "301",
        "reason": "Slug change",
    }, expected_status=201)
    redir_id = redir["id"] if redir else None

    test("List redirects", "GET", "/api/redirects",
         check_fn=lambda d: True if d.get("total", 0) >= 1 else "No redirects")
    test("Get redirect", "GET", f"/api/redirects/{redir_id}")
    test("Update redirect", "PUT", f"/api/redirects/{redir_id}",
         {"reason": "Updated slug"})

    # ====================================================================
    print("\n--- 18. SCHEDULES ---")
    # ====================================================================
    if blog2_id:
        sched = test("Create schedule", "POST", "/api/schedules", {
            "blog_id": blog2_id,
            "action": "publish",
            "scheduled_at": "2026-03-01T10:00:00Z",
            "recurrence": "once",
        }, expected_status=201)
        sched_id = sched["id"] if sched else None

        test("List schedules", "GET", "/api/schedules",
             check_fn=lambda d: True if d.get("total", 0) >= 1 else "No schedules")
        test("Pending schedules", "GET", "/api/schedules/pending")
        test("Execute scheduler now", "POST", "/api/schedules/execute-now")

    # ====================================================================
    print("\n--- 19. A/B TESTS ---")
    # ====================================================================
    if blog1_id:
        ab = test("Create A/B test", "POST", "/api/ab-tests", {
            "name": "Title Test - Blog 1",
            "blog_id": blog1_id,
            "brand_id": brand1_id,
            "variant_a_title": "Web Development Services in Dubai | Expert Solutions",
            "variant_a_meta_desc": "Professional web development in Dubai.",
            "variant_b_title": "Top Dubai Web Development Company | 2026 Guide",
            "variant_b_meta_desc": "Leading web developers in Dubai, UAE.",
            "test_type": "title",
        }, expected_status=201)
        ab_id = ab["id"] if ab else None

        test("List A/B tests", "GET", "/api/ab-tests",
             check_fn=lambda d: True if d.get("total", 0) >= 1 else "No tests")

        # Simulate some events
        for _ in range(5):
            test("Record A/B view (A)", "POST", f"/api/ab-tests/{ab_id}/record",
                 {"variant": "a", "event": "view"})
        for _ in range(3):
            test("Record A/B view (B)", "POST", f"/api/ab-tests/{ab_id}/record",
                 {"variant": "b", "event": "view"})
        test("Record A/B click (A)", "POST", f"/api/ab-tests/{ab_id}/record",
             {"variant": "a", "event": "click"})
        test("Record A/B click (B)", "POST", f"/api/ab-tests/{ab_id}/record",
             {"variant": "b", "event": "click"})

        test("A/B test results", "GET", f"/api/ab-tests/{ab_id}/results",
             check_fn=lambda d: True if "winner" in d and d.get("variant_a", {}).get("views", 0) >= 5 else f"Bad results: {d}")
        test("Complete A/B test", "POST", f"/api/ab-tests/{ab_id}/complete")

    # ====================================================================
    print("\n--- 20. WEBHOOKS ---")
    # ====================================================================
    hook = test("Create webhook", "POST", "/api/webhooks", {
        "url": "https://httpbin.org/post",
        "events": "blog.published,blog.generated",
        "is_active": "true",
    }, expected_status=201)
    hook_id = hook["id"] if hook else None

    test("List webhooks", "GET", "/api/webhooks",
         check_fn=lambda d: True if d.get("total", 0) >= 1 else "No webhooks")
    test("Get webhook", "GET", f"/api/webhooks/{hook_id}")
    test("Update webhook", "PUT", f"/api/webhooks/{hook_id}",
         {"events": "blog.published,blog.generated,campaign.completed"})

    # ====================================================================
    print("\n--- 21. COMPETITORS ---")
    # ====================================================================
    comp = test("Add competitor", "POST", "/api/competitors", {
        "name": "Competitor XYZ",
        "domain": "competitorxyz.com",
        "brand_id": brand1_id or "",
    }, expected_status=201)
    comp_id = comp["id"] if comp else None

    test("List competitors", "GET", "/api/competitors",
         check_fn=lambda d: True if d.get("total", 0) >= 1 else "No competitors")
    test("Get competitor", "GET", f"/api/competitors/{comp_id}")

    # ====================================================================
    print("\n--- 22. EXPORT / IMPORT ---")
    # ====================================================================
    test("Export blogs (JSON)", "GET", "/api/export/blogs",
         check_fn=lambda d: True if isinstance(d, list) else "Not a list")
    test("Export blogs (CSV)", "GET", "/api/export/blogs?format=csv")
    test("Export keywords", "GET", "/api/export/keywords")
    test("Export sitemap URLs", "GET", "/api/export/sitemap-urls")
    test("DB backup", "POST", "/api/db/backup")
    test("DB stats", "GET", "/api/db/stats",
         check_fn=lambda d: True if "blogs.csv" in d else "Missing blogs.csv")

    # ====================================================================
    print("\n--- 23. HOSTED BLOG PAGES ---")
    # ====================================================================
    if blog1_url:
        # Extract path from URL
        path = blog1_url.replace(BASE, "")
        test("View hosted blog", "GET", path,
             check_fn=lambda d: True)  # HTML response
        test("View AMP blog", "GET", f"{path}/amp")

    test("Brand index page", "GET", "/dubai-tech-solutions")
    if cat1_id:
        cat = test("Get cat slug", "GET", f"/api/categories/{cat1_id}")
        cat_slug = cat.get("slug", "") if cat else ""
        if cat_slug:
            test("Category page", "GET", f"/category/{cat_slug}")

    # ====================================================================
    print("\n--- 24. CLEANUP TESTS (Delete operations) ---")
    # ====================================================================
    if sm_entry_id:
        test("Delete sitemap entry", "DELETE", f"/api/sitemap/{sm_entry_id}")
    if redir_id:
        test("Delete redirect", "DELETE", f"/api/redirects/{redir_id}")
    if hook_id:
        test("Delete webhook", "DELETE", f"/api/webhooks/{hook_id}")
    if comp_id:
        test("Delete competitor", "DELETE", f"/api/competitors/{comp_id}")
    try:
        if sched_id:
            test("Cancel schedule", "DELETE", f"/api/schedules/{sched_id}")
    except UnboundLocalError:
        pass

    # Don't delete the main data - keep for manual review

    # ====================================================================
    print("\n" + "=" * 70)
    print("  TEST RESULTS SUMMARY")
    print("=" * 70)
    print(f"  PASSED:  {PASS}")
    print(f"  FAILED:  {FAIL}")
    print(f"  TOTAL:   {PASS + FAIL}")
    print(f"  RATE:    {round(PASS / max(1, PASS + FAIL) * 100, 1)}%")
    print("=" * 70)

    if FAIL > 0:
        print("\n  FAILED TESTS:")
        for r in RESULTS:
            if r["status"] in ("FAIL", "ERROR"):
                print(f"    - {r['name']} ({r.get('http_status', 'ERR')})")

    print()
    return FAIL == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

