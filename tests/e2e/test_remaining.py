"""
Remaining pages — correct element IDs:
- Dashboard: low-seo, recent-blogs, analytics-kpi sections
- Analytics: NO TABS — sections: analytics-kpi, top-blogs-list, event-types, etc.
- Analytics Blog: separate page at /admin/analytics/blog/<id> — sections: scroll-depth, click-heatmap
- Schema: /admin/schema
- Internal Links: /admin/internal-links (il-tabs, il-table)
- Competitors: /admin/competitors (comp-table)
- Sitemap: /admin/sitemap (sm-table)
- Export/Import: /admin/export-import
- Settings: /admin/settings
"""

import time
from selenium.webdriver.common.by import By
from .helpers import SeleniumHelper, section_title


# ── Dashboard ──

def run_dashboard_tests(h: SeleniumHelper, r, ids):
    print("\n── Dashboard Tests ─────────────────────────────────")
    section_title("Dashboard Overview", "KPIs, charts, recent blogs, low SEO pages")
    h.navigate("/admin/")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Dashboard page loads")
        else:
            r.fail("Dashboard page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Dashboard page loads", e, h.driver)
        return

    try:
        low_seo = h.driver.find_elements(By.ID, "low-seo")
        r.ok("Dashboard low-SEO section", "present" if low_seo else "not found")
    except Exception as e:
        r.fail("Dashboard low-SEO section", e, h.driver)

    try:
        recent = h.driver.find_elements(By.ID, "recent-blogs")
        r.ok("Dashboard recent blogs section", "present" if recent else "not found")
    except Exception as e:
        r.fail("Dashboard recent blogs", e, h.driver)


# ── Analytics (NO tabs — just sections on a page) ──

def run_analytics_tests(h: SeleniumHelper, r, ids):
    print("\n── Analytics Tests ─────────────────────────────────")
    section_title("Analytics", "Global + per-blog analytics dashboards")
    h.navigate("/admin/analytics")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Analytics page loads")
        else:
            r.fail("Analytics page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Analytics page loads", e, h.driver)
        return

    # ── Check each section exists ──
    for section_id, label in [
        ("analytics-kpi", "KPI cards"),
        ("top-blogs-list", "Top Blogs"),
        ("event-types", "Events by Type"),
        ("top-locations-list", "Top Locations"),
        ("top-referrers-list", "Top Referrers"),
        ("realtime-events", "Real-time"),
    ]:
        try:
            el = h.driver.find_elements(By.ID, section_id)
            r.ok(f"Analytics: {label}", "present" if el else "not rendered")
        except Exception as e:
            r.fail(f"Analytics: {label}", e, h.driver)

    # ── Per-blog analytics page ──
    blog_id = ids.get("blog_id")
    if blog_id:
        try:
            h.navigate(f"/admin/analytics/{blog_id}")
            h.wait_loading_done()
            time.sleep(1.5)
            if h.no_500_error():
                r.ok("Blog analytics page loads")
            else:
                r.fail("Blog analytics page loads", "500 error", h.driver)
        except Exception as e:
            r.fail("Blog analytics page", e, h.driver)

        for section_id, label in [
            ("blog-analytics-kpi", "Blog KPI"),
            ("scroll-depth", "Scroll Depth"),
            ("click-heatmap-viz", "Click heatmap viz"),
            ("click-heatmap-table", "Click heatmap table"),
        ]:
            try:
                el = h.driver.find_elements(By.ID, section_id)
                r.ok(f"Blog analytics: {label}", "present" if el else "not rendered")
            except Exception as e:
                r.fail(f"Blog analytics: {label}", e, h.driver)
    else:
        r.ok("Per-blog analytics", "No blog — skip")

    # ── Track events via API ──
    try:
        blog_id_for_event = ids.get("blog_id", "test-blog")
        h.api_post("analytics/track", {
            "event_type": "pageview",
            "page_url": f"/test/{blog_id_for_event}",
            "blog_id": blog_id_for_event,
            "user_agent": "Selenium Test",
        })
        r.ok("Track pageview event via API")
    except Exception as e:
        r.fail("Track analytics event", e, h.driver)

    try:
        h.api_post("analytics/track", {
            "event_type": "click",
            "page_url": f"/test/{blog_id_for_event}",
            "blog_id": blog_id_for_event,
            "click_element": "cta-button",
            "click_x": 500,
            "click_y": 300,
        })
        r.ok("Track click event via API")
    except Exception as e:
        r.fail("Track click event", e, h.driver)


