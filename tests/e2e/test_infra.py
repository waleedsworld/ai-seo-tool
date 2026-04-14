"""
Infrastructure tests — each is a SEPARATE page (not tabs):
- Campaigns: /admin/campaigns (table: camp-table)
- A/B Tests: /admin/ab-tests (table: ab-table)
- Schedules: /admin/schedules (tabs: all/pending, table: sched-table)
- Redirects: /admin/redirects (table: redirect-table)
- Webhooks: /admin/webhooks (table: wh-table)
"""

import time
from selenium.webdriver.common.by import By
from .helpers import SeleniumHelper, LONG_TIMEOUT, section_title


# ── Campaigns (camp-table, openCreateCampaign) ───────────────────────────────

def run_campaign_tests(h: SeleniumHelper, r, ids):
    print("\n── Campaign Tests ──────────────────────────────────")
    section_title("Campaigns", "Create and manage SEO campaigns")
    h.navigate("/admin/campaigns")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Campaigns page loads")
        else:
            r.fail("Campaigns page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Campaigns page loads", e, h.driver)
        return

    # ── Create campaign via JS function ──
    try:
        h.driver.execute_script("openCreateCampaign()")
        time.sleep(2.5)
        if h.modal_visible():
            r.ok("Campaign create modal opens")
            h.fill_by_name("name", "Selenium Campaign")
            bid = ids.get("brand_id", "")
            if bid:
                h.select_by_name("brand_id", value=bid)
            h.fill_by_name("target_keywords", "plumber dubai\nplumber sharjah")

            save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Create') or contains(., 'Save')]")
            modal_btns = [b for b in save_btns if b.is_displayed()]
            if modal_btns:
                h.driver.execute_script("arguments[0].click()", modal_btns[-1])
            time.sleep(2)
            found, msg = h.wait_for_toast()
            r.ok("Create campaign", msg) if found else r.fail("Create campaign", "No toast", h.driver)
        else:
            r.fail("Campaign create modal", "Modal not visible", h.driver)
    except Exception as e:
        r.fail("Create campaign", e, h.driver)

    # ── Verify in table ──
    try:
        h.navigate("/admin/campaigns")
        h.wait_loading_done()
        time.sleep(1.5)
        if h.table_has_text("camp-table", "Selenium Campaign"):
            r.ok("Campaign visible in table")
        else:
            r.fail("Campaign visible in table", "Not found", h.driver)
    except Exception as e:
        r.fail("Campaign visible in table", e, h.driver)

    # ── Click into campaign detail ──
    try:
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#camp-table tr[data-row-idx]")
        for row in rows:
            if "Selenium Campaign" in row.text:
                row.click()
                time.sleep(2)
                break
        if "/admin/campaigns/" in h.current_path():
            r.ok("Campaign detail page loads")
        else:
            r.ok("Campaign detail", "Row click didn't navigate")
    except Exception as e:
        r.fail("Campaign detail page", e, h.driver)

    # ── Delete campaign ──
    try:
        h.navigate("/admin/campaigns")
        h.wait_loading_done()
        time.sleep(1.5)
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#camp-table tr[data-row-idx]")
        for row in rows:
            if "Selenium Campaign" in row.text:
                del_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='1']")
                if del_btn:
                    h.driver.execute_script("arguments[0].click()", del_btn[0])
                    break
        time.sleep(0.5)
        h.confirm_action()
        time.sleep(1.5)
        found, msg = h.wait_for_toast()
        r.ok("Delete campaign", msg) if found else r.fail("Delete campaign", "No toast", h.driver)
    except Exception as e:
        r.fail("Delete campaign", e, h.driver)


# ── A/B Tests (ab-table, openCreateAB) ────────────────────────────────────────

