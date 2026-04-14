"""
Seed test data via the API so CRUD / detail / editor tests have entities to work with.
All IDs are returned in a dict for downstream tests.
"""

import time
from selenium.webdriver.common.by import By
from .helpers import SeleniumHelper, BASE_URL


def seed_test_data(h: SeleniumHelper, r):
    """Seed the minimum data set needed for the full test suite.
    Returns dict of created IDs.
    """
    ids = {}
    print("\n── Seeding test data via API ─────────────────────")

    # 1. Seed UAE locations
    try:
        res = h.api_post("locations/seed-uae", {})
        r.ok("Seed UAE locations", str(res))
    except Exception as e:
        r.fail("Seed UAE locations", e, h.driver)

    # 2. Create brand
    try:
        res = h.api_post("brands", {
            "name": "Test Plumber Dubai",
            "industry": "Plumbing",
            "emirate": "Dubai",
            "city": "Dubai",
            "nap_name": "Test Plumber Co",
            "nap_address": "123 Sheikh Zayed Rd",
            "nap_phone": "+971501234567",
            "website": "https://testplumber.ae",
        })
        ids["brand_id"] = res.get("id") or res.get("brand", {}).get("id")
        r.ok("Create brand", f"id={ids['brand_id']}")
    except Exception as e:
        r.fail("Create brand", e, h.driver)

    # 3. Create second brand for multi-brand tests
    try:
        res = h.api_post("brands", {
            "name": "AC Repair Sharjah",
            "industry": "HVAC",
            "emirate": "Sharjah",
            "city": "Sharjah",
            "nap_name": "AC Fix Co",
            "nap_address": "45 King Faisal St",
            "nap_phone": "+971561234567",
        })
        ids["brand_id_2"] = res.get("id") or res.get("brand", {}).get("id")
        r.ok("Create second brand", f"id={ids['brand_id_2']}")
    except Exception as e:
        r.fail("Create second brand", e, h.driver)

    # 4. Create category
    try:
        res = h.api_post("categories", {
            "name": "Emergency Services",
            "description": "24/7 emergency repair services",
        })
        ids["category_id"] = res.get("id") or res.get("category", {}).get("id")
        r.ok("Create category", f"id={ids['category_id']}")
    except Exception as e:
        r.fail("Create category", e, h.driver)

    # 5. Create second category
    try:
        res = h.api_post("categories", {
            "name": "Installation Services",
            "description": "Professional installation for all equipment",
        })
        ids["category_id_2"] = res.get("id") or res.get("category", {}).get("id")
        r.ok("Create second category", f"id={ids['category_id_2']}")
    except Exception as e:
        r.fail("Create second category", e, h.driver)

    # 6. Create author
    try:
        res = h.api_post("authors", {
            "name": "John Tester",
            "bio": "Expert tester and writer",
            "email": "john@test.ae",
        })
        ids["author_id"] = res.get("id") or res.get("author", {}).get("id")
        r.ok("Create author", f"id={ids['author_id']}")
    except Exception as e:
        r.fail("Create author", e, h.driver)

    # 7. Create keyword
    try:
        res = h.api_post("keywords", {
            "keyword": "best plumber dubai marina",
            "search_volume": "2400",
            "cpc": "3.50",
            "difficulty": "medium",
            "intent": "transactional",
        })
        ids["keyword_id"] = res.get("id") or res.get("keyword", {}).get("id")
        r.ok("Create keyword", f"id={ids['keyword_id']}")
    except Exception as e:
        r.fail("Create keyword", e, h.driver)

    # 8. Create template
    try:
        res = h.api_post("templates", {
            "name": "Service Page Template",
            "seo_focus": "local services",
            "default_tone": "professional",
            "default_length": "1500",
            "structure_json": '[{"type":"h2","text":"About"},{"type":"h2","text":"Services"},{"type":"h2","text":"FAQ"}]',
        })
        ids["template_id"] = res.get("id") or res.get("template", {}).get("id")
        r.ok("Create template", f"id={ids['template_id']}")
    except Exception as e:
        r.fail("Create template", e, h.driver)

    # 9. Get a location ID (from seeded UAE data)
    try:
        res = h.api_get("locations?per_page=3")
        items = res if isinstance(res, list) else (res.get("items") or [])
        if items:
            ids["location_id"] = items[0].get("id")
            r.ok("Get location", f"id={ids['location_id']}")
        else:
            r.fail("Get location", "No locations after seeding", h.driver)
    except Exception as e:
        r.fail("Get location", e, h.driver)

    # 10. Create a redirect
    try:
        res = h.api_post("redirects", {
            "source_path": "/old-blog",
            "target_path": "/new-blog",
            "redirect_type": "301",
        })
        ids["redirect_id"] = res.get("id") or res.get("redirect", {}).get("id")
        r.ok("Create redirect", f"id={ids['redirect_id']}")
    except Exception as e:
        r.fail("Create redirect", e, h.driver)

    # 11. Create a webhook
    try:
        res = h.api_post("webhooks", {
            "url": "https://webhook.site/test",
            "events": "blog.published,blog.created",
        })
        ids["webhook_id"] = res.get("id") or res.get("webhook", {}).get("id")
        r.ok("Create webhook", f"id={ids['webhook_id']}")
    except Exception as e:
        r.fail("Create webhook", e, h.driver)

    # 12. Create competitor (requires 'domain' not 'url')
    try:
        res = h.api_post("competitors", {
            "name": "Rival Plumber Co",
            "domain": "https://rivalplumber.ae",
            "brand_id": ids.get("brand_id", ""),
        })
        ids["competitor_id"] = res.get("id") or res.get("competitor", {}).get("id")
        r.ok("Create competitor", f"id={ids['competitor_id']}")
    except Exception as e:
        r.fail("Create competitor", e, h.driver)

    print(f"  → Seeded IDs: {ids}")
    return ids