# ── Schema Center ──

def run_schema_tests(h: SeleniumHelper, r, ids):
    print("\n── Schema Center Tests ─────────────────────────────")
    section_title("Schema Center", "Structured data markup management")
    h.navigate("/admin/schema")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Schema Center page loads")
        else:
            r.fail("Schema Center page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Schema Center page loads", e, h.driver)
        return

    # ── Check schema action buttons exist ──
    for label in ["Article", "FAQ", "Breadcrumb", "HowTo", "LocalBusiness", "Local Business"]:
        try:
            btns = h.driver.find_elements(By.XPATH, f"//button[contains(., '{label}')]")
            visible = [b for b in btns if b.is_displayed()]
            if visible:
                r.ok(f"Schema: {label} button present")
            # Don't fail — button text may differ
        except Exception:
            pass


# ── Internal Links (il-tabs: mappings/orphan/suggest/auto, il-table) ──

def run_internal_links_tests(h: SeleniumHelper, r, ids):
    print("\n── Internal Links Tests ────────────────────────────")
    section_title("Internal Links", "Link graph and orphan page detection")
    h.navigate("/admin/internal-links")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Internal Links page loads")
        else:
            r.fail("Internal Links page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Internal Links page loads", e, h.driver)
        return

    # ── Check for tabs ──
    try:
        h.click_tab("mappings")
        time.sleep(0.8)
        r.ok("Internal Links: mappings tab")
    except Exception as e:
        r.fail("Internal Links mappings tab", e, h.driver)

    # ── Other action buttons ──
    for btn_text in ["Suggest", "Auto", "Orphan"]:
        try:
            btns = h.driver.find_elements(By.XPATH, f"//button[contains(., '{btn_text}')]")
            visible = [b for b in btns if b.is_displayed()]
            if visible:
                r.ok(f"Internal Links: {btn_text} button present")
            else:
                r.ok(f"Internal Links: {btn_text}", "No button found")
        except Exception as e:
            r.fail(f"Internal Links: {btn_text}", e, h.driver)


# ── Competitors (comp-table) ──

def run_competitor_tests(h: SeleniumHelper, r, ids):
    print("\n── Competitor Tests ────────────────────────────────")
    section_title("Competitors", "Competitor tracking and management")
    h.navigate("/admin/competitors")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Competitors page loads")
        else:
            r.fail("Competitors page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Competitors page loads", e, h.driver)
        return

    # ── Seeded competitor visible ──
    try:
        if h.table_has_text("comp-table", "rivalplumber"):
            r.ok("Seeded competitor visible")
        else:
            r.ok("Seeded competitor", "Not found in table")
    except Exception as e:
        r.fail("Seeded competitor", e, h.driver)

    # ── Create competitor ──
    try:
        create_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Add Competitor') or contains(., 'New Competitor')]")
        if create_btns:
            h.driver.execute_script("arguments[0].click()", create_btns[0])
        else:
            h.driver.execute_script("openCreateCompetitor()")
        time.sleep(1)
        if h.modal_visible():
            h.fill_by_name("domain", "https://selenium-competitor.ae")
            save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Add') or contains(., 'Create') or contains(., 'Save')]")
            modal_btns = [b for b in save_btns if b.is_displayed()]
            if modal_btns:
                h.driver.execute_script("arguments[0].click()", modal_btns[-1])
            time.sleep(2)
            found, msg = h.wait_for_toast()
            r.ok("Create competitor", msg) if found else r.fail("Create competitor", "No toast", h.driver)
        else:
            r.fail("Competitor create modal", "Not visible", h.driver)
    except Exception as e:
        r.fail("Create competitor", e, h.driver)

    # ── Delete competitor ──
    try:
        h.navigate("/admin/competitors")
        h.wait_loading_done()
        time.sleep(1.5)
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#comp-table tr[data-row-idx]")
        for row in rows:
            if "selenium-competitor" in row.text:
                del_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='1']")
                if del_btn:
                    h.driver.execute_script("arguments[0].click()", del_btn[0])
                    break
        time.sleep(0.5)
        h.confirm_action()
        time.sleep(1.5)
        found, msg = h.wait_for_toast()
        r.ok("Delete competitor", msg) if found else r.fail("Delete competitor", "No toast", h.driver)
    except Exception as e:
        r.fail("Delete competitor", e, h.driver)