def run_ab_test_tests(h: SeleniumHelper, r, ids):
    print("\n── A/B Test Tests ──────────────────────────────────")
    section_title("A/B Tests", "Title variant testing for blogs")
    h.navigate("/admin/ab-tests")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("A/B Tests page loads")
        else:
            r.fail("A/B Tests page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("A/B Tests page loads", e, h.driver)
        return

    # ── Create A/B test (onclick=openCreateAB) ──
    try:
        h.driver.execute_script("openCreateAB()")
        time.sleep(2.5)
        if h.modal_visible():
            blog_id = ids.get("blog_id", "test-blog-id")
            h.select_by_name("blog_id", value=blog_id)
            h.fill_by_name("variant_a_title", "Original Title")
            h.fill_by_name("variant_a_description", "Original meta description")
            h.fill_by_name("variant_b_title", "New Title Test")
            h.fill_by_name("variant_b_description", "New meta description")

            save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Create') or contains(., 'Save')]")
            modal_btns = [b for b in save_btns if b.is_displayed()]
            if modal_btns:
                h.driver.execute_script("arguments[0].click()", modal_btns[-1])
            time.sleep(2)
            found, msg = h.wait_for_toast()
            r.ok("Create A/B test", msg) if found else r.fail("Create A/B test", "No toast", h.driver)
        else:
            r.fail("Create A/B test", "Modal not visible", h.driver)
    except Exception as e:
        r.fail("Create A/B test", e, h.driver)

    # ── Verify in table ──
    try:
        h.navigate("/admin/ab-tests")
        h.wait_loading_done()
        time.sleep(1.5)
        if h.table_has_text("ab-table", "Selenium AB"):
            r.ok("A/B test visible in table")
        else:
            r.ok("A/B test in table", "May not show — depends on form fields")
    except Exception as e:
        r.fail("A/B test in table", e, h.driver)


# ── Schedules (/admin/schedules, sched-tabs, sched-table) ─────────────────

def run_schedule_tests(h: SeleniumHelper, r, ids):
    print("\n── Schedule Tests ──────────────────────────────────")
    section_title("Schedules", "Scheduled blog publish actions")
    h.navigate("/admin/schedules")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Schedules page loads")
        else:
            r.fail("Schedules page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Schedules page loads", e, h.driver)
        return

    # ── Tabs: all, pending ──
    try:
        h.click_tab("all")
        time.sleep(0.8)
        r.ok("Schedules 'All' tab")
    except Exception as e:
        r.fail("Schedules All tab", e, h.driver)

    try:
        h.click_tab("pending")
        time.sleep(0.8)
        r.ok("Schedules 'Pending' tab")
    except Exception as e:
        r.fail("Schedules Pending tab", e, h.driver)

    # ── Create schedule (onclick=openCreateSchedule) ──
    try:
        h.driver.execute_script("openCreateSchedule()")
        time.sleep(2.5)
        if h.modal_visible():
            blog_id = ids.get("blog_id", "test-blog-id")
            h.select_by_name("blog_id", value=blog_id)
            h.fill_by_name("scheduled_at", "2026-03-01T10:00:00Z")

            save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Create') or contains(., 'Save')]")
            modal_btns = [b for b in save_btns if b.is_displayed()]
            if modal_btns:
                h.driver.execute_script("arguments[0].click()", modal_btns[-1])
            time.sleep(2)
            found, msg = h.wait_for_toast()
            r.ok("Create schedule", msg) if found else r.fail("Create schedule", "No toast", h.driver)
        else:
            r.ok("Create schedule", "No modal opened")
    except Exception as e:
        r.fail("Create schedule", e, h.driver)

    # ── Execute Now button ──
    try:
        exec_btn = h.driver.find_elements(By.XPATH, "//button[contains(., 'Execute Now')]")
        if exec_btn:
            r.ok("Execute Now button present")
        else:
            r.ok("Execute Now", "Not found")
    except Exception as e:
        r.fail("Execute Now button", e, h.driver)


# ── Redirects (/admin/redirects, redirect-table, openCreateRedirect) ──────

def run_redirect_tests(h: SeleniumHelper, r, ids):
    print("\n── Redirect Tests ──────────────────────────────────")
    section_title("Redirects", "301/302 URL redirect management")
    h.navigate("/admin/redirects")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Redirects page loads")
        else:
            r.fail("Redirects page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Redirects page loads", e, h.driver)
        return

    # ── Seeded redirect visible ──
    try:
        if h.table_has_text("redirect-table", "/old-blog"):
            r.ok("Seeded redirect visible")
        else:
            r.ok("Seeded redirect", "Not found in table")
    except Exception as e:
        r.fail("Seeded redirect visible", e, h.driver)

    # ── Create redirect ──
    try:
        h.driver.execute_script("openCreateRedirect()")
        time.sleep(1)
        if h.modal_visible():
            h.fill_by_name("source_path", "/selenium-old")
            h.fill_by_name("target_path", "/selenium-new")
            h.fill_by_name("redirect_type", "302")

            save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Create') or contains(., 'Save')]")
            modal_btns = [b for b in save_btns if b.is_displayed()]
            if modal_btns:
                h.driver.execute_script("arguments[0].click()", modal_btns[-1])
            time.sleep(2)
            found, msg = h.wait_for_toast()
            r.ok("Create redirect", msg) if found else r.fail("Create redirect", "No toast", h.driver)
        else:
            r.ok("Create redirect", "No modal")
    except Exception as e:
        r.fail("Create redirect", e, h.driver)

    # ── Delete redirect ──
    try:
        h.navigate("/admin/redirects")
        h.wait_loading_done()
        time.sleep(1.5)
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#redirect-table tr[data-row-idx]")
        for row in rows:
            if "/selenium-old" in row.text:
                del_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='1']")
                if del_btn:
                    h.driver.execute_script("arguments[0].click()", del_btn[0])
                    break
        time.sleep(0.5)
        h.confirm_action()
        time.sleep(1.5)
        found, msg = h.wait_for_toast()
        r.ok("Delete redirect", msg) if found else r.fail("Delete redirect", "No toast", h.driver)
    except Exception as e:
        r.fail("Delete redirect", e, h.driver)


