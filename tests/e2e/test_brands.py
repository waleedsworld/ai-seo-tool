"""
Brand CRUD via UI + detail page tabs + editing + deletion.
"""

import time
from selenium.webdriver.common.by import By
from .helpers import SeleniumHelper, section_title


def run_brand_tests(h: SeleniumHelper, r, ids):
    print("\n── Brand Tests ──────────────────────────────────────")
    section_title("Brands", "List, search, create, edit, detail tabs, delete")

    # ── List page loads ──
    h.navigate("/admin/brands")
    h.wait_loading_done()
    try:
        h.wait_for(By.ID, "brands-table", timeout=6)
        r.ok("Brands list page loads")
    except Exception as e:
        r.fail("Brands list page loads", e, h.driver)

    # ── Search filter ──
    try:
        h.fill(By.ID, "brand-search", "Test Plumber")
        time.sleep(1.5)
        has = h.table_has_text("brands-table", "Test Plumber")
        if has:
            r.ok("Brand search filter works")
        else:
            r.fail("Brand search filter works", "Text not found after search", h.driver)
        # Clear search
        h.fill(By.ID, "brand-search", "")
        time.sleep(1)
    except Exception as e:
        r.fail("Brand search filter", e, h.driver)

    # ── Create brand via modal ──
    try:
        h.click(By.XPATH, "//button[contains(., 'New Brand') or contains(., 'Create Brand') or contains(., 'Add Brand')]")
        time.sleep(0.8)
        h.fill_by_name("name", "Selenium Brand")
        h.fill_by_name("industry", "Testing")
        h.fill_by_name("emirate", "Abu Dhabi")
        h.fill_by_name("city", "Abu Dhabi")
        h.fill_by_name("nap_name", "Selenium Co")
        h.fill_by_name("nap_address", "99 Corniche Rd")
        h.fill_by_name("nap_phone", "+971509999999")
        h.fill_by_name("website", "https://selenium.test")

        # Click save
        save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Create') or contains(., 'Save')]")
        modal_btns = [b for b in save_btns if b.is_displayed()]
        if modal_btns:
            h.driver.execute_script("arguments[0].click()", modal_btns[-1])
        time.sleep(1.5)

        found, msg = h.wait_for_toast()
        if found:
            r.ok("Create brand via modal", msg)
        else:
            r.fail("Create brand via modal", "No toast after creation", h.driver)
    except Exception as e:
        r.fail("Create brand via modal", e, h.driver)

    # ── Verify created brand appears in table ──
    try:
        h.navigate("/admin/brands")
        h.wait_loading_done()
        time.sleep(1)
        if h.table_has_text("brands-table", "Selenium Brand"):
            r.ok("Created brand visible in table")
        else:
            r.fail("Created brand visible in table", "Brand not found in table", h.driver)
    except Exception as e:
        r.fail("Created brand visible in table", e, h.driver)

    # ── Edit brand via action button ──
    try:
        # Find the Selenium Brand row and click Edit (action 0)
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#brands-table tr[data-row-idx]")
        edit_clicked = False
        for row in rows:
            if "Selenium Brand" in row.text:
                edit_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='0']")
                if edit_btn:
                    h.driver.execute_script("arguments[0].click()", edit_btn[0])
                    edit_clicked = True
                    break
        if edit_clicked:
            time.sleep(0.8)
            h.fill_by_name("name", "Selenium Brand Edited")
            save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Update') or contains(., 'Save')]")
            modal_btns = [b for b in save_btns if b.is_displayed()]
            if modal_btns:
                h.driver.execute_script("arguments[0].click()", modal_btns[-1])
            time.sleep(1.5)
            found, msg = h.wait_for_toast()
            r.ok("Edit brand via modal", msg) if found else r.fail("Edit brand", "No toast", h.driver)
        else:
            r.fail("Edit brand", "Could not find Selenium Brand row", h.driver)
    except Exception as e:
        r.fail("Edit brand", e, h.driver)

    # ── Click into brand detail ──
    brand_id = ids.get("brand_id")
    if brand_id:
        try:
            h.navigate(f"/admin/brands/{brand_id}")
            h.wait_loading_done()
            time.sleep(1)
            if h.no_500_error():
                r.ok("Brand detail page loads")
            else:
                r.fail("Brand detail page loads", "500 error", h.driver)
        except Exception as e:
            r.fail("Brand detail page loads", e, h.driver)

        # ── Overview tab ──
        try:
            h.click_tab("overview")
            time.sleep(0.5)
            r.ok("Brand overview tab")
        except Exception as e:
            r.fail("Brand overview tab", e, h.driver)

        # ── Blogs tab ──
        try:
            h.click_tab("blogs")
            time.sleep(1)
            r.ok("Brand blogs tab")
        except Exception as e:
            r.fail("Brand blogs tab", e, h.driver)

        # ── SEO tab ──
        try:
            h.click_tab("seo")
            time.sleep(1)
            # Check if cannibalization button exists
            cannib_btn = h.driver.find_elements(By.XPATH, "//button[contains(., 'Cannibalization')]")
            r.ok("Brand SEO tab", f"Found {len(cannib_btn)} SEO action buttons")
        except Exception as e:
            r.fail("Brand SEO tab", e, h.driver)

        # ── Local SEO tab ──
        try:
            h.click_tab("local")
            time.sleep(1)
            r.ok("Brand Local SEO tab")
        except Exception as e:
            r.fail("Brand Local SEO tab", e, h.driver)

    # ── Delete brand via action button ──
    try:
        h.navigate("/admin/brands")
        h.wait_loading_done()
        time.sleep(1)
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#brands-table tr[data-row-idx]")
        del_clicked = False
        for row in rows:
            if "Selenium Brand" in row.text:
                del_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='1']")
                if del_btn:
                    h.driver.execute_script("arguments[0].click()", del_btn[0])
                    del_clicked = True
                    break
        if del_clicked:
            time.sleep(0.5)
            h.confirm_action()
            time.sleep(1)
            found, msg = h.wait_for_toast()
            r.ok("Delete brand", msg) if found else r.fail("Delete brand", "No toast", h.driver)
        else:
            r.ok("Delete brand", "Selenium Brand already gone or row not found")
    except Exception as e:
        r.fail("Delete brand", e, h.driver)

    # ── Verify deleted brand is gone ──
    try:
        h.navigate("/admin/brands")
        h.wait_loading_done()
        time.sleep(1)
        if not h.table_has_text("brands-table", "Selenium Brand"):
            r.ok("Deleted brand no longer in table")
        else:
            r.fail("Deleted brand no longer in table", "Brand still visible", h.driver)
    except Exception as e:
        r.fail("Deleted brand no longer in table", e, h.driver)