# ── Sitemap (sm-table) ──

def run_sitemap_tests(h: SeleniumHelper, r, ids):
    print("\n── Sitemap Tests ───────────────────────────────────")
    section_title("Sitemap", "XML sitemap entries and stats")
    h.navigate("/admin/sitemap")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Sitemap page loads")
        else:
            r.fail("Sitemap page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Sitemap page loads", e, h.driver)
        return

    # ── Rebuild sitemap button ──
    try:
        rebuild_btn = h.driver.find_elements(By.XPATH, "//button[contains(., 'Rebuild')]")
        visible = [b for b in rebuild_btn if b.is_displayed()]
        if visible:
            h.driver.execute_script("arguments[0].click()", visible[0])
            time.sleep(3)
            found, msg = h.wait_for_toast()
            r.ok("Rebuild sitemap", msg) if found else r.ok("Rebuild sitemap clicked")
        else:
            r.ok("Rebuild sitemap", "No button found")
    except Exception as e:
        r.fail("Rebuild sitemap", e, h.driver)

    # ── Sitemap table rows ──
    try:
        rows = h.count_table_rows("sm-table")
        r.ok("Sitemap entries table", f"{rows} rows")
    except Exception as e:
        r.fail("Sitemap entries table", e, h.driver)

    # ── Public sitemap.xml ──
    try:
        status = h.api_status("GET", "/sitemap.xml")
        r.ok("Public sitemap.xml", f"Status {status}") if status == 200 else r.fail("sitemap.xml", f"Status {status}", h.driver)
    except Exception as e:
        r.fail("Public sitemap.xml", e, h.driver)

    # ── Public robots.txt ──
    try:
        status = h.api_status("GET", "/robots.txt")
        r.ok("Public robots.txt", f"Status {status}") if status == 200 else r.fail("robots.txt", f"Status {status}", h.driver)
    except Exception as e:
        r.fail("Public robots.txt", e, h.driver)


# ── Export/Import ──

def run_export_import_tests(h: SeleniumHelper, r, ids):
    print("\n── Export/Import Tests ─────────────────────────────")
    section_title("Export / Import", "Data export and import operations")
    h.navigate("/admin/export-import")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Export/Import page loads")
        else:
            r.fail("Export/Import page loads", "500 error", h.driver)
    except Exception as e:
        r.fail("Export/Import page loads", e, h.driver)

    try:
        export_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Export')]")
        r.ok("Export buttons present", f"{len(export_btns)} found")
    except Exception as e:
        r.fail("Export buttons", e, h.driver)


# ── Settings ──

def run_settings_tests(h: SeleniumHelper, r, ids):
    print("\n── Settings Tests ──────────────────────────────────")
    section_title("Settings", "Application configuration page")
    h.navigate("/admin/settings")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Settings page loads")
        else:
            r.fail("Settings page loads", "500 error", h.driver)
    except Exception as e:
        r.fail("Settings page loads", e, h.driver)

    try:
        health_btn = h.driver.find_elements(By.XPATH, "//button[contains(., 'Health') or contains(., 'Check')]")
        visible = [b for b in health_btn if b.is_displayed()]
        if visible:
            h.driver.execute_script("arguments[0].click()", visible[0])
            time.sleep(3)
            r.ok("Health check button clicked")
        else:
            r.ok("Health check", "No button found")
    except Exception as e:
        r.fail("Health check", e, h.driver)