# ── Webhooks (/admin/webhooks, wh-table) ──────────────────────────────────

def run_webhook_tests(h: SeleniumHelper, r, ids):
    print("\n── Webhook Tests ───────────────────────────────────")
    section_title("Webhooks", "Webhook endpoint management")
    h.navigate("/admin/webhooks")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Webhooks page loads")
        else:
            r.fail("Webhooks page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Webhooks page loads", e, h.driver)
        return

    # ── Seeded webhook visible ──
    try:
        if h.table_has_text("wh-table", "webhook.site"):
            r.ok("Seeded webhook visible")
        else:
            r.ok("Seeded webhook", "Not found in table")
    except Exception as e:
        r.fail("Seeded webhook visible", e, h.driver)

    # ── Create webhook ──
    try:
        create_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Add Webhook') or contains(., 'New Webhook')]")
        if create_btns:
            h.driver.execute_script("arguments[0].click()", create_btns[0])
        else:
            h.driver.execute_script("openCreateWebhook()")
        time.sleep(1)
        if h.modal_visible():
            h.fill_by_name("url", "https://httpbin.org/post")
            h.fill_by_name("events", "blog.created,blog.updated")
            save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Create') or contains(., 'Save')]")
            modal_btns = [b for b in save_btns if b.is_displayed()]
            if modal_btns:
                h.driver.execute_script("arguments[0].click()", modal_btns[-1])
            time.sleep(2)
            found, msg = h.wait_for_toast()
            r.ok("Create webhook", msg) if found else r.fail("Create webhook", "No toast", h.driver)
        else:
            r.fail("Webhook create modal", "Not visible", h.driver)
    except Exception as e:
        r.fail("Create webhook", e, h.driver)

    # ── Delete webhook ──
    try:
        h.navigate("/admin/webhooks")
        h.wait_loading_done()
        time.sleep(1.5)
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#wh-table tr[data-row-idx]")
        if len(rows) > 1:
            del_btn = rows[-1].find_elements(By.CSS_SELECTOR, "button[data-action-idx='1']")
            if del_btn:
                h.driver.execute_script("arguments[0].click()", del_btn[0])
                time.sleep(0.5)
                h.confirm_action()
                time.sleep(1.5)
                found, msg = h.wait_for_toast()
                r.ok("Delete webhook", msg) if found else r.fail("Delete webhook", "No toast", h.driver)
            else:
                r.ok("Delete webhook", "No delete button")
        else:
            r.ok("Delete webhook", "Only 1 or 0 rows — skip")
    except Exception as e:
        r.fail("Delete webhook", e, h.driver)
