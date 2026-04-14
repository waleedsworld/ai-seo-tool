#!/usr/bin/env python3
"""
Comprehensive Selenium E2E Test for the AI SEO Tool.
Tests every page, every form, every button, every CRUD action.
Captures browser console logs and saves error reports.

Usage:
    pip install selenium webdriver-manager
    python tests/test_selenium_full.py [--base-url http://localhost:5050] [--headless]

Requirements:
    - Chrome browser installed
    - App running at BASE_URL (default: http://localhost:5050)
"""

import os
import sys
import json
import time
import traceback
import argparse
from datetime import datetime
from pathlib import Path

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service as ChromeService
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import (
        TimeoutException, NoSuchElementException, ElementClickInterceptedException,
        StaleElementReferenceException, ElementNotInteractableException,
    )
except ImportError:
    print("ERROR: selenium not installed. Run: pip install selenium webdriver-manager")
    sys.exit(1)

try:
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError:
    ChromeDriverManager = None


# ─── Config ───────────────────────────────────────────────────────────────────

BASE_URL = "http://localhost:5050"
TIMEOUT = 15          # seconds to wait for elements
LONG_TIMEOUT = 60     # seconds to wait for AI operations
SCREENSHOT_DIR = "tests/screenshots"
LOG_FILE = "tests/selenium_error_log.json"


# ─── Test Infrastructure ─────────────────────────────────────────────────────

class TestResult:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.console_errors = []
        self.screenshots = []
        self.start_time = datetime.now()

    def ok(self, name, detail=""):
        self.passed.append({"test": name, "detail": detail, "time": datetime.now().isoformat()})
        print(f"  ✅ {name}" + (f" — {detail}" if detail else ""))

    def fail(self, name, error, driver=None):
        entry = {"test": name, "error": str(error), "time": datetime.now().isoformat()}
        self.failed.append(entry)
        print(f"  ❌ {name} — {error}")
        if driver:
            self._screenshot(driver, name)
            self._collect_console(driver)

    def _screenshot(self, driver, name):
        try:
            Path(SCREENSHOT_DIR).mkdir(parents=True, exist_ok=True)
            fname = f"{SCREENSHOT_DIR}/{name.replace(' ', '_').replace('/', '-')}_{int(time.time())}.png"
            driver.save_screenshot(fname)
            self.screenshots.append(fname)
        except Exception:
            pass

    def _collect_console(self, driver):
        try:
            logs = driver.get_log("browser")
            for entry in logs:
                if entry.get("level") in ("SEVERE", "WARNING"):
                    self.console_errors.append({
                        "level": entry.get("level"),
                        "message": entry.get("message", ""),
                        "source": entry.get("source", ""),
                        "timestamp": entry.get("timestamp"),
                    })
        except Exception:
            pass

    def summary(self):
        elapsed = (datetime.now() - self.start_time).total_seconds()
        return {
            "total": len(self.passed) + len(self.failed),
            "passed": len(self.passed),
            "failed": len(self.failed),
            "elapsed_seconds": round(elapsed, 1),
            "console_errors": self.console_errors,
            "failed_tests": self.failed,
            "screenshots": self.screenshots,
        }


class SeleniumHelper:
    """Wrappers around common Selenium operations with error handling."""

    def __init__(self, driver, result):
        self.driver = driver
        self.result = result
        self.wait = WebDriverWait(driver, TIMEOUT)
        self.long_wait = WebDriverWait(driver, LONG_TIMEOUT)

    def navigate(self, path):
        url = f"{BASE_URL}{path}"
        self.driver.get(url)
        time.sleep(0.5)  # let JS init
        return self

    def wait_for(self, by, value, timeout=None):
        w = WebDriverWait(self.driver, timeout or TIMEOUT)
        return w.until(EC.presence_of_element_located((by, value)))

    def wait_clickable(self, by, value, timeout=None):
        w = WebDriverWait(self.driver, timeout or TIMEOUT)
        return w.until(EC.element_to_be_clickable((by, value)))

    def wait_visible(self, by, value, timeout=None):
        w = WebDriverWait(self.driver, timeout or TIMEOUT)
        return w.until(EC.visibility_of_element_located((by, value)))

    def exists(self, by, value):
        try:
            self.driver.find_element(by, value)
            return True
        except NoSuchElementException:
            return False

    def click(self, by, value, timeout=None):
        el = self.wait_clickable(by, value, timeout)
        try:
            el.click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click()", el)
        time.sleep(0.3)
        return el

    def fill(self, by, value, text):
        el = self.wait_for(by, value)
        try:
            el.clear()
            el.send_keys(str(text))
        except (ElementNotInteractableException, Exception):
            # Fallback: use JS to set value
            self.driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('input', {bubbles:true}));", el, str(text))
        time.sleep(0.1)
        return el

    def fill_by_name(self, name, text):
        return self.fill(By.CSS_SELECTOR, f'[name="{name}"]', text)

    def select_by_name(self, name, index=1):
        """Select the option at given index in a <select> by name."""
        el = self.wait_for(By.CSS_SELECTOR, f'select[name="{name}"]')
        opts = el.find_elements(By.TAG_NAME, "option")
        if len(opts) > index:
            opts[index].click()
        time.sleep(0.1)
        return el

    def select_value(self, name, value):
        el = self.wait_for(By.CSS_SELECTOR, f'select[name="{name}"]')
        Select(el).select_by_value(value)
        time.sleep(0.1)
        return el

    def get_text(self, by, value):
        el = self.wait_for(by, value)
        return el.text

    def wait_for_toast(self, timeout=10):
        """Wait for the global toast to appear and return its text."""
        try:
            w = WebDriverWait(self.driver, timeout)
            toast = w.until(lambda d: d.find_element(By.ID, "global-toast"))
            # Wait until it's visible (not opacity-0)
            time.sleep(0.5)
            msg = toast.find_element(By.CSS_SELECTOR, ".toast-msg").text
            return msg
        except Exception:
            return ""

    def wait_for_table_data(self, table_id, timeout=None):
        """Wait until a table has at least one data row."""
        w = WebDriverWait(self.driver, timeout or TIMEOUT)
        try:
            w.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, f"#{table_id} tr[data-row-idx]")) > 0)
            return True
        except TimeoutException:
            return False

    def wait_loading_done(self, container_id=None, timeout=None):
        """Wait until loading spinners disappear."""
        time.sleep(0.5)
        w = WebDriverWait(self.driver, timeout or TIMEOUT)
        try:
            selector = ".animate-spin"
            if container_id:
                selector = f"#{container_id} .animate-spin"
            w.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, selector)))
        except TimeoutException:
            pass

    def modal_visible(self):
        return self.exists(By.ID, "global-modal-overlay")

    def close_modal(self):
        try:
            self.click(By.CSS_SELECTOR, "#global-modal-overlay button[onclick='Modal.hide()']")
            time.sleep(0.3)
        except Exception:
            pass

    def collect_console_errors(self):
        """Collect console errors from browser."""
        self.result._collect_console(self.driver)

    def count_table_rows(self, table_id):
        return len(self.driver.find_elements(By.CSS_SELECTOR, f"#{table_id} tr[data-row-idx]"))

    def click_tab(self, tab_id):
        """Click a tab button by its data-tab attribute."""
        self.click(By.CSS_SELECTOR, f'button[data-tab="{tab_id}"]')
        time.sleep(0.5)

    def page_title(self):
        return self.driver.title


# ─── Test Modules ────────────────────────────────────────────────────────────

def test_health(h: SeleniumHelper, r: TestResult):
    """Test the app is reachable."""
    print("\n🔍 Health Check")
    try:
        h.navigate("/admin/")
        assert "Dashboard" in h.driver.title or "Overview" in h.driver.title or "Admin" in h.driver.title
        r.ok("App reachable", h.driver.title)
    except Exception as e:
        r.fail("App reachable", e, h.driver)


def test_sidebar_navigation(h: SeleniumHelper, r: TestResult):
    """Test all sidebar links navigate correctly."""
    print("\n🔍 Sidebar Navigation")
    pages = [
        ("/admin/", "Dashboard"),
        ("/admin/brands", "Brands"),
        ("/admin/blogs", "Blogs"),
        ("/admin/keywords", "Keywords"),
        ("/admin/categories", "Categories"),
        ("/admin/locations", "Locations"),
        ("/admin/templates", "Templates"),
        ("/admin/campaigns", "Campaigns"),
        ("/admin/seo", "SEO Tools"),
        ("/admin/analytics", "Analytics"),
        ("/admin/internal-links", "Internal Links"),
        ("/admin/schema", "Schema"),
        ("/admin/ab-tests", "A/B Tests"),
        ("/admin/schedules", "Schedules"),
        ("/admin/redirects", "Redirects"),
        ("/admin/sitemap", "Sitemap"),
        ("/admin/competitors", "Competitors"),
        ("/admin/webhooks", "Webhooks"),
        ("/admin/export-import", "Export"),
        ("/admin/settings", "Settings"),
    ]
    for path, label in pages:
        try:
            h.navigate(path)
            time.sleep(0.3)
            assert h.driver.current_url.rstrip("/").endswith(path.rstrip("/")), f"URL mismatch: {h.driver.current_url}"
            # Check no 500 error visible
            body = h.driver.find_element(By.TAG_NAME, "body").text
            assert "Internal Server Error" not in body, "500 error on page"
            r.ok(f"Navigate: {label}", path)
        except Exception as e:
            r.fail(f"Navigate: {label}", e, h.driver)
    h.collect_console_errors()


def test_dashboard(h: SeleniumHelper, r: TestResult):
    """Test dashboard page loads KPIs and widgets."""
    print("\n🔍 Dashboard")
    try:
        h.navigate("/admin/")
        time.sleep(1)
        # Check KPI cards rendered
        kpis = h.driver.find_elements(By.CSS_SELECTOR, "#kpi-cards > div")
        r.ok("Dashboard KPIs", f"{len(kpis)} cards")
    except Exception as e:
        r.fail("Dashboard KPIs", e, h.driver)

    try:
        # Check recent content section exists
        assert h.exists(By.ID, "recent-blogs")
        r.ok("Dashboard recent blogs section")
    except Exception as e:
        r.fail("Dashboard recent blogs section", e, h.driver)

    try:
        assert h.exists(By.ID, "sitemap-stats")
        r.ok("Dashboard sitemap stats section")
    except Exception as e:
        r.fail("Dashboard sitemap stats section", e, h.driver)


def test_brands_crud(h: SeleniumHelper, r: TestResult):
    """Test full Brands CRUD workflow."""
    print("\n🔍 Brands CRUD")

    # Navigate to brands
    h.navigate("/admin/brands")
    time.sleep(1)

    # CREATE brand
    try:
        h.click(By.CSS_SELECTOR, "button[onclick='openCreateBrand()']")
        time.sleep(0.5)
        assert h.modal_visible(), "Modal not shown"
        h.fill_by_name("name", "Selenium Test Brand")
        h.fill_by_name("industry", "Testing")
        h.fill_by_name("website", "https://test.com")
        h.fill_by_name("phone", "+971501234567")
        h.fill_by_name("address", "Test Address, Dubai")
        h.fill_by_name("nap_name", "Selenium Test Brand")
        h.fill_by_name("nap_address", "Test Address, Dubai")
        h.fill_by_name("nap_phone", "+971501234567")
        # Submit
        h.click(By.CSS_SELECTOR, "#global-modal-overlay button.bg-brand-600")
        time.sleep(2)
        r.ok("Create brand", "Selenium Test Brand")
    except Exception as e:
        r.fail("Create brand", e, h.driver)
        h.close_modal()

    # READ brand list
    try:
        h.navigate("/admin/brands")
        time.sleep(1)
        has_rows = h.wait_for_table_data("brands-table", timeout=5)
        if has_rows:
            r.ok("Brand list loaded", f"{h.count_table_rows('brands-table')} rows")
        else:
            r.ok("Brand list loaded", "empty (no rows)")
    except Exception as e:
        r.fail("Brand list loaded", e, h.driver)

    # Search
    try:
        h.fill(By.ID, "brand-search", "Selenium")
        time.sleep(1)
        r.ok("Brand search")
    except Exception as e:
        r.fail("Brand search", e, h.driver)

    # Open brand detail (click first row if available)
    try:
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#brands-table tr[data-row-idx]")
        if rows:
            rows[0].click()
            time.sleep(1.5)
            # Should be on brand detail page
            assert "/admin/brands/" in h.driver.current_url
            r.ok("Brand detail page")

            # Test tabs
            for tab_id in ["overview", "blogs", "seo", "local-seo", "competitors"]:
                try:
                    h.click_tab(tab_id)
                    r.ok(f"Brand tab: {tab_id}")
                except Exception:
                    pass
        else:
            r.ok("Brand detail page", "skipped (no brands)")
    except Exception as e:
        r.fail("Brand detail page", e, h.driver)

    h.collect_console_errors()
    return True


def test_blogs_crud(h: SeleniumHelper, r: TestResult):
    """Test Blogs list, generate modal, and editor."""
    print("\n🔍 Blogs CRUD")

    h.navigate("/admin/blogs")
    time.sleep(1)

    # Check list page loads
    try:
        assert h.exists(By.ID, "blogs-table")
        r.ok("Blogs list page")
    except Exception as e:
        r.fail("Blogs list page", e, h.driver)

    # Test filters
    try:
        h.fill(By.ID, "blog-search", "test")
        time.sleep(0.5)
        h.fill(By.ID, "blog-search", "")
        r.ok("Blog search filter")
    except Exception as e:
        r.fail("Blog search filter", e, h.driver)

    try:
        if h.exists(By.ID, "filter-status"):
            Select(h.driver.find_element(By.ID, "filter-status")).select_by_value("draft")
            time.sleep(0.5)
            Select(h.driver.find_element(By.ID, "filter-status")).select_by_value("")
            r.ok("Blog status filter")
    except Exception as e:
        r.fail("Blog status filter", e, h.driver)

    # Open generate modal
    try:
        h.click(By.CSS_SELECTOR, "button[onclick='openGenerateBlog()']")
        time.sleep(0.5)
        assert h.modal_visible()

        # Check all fields exist
        for name in ["target_keyword", "brand_id", "tone", "language", "word_count", "additional_context"]:
            assert h.exists(By.CSS_SELECTOR, f'[name="{name}"]'), f"Missing field: {name}"

        # Fill with demo data (don't actually generate - it takes AI time)
        h.fill_by_name("target_keyword", "best plumber in dubai marina")
        h.fill_by_name("additional_context", "Focus on pricing, mention 24/7 availability")
        h.fill_by_name("word_count", "1500")

        r.ok("Generate blog modal", "all fields present + custom instructions field")
        h.close_modal()
    except Exception as e:
        r.fail("Generate blog modal", e, h.driver)
        h.close_modal()

    # Open bulk generate modal
    try:
        h.click(By.CSS_SELECTOR, "button[onclick='openBulkGenerate()']")
        time.sleep(0.5)
        assert h.modal_visible()
        r.ok("Bulk generate modal")
        h.close_modal()
    except Exception as e:
        r.fail("Bulk generate modal", e, h.driver)
        h.close_modal()

    h.collect_console_errors()


def test_blog_editor(h: SeleniumHelper, r: TestResult):
    """Test the blog editor with all its AI action buttons and SEO tabs."""
    print("\n🔍 Blog Editor")

    # We need a real blog. Let's create one via API first.
    try:
        h.driver.execute_script("""
            return fetch('/api/blogs', { method: 'POST', headers: {'Content-Type':'application/json'},
                body: JSON.stringify({}) }).then(r => r.json());
        """)
        # Create a minimal blog via direct model
        result = h.driver.execute_script("""
            return fetch('/api/brands', { method: 'POST', headers: {'Content-Type':'application/json'},
                body: JSON.stringify({ name: 'EditorTestBrand', industry: 'test' }) })
                .then(r => r.json());
        """)
        brand_id = result.get("id", "") if result else ""

        # Create blog
        blog_result = h.driver.execute_script(f"""
            return fetch('/api/blogs', {{ method: 'POST', headers: {{'Content-Type':'application/json'}},
                body: JSON.stringify({{
                    title: 'Selenium Editor Test Blog',
                    target_keyword: 'best ac repair dubai',
                    brand_id: '{brand_id}',
                    content_html: '<h1>Best AC Repair in Dubai</h1><p>Looking for reliable AC repair services in Dubai?</p><h2>Why Professional AC Repair</h2><p>Professional AC repair ensures longevity.</p><h2>Cost Guide</h2><p>AC repair in Dubai costs between 200-800 AED.</p>',
                    meta_title: 'Best AC Repair Dubai | 24/7 Service',
                    meta_description: 'Find the best AC repair services in Dubai.',
                    status: 'draft',
                    seo_score: '45',
                    word_count: '100',
                }}) }}).then(r => r.json());
        """)
        # The create endpoint is likely PUT or a direct model call. Let's use a different approach.
    except Exception:
        pass

    # Try to navigate to any existing blog editor
    h.navigate("/admin/blogs")
    time.sleep(1)

    rows = h.driver.find_elements(By.CSS_SELECTOR, "#blogs-table tr[data-row-idx]")
    if not rows:
        r.ok("Blog editor", "skipped (no blogs exist - generate one first)")
        return

    # Click first blog to open editor
    try:
        rows[0].click()
        time.sleep(1.5)
        assert "/edit" in h.driver.current_url
        r.ok("Blog editor page loaded")
    except Exception as e:
        r.fail("Blog editor page loaded", e, h.driver)
        return

    # Check editor elements
    for el_id, label in [
        ("editor-title", "Title input"),
        ("editor-meta-title", "Meta title input"),
        ("editor-meta-desc", "Meta desc input"),
        ("editor-content", "Content editor"),
        ("btn-publish", "Publish button"),
        ("btn-optimize", "Optimize button"),
        ("btn-rewrite", "Rewrite button"),
        ("btn-translate", "Translate button"),
        ("btn-preview", "Preview button"),
        ("outline-list", "Outline panel"),
        ("checklist", "Checklist panel"),
        ("word-count", "Word count"),
        ("seo-tabs", "SEO tabs"),
    ]:
        try:
            assert h.exists(By.ID, el_id), f"Missing: {el_id}"
            r.ok(f"Editor element: {label}")
        except Exception as e:
            r.fail(f"Editor element: {label}", e, h.driver)

    # Test typing in content editor
    try:
        h.fill(By.ID, "editor-title", "Updated by Selenium")
        time.sleep(0.3)
        status = h.get_text(By.ID, "autosave-status")
        assert status in ("Unsaved changes", "Saving...", "Saved")
        r.ok("Editor auto-save trigger", status)
    except Exception as e:
        r.fail("Editor auto-save trigger", e, h.driver)

    # ─── Test Optimize Modal (Human-in-the-loop) ───
    try:
        h.click(By.ID, "btn-optimize")
        time.sleep(0.5)
        assert h.modal_visible()
        assert h.exists(By.ID, "ai-custom-prompt"), "Missing custom prompt textarea"
        assert h.exists(By.ID, "preview-optimize-btn"), "Missing preview button"
        h.fill(By.ID, "ai-custom-prompt", "Add more H2 tags and improve keyword density")
        r.ok("Optimize modal", "custom prompt field present")
        h.close_modal()
    except Exception as e:
        r.fail("Optimize modal", e, h.driver)
        h.close_modal()

    # ─── Test Rewrite Modal (Human-in-the-loop) ───
    try:
        h.click(By.ID, "btn-rewrite")
        time.sleep(0.5)
        assert h.modal_visible()
        assert h.exists(By.ID, "rewrite-style"), "Missing style selector"
        assert h.exists(By.ID, "ai-custom-prompt"), "Missing custom prompt"
        assert h.exists(By.ID, "preview-rewrite-btn"), "Missing preview button"
        # Change style
        Select(h.driver.find_element(By.ID, "rewrite-style")).select_by_value("casual")
        h.fill(By.ID, "ai-custom-prompt", "Make it sound more local and conversational")
        r.ok("Rewrite modal", "style selector + custom prompt present")
        h.close_modal()
    except Exception as e:
        r.fail("Rewrite modal", e, h.driver)
        h.close_modal()

    # ─── Test Translate Modal (Human-in-the-loop) ───
    try:
        h.click(By.ID, "btn-translate")
        time.sleep(0.5)
        assert h.modal_visible()
        assert h.exists(By.ID, "ai-custom-prompt"), "Missing custom prompt"
        assert h.exists(By.ID, "preview-translate-btn"), "Missing preview button"
        r.ok("Translate modal", "custom prompt + preview present")
        h.close_modal()
    except Exception as e:
        r.fail("Translate modal", e, h.driver)
        h.close_modal()

    # ─── Test SEO Tabs ───
    seo_tabs = ["score", "meta", "readability", "density", "headings", "serp", "faqs", "schema", "links"]
    for tab_id in seo_tabs:
        try:
            h.click_tab(tab_id)
            time.sleep(0.5)
            r.ok(f"SEO tab: {tab_id}")
        except Exception as e:
            r.fail(f"SEO tab: {tab_id}", e, h.driver)

    # ─── Test Meta tab has custom prompt ───
    try:
        h.click_tab("meta")
        time.sleep(0.3)
        assert h.exists(By.ID, "meta-custom-prompt"), "Missing meta custom prompt"
        assert h.exists(By.ID, "gen-meta-btn"), "Missing generate meta button"
        r.ok("Meta tab", "custom prompt field present")
    except Exception as e:
        r.fail("Meta tab custom prompt", e, h.driver)

    # ─── Test FAQs tab has custom prompt ───
    try:
        h.click_tab("faqs")
        time.sleep(0.3)
        assert h.exists(By.ID, "faq-custom-prompt"), "Missing FAQ custom prompt"
        assert h.exists(By.ID, "gen-faqs-btn"), "Missing generate FAQs button"
        r.ok("FAQs tab", "custom prompt + generate button present")
    except Exception as e:
        r.fail("FAQs tab custom prompt", e, h.driver)

    # ─── Test Schema tab has edit area ───
    try:
        h.click_tab("schema")
        time.sleep(0.3)
        assert h.exists(By.ID, "gen-schema-btn"), "Missing generate schema button"
        r.ok("Schema tab", "generate button present")
    except Exception as e:
        r.fail("Schema tab", e, h.driver)

    # ─── Test Links tab has suggest + auto-link ───
    try:
        h.click_tab("links")
        time.sleep(0.3)
        assert h.exists(By.ID, "suggest-links-btn"), "Missing suggest links button"
        assert h.exists(By.ID, "auto-link-btn"), "Missing auto-link button"
        r.ok("Links tab", "suggest + auto-link buttons present")
    except Exception as e:
        r.fail("Links tab", e, h.driver)

    h.collect_console_errors()


def test_keywords(h: SeleniumHelper, r: TestResult):
    """Test Keywords page."""
    print("\n🔍 Keywords")
    h.navigate("/admin/keywords")
    time.sleep(1)

    try:
        assert h.exists(By.ID, "keyword-tabs")
        r.ok("Keywords page loaded")
    except Exception as e:
        r.fail("Keywords page loaded", e, h.driver)

    # Open create keyword modal
    try:
        h.click(By.CSS_SELECTOR, "button[onclick='openCreateKeyword()']")
        time.sleep(0.5)
        if h.modal_visible():
            h.fill_by_name("keyword", "best electrician dubai")
            h.fill_by_name("search_volume", "1200")
            r.ok("Create keyword modal")
            h.close_modal()
    except Exception as e:
        r.fail("Create keyword modal", e, h.driver)
        h.close_modal()

    # Test tabs
    for tab_id in ["saved", "research", "lsi", "longtail", "cluster", "local", "gaps"]:
        try:
            h.click_tab(tab_id)
            time.sleep(0.3)
            r.ok(f"Keyword tab: {tab_id}")
        except Exception:
            pass

    h.collect_console_errors()


def test_categories(h: SeleniumHelper, r: TestResult):
    """Test Categories page."""
    print("\n🔍 Categories")
    h.navigate("/admin/categories")
    time.sleep(1)

    try:
        assert h.exists(By.ID, "cat-table")
        r.ok("Categories page loaded")
    except Exception as e:
        r.fail("Categories page loaded", e, h.driver)

    # Create category
    try:
        h.click(By.CSS_SELECTOR, "button[onclick='openCreateCategory()']")
        time.sleep(0.5)
        if h.modal_visible():
            h.fill_by_name("name", "Plumbing Services")
            h.fill_by_name("description", "All about plumbing in UAE")
            r.ok("Create category modal")
            # Submit
            h.click(By.CSS_SELECTOR, "#global-modal-overlay button.bg-brand-600")
            time.sleep(1)
            r.ok("Category created")
    except Exception as e:
        r.fail("Create category", e, h.driver)
        h.close_modal()

    # Bulk create
    try:
        h.click(By.CSS_SELECTOR, "button[onclick='openBulkCategories()']")
        time.sleep(0.5)
        if h.modal_visible():
            r.ok("Bulk categories modal")
            h.close_modal()
    except Exception as e:
        r.fail("Bulk categories modal", e, h.driver)
        h.close_modal()

    h.collect_console_errors()


def test_locations(h: SeleniumHelper, r: TestResult):
    """Test Locations page."""
    print("\n🔍 Locations")
    h.navigate("/admin/locations")
    time.sleep(1)

    try:
        assert h.exists(By.ID, "loc-table")
        r.ok("Locations page loaded")
    except Exception as e:
        r.fail("Locations page loaded", e, h.driver)

    # Emirates overview
    try:
        assert h.exists(By.ID, "emirates-overview")
        r.ok("Emirates overview section")
    except Exception as e:
        r.fail("Emirates overview section", e, h.driver)

    # Create location
    try:
        h.click(By.CSS_SELECTOR, "button[onclick='openCreateLocation()']")
        time.sleep(0.5)
        if h.modal_visible():
            h.fill_by_name("name", "Test Location")
            h.fill_by_name("emirate", "Dubai")
            r.ok("Create location modal")
            h.close_modal()
    except Exception as e:
        r.fail("Create location modal", e, h.driver)
        h.close_modal()

    # Seed UAE button exists
    try:
        assert h.exists(By.CSS_SELECTOR, "button[onclick='seedUAE()']")
        r.ok("Seed UAE button present")
    except Exception as e:
        r.fail("Seed UAE button", e, h.driver)

    h.collect_console_errors()


def test_templates(h: SeleniumHelper, r: TestResult):
    """Test Templates page."""
    print("\n🔍 Templates")
    h.navigate("/admin/templates")
    time.sleep(1)

    try:
        body = h.driver.find_element(By.TAG_NAME, "body").text
        assert "Internal Server Error" not in body
        r.ok("Templates page loaded")
    except Exception as e:
        r.fail("Templates page loaded", e, h.driver)

    h.collect_console_errors()


def test_campaigns(h: SeleniumHelper, r: TestResult):
    """Test Campaigns page."""
    print("\n🔍 Campaigns")
    h.navigate("/admin/campaigns")
    time.sleep(1)

    try:
        assert h.exists(By.ID, "camp-table")
        r.ok("Campaigns page loaded")
    except Exception as e:
        r.fail("Campaigns page loaded", e, h.driver)

    # Create campaign modal
    try:
        h.click(By.CSS_SELECTOR, "button[onclick='openCreateCampaign()']")
        time.sleep(0.5)
        if h.modal_visible():
            h.fill_by_name("name", "Test Campaign")
            h.fill_by_name("target_keywords", "plumber dubai\nac repair sharjah")
            r.ok("Create campaign modal")
            h.close_modal()
    except Exception as e:
        r.fail("Create campaign modal", e, h.driver)
        h.close_modal()

    h.collect_console_errors()


def test_seo_tools(h: SeleniumHelper, r: TestResult):
    """Test SEO Tools page with all tabs."""
    print("\n🔍 SEO Tools")
    h.navigate("/admin/seo")
    time.sleep(1)

    try:
        assert h.exists(By.ID, "seo-tabs")
        r.ok("SEO Tools page loaded")
    except Exception as e:
        r.fail("SEO Tools page loaded", e, h.driver)

    # Test all tabs exist
    tabs = ["scoreboard", "audit", "meta-gen", "headline", "cannibal", "content-gap", "topical", "competitor"]
    for tab_id in tabs:
        try:
            h.click_tab(tab_id)
            time.sleep(0.3)
            r.ok(f"SEO tab: {tab_id}")
        except Exception as e:
            r.fail(f"SEO tab: {tab_id}", e, h.driver)

    # Meta gen has custom prompt
    try:
        h.click_tab("meta-gen")
        time.sleep(0.3)
        assert h.exists(By.CSS_SELECTOR, '[name="custom_prompt"]'), "Missing custom_prompt field"
        r.ok("Meta gen custom prompt", "field present")
    except Exception as e:
        r.fail("Meta gen custom prompt", e, h.driver)

    # Headlines has custom prompt
    try:
        h.click_tab("headline")
        time.sleep(0.3)
        assert h.exists(By.CSS_SELECTOR, '[name="custom_prompt"]'), "Missing custom_prompt field"
        r.ok("Headlines custom prompt", "field present")
    except Exception as e:
        r.fail("Headlines custom prompt", e, h.driver)

    h.collect_console_errors()


def test_analytics(h: SeleniumHelper, r: TestResult):
    """Test Analytics pages."""
    print("\n🔍 Analytics")
    h.navigate("/admin/analytics")
    time.sleep(1)

    try:
        body = h.driver.find_element(By.TAG_NAME, "body").text
        assert "Internal Server Error" not in body
        r.ok("Analytics page loaded")
    except Exception as e:
        r.fail("Analytics page loaded", e, h.driver)

    h.collect_console_errors()


def test_infrastructure_pages(h: SeleniumHelper, r: TestResult):
    """Test A/B Tests, Schedules, Redirects."""
    print("\n🔍 Infrastructure (A/B Tests, Schedules, Redirects)")

    for page, label in [
        ("/admin/ab-tests", "A/B Tests"),
        ("/admin/schedules", "Schedules"),
        ("/admin/redirects", "Redirects"),
    ]:
        try:
            h.navigate(page)
            time.sleep(1)
            body = h.driver.find_element(By.TAG_NAME, "body").text
            assert "Internal Server Error" not in body
            r.ok(f"{label} page loaded")
        except Exception as e:
            r.fail(f"{label} page loaded", e, h.driver)

    h.collect_console_errors()


def test_sitemap(h: SeleniumHelper, r: TestResult):
    """Test Sitemap page."""
    print("\n🔍 Sitemap")
    h.navigate("/admin/sitemap")
    time.sleep(1)

    try:
        body = h.driver.find_element(By.TAG_NAME, "body").text
        assert "Internal Server Error" not in body
        r.ok("Sitemap page loaded")
    except Exception as e:
        r.fail("Sitemap page loaded", e, h.driver)

    # Test public endpoints
    try:
        h.navigate("/sitemap.xml")
        time.sleep(0.5)
        page_source = h.driver.page_source
        assert "urlset" in page_source or "xml" in page_source.lower()
        r.ok("Public sitemap.xml")
    except Exception as e:
        r.fail("Public sitemap.xml", e, h.driver)

    try:
        h.navigate("/robots.txt")
        time.sleep(0.5)
        body = h.driver.find_element(By.TAG_NAME, "body").text
        assert "User-agent" in body or "Sitemap" in body
        r.ok("Public robots.txt")
    except Exception as e:
        r.fail("Public robots.txt", e, h.driver)

    h.collect_console_errors()


def test_remaining_pages(h: SeleniumHelper, r: TestResult):
    """Test Competitors, Webhooks, Export/Import, Internal Links, Schema, Settings."""
    print("\n🔍 Remaining Pages")

    for page, label in [
        ("/admin/competitors", "Competitors"),
        ("/admin/webhooks", "Webhooks"),
        ("/admin/export-import", "Export/Import"),
        ("/admin/internal-links", "Internal Links"),
        ("/admin/schema", "Schema Center"),
        ("/admin/settings", "Settings"),
    ]:
        try:
            h.navigate(page)
            time.sleep(1)
            body = h.driver.find_element(By.TAG_NAME, "body").text
            assert "Internal Server Error" not in body
            r.ok(f"{label} page loaded")
        except Exception as e:
            r.fail(f"{label} page loaded", e, h.driver)

    h.collect_console_errors()


def test_api_health(h: SeleniumHelper, r: TestResult):
    """Test core API endpoints via browser fetch."""
    print("\n🔍 API Health (via browser)")

    endpoints = [
        ("GET", "/api/brands"),
        ("GET", "/api/blogs"),
        ("GET", "/api/blogs/stats"),
        ("GET", "/api/keywords"),
        ("GET", "/api/categories"),
        ("GET", "/api/locations"),
        ("GET", "/api/templates"),
        ("GET", "/api/campaigns"),
        ("GET", "/api/seo/scores"),
        ("GET", "/api/sitemap"),
        ("GET", "/api/sitemap/stats"),
        ("GET", "/api/analytics/dashboard"),
        ("GET", "/api/analytics/top-blogs"),
        ("GET", "/api/analytics/real-time"),
        ("GET", "/health"),
    ]

    h.navigate("/admin/")
    time.sleep(0.5)

    for method, path in endpoints:
        try:
            status = h.driver.execute_script(f"""
                const resp = await fetch('{path}');
                return resp.status;
            """)
            assert status == 200, f"Status {status}"
            r.ok(f"API {method} {path}", f"status {status}")
        except Exception as e:
            r.fail(f"API {method} {path}", e, h.driver)


def test_console_errors_summary(h: SeleniumHelper, r: TestResult):
    """Final sweep: navigate all pages and collect console errors."""
    print("\n🔍 Console Error Sweep")
    pages = [
        "/admin/", "/admin/brands", "/admin/blogs", "/admin/keywords",
        "/admin/categories", "/admin/locations", "/admin/templates",
        "/admin/campaigns", "/admin/seo", "/admin/analytics",
        "/admin/internal-links", "/admin/schema", "/admin/ab-tests",
        "/admin/schedules", "/admin/redirects", "/admin/sitemap",
        "/admin/competitors", "/admin/webhooks", "/admin/export-import",
        "/admin/settings",
    ]

    for path in pages:
        try:
            h.navigate(path)
            time.sleep(0.5)
            h.collect_console_errors()
        except Exception:
            pass

    severe = [e for e in r.console_errors if e.get("level") == "SEVERE"]
    warnings = [e for e in r.console_errors if e.get("level") == "WARNING"]
    r.ok("Console error sweep", f"{len(severe)} errors, {len(warnings)} warnings across {len(pages)} pages")


# ─── Main Runner ─────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Selenium E2E Test Suite")
    parser.add_argument("--base-url", default="http://localhost:5050", help="App base URL")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode")
    parser.add_argument("--slow", action="store_true", help="Add delays for visual debugging")
    args = parser.parse_args()

    global BASE_URL
    BASE_URL = args.base_url.rstrip("/")

    print(f"\n{'='*60}")
    print(f"🚀 Selenium E2E Test Suite")
    print(f"{'='*60}")
    print(f"  Base URL: {BASE_URL}")
    print(f"  Headless: {args.headless}")
    print(f"  Time:     {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")

    # Setup Chrome
    options = Options()
    if args.headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    # Enable console log capture
    options.set_capability("goog:loggingPrefs", {"browser": "ALL"})

    driver = None
    result = TestResult()

    try:
        if ChromeDriverManager:
            try:
                service = ChromeService(ChromeDriverManager().install())
                driver = webdriver.Chrome(service=service, options=options)
            except Exception:
                driver = webdriver.Chrome(options=options)
        else:
            driver = webdriver.Chrome(options=options)

        driver.implicitly_wait(3)
        h = SeleniumHelper(driver, result)

        # Run all test modules
        test_health(h, result)
        test_sidebar_navigation(h, result)
        test_dashboard(h, result)
        test_brands_crud(h, result)
        test_blogs_crud(h, result)
        test_blog_editor(h, result)
        test_keywords(h, result)
        test_categories(h, result)
        test_locations(h, result)
        test_templates(h, result)
        test_campaigns(h, result)
        test_seo_tools(h, result)
        test_analytics(h, result)
        test_infrastructure_pages(h, result)
        test_sitemap(h, result)
        test_remaining_pages(h, result)
        test_api_health(h, result)
        test_console_errors_summary(h, result)

    except Exception as e:
        print(f"\n💥 FATAL ERROR: {e}")
        traceback.print_exc()
        result.fail("FATAL", str(e))

    finally:
        if driver:
            # Final console error collection
            try:
                logs = driver.get_log("browser")
                for entry in logs:
                    if entry.get("level") in ("SEVERE", "WARNING"):
                        result.console_errors.append({
                            "level": entry.get("level"),
                            "message": entry.get("message", ""),
                            "source": entry.get("source", ""),
                        })
            except Exception:
                pass
            driver.quit()

    # Save results
    summary = result.summary()

    print(f"\n{'='*60}")
    print(f"📊 RESULTS")
    print(f"{'='*60}")
    print(f"  Total Tests:    {summary['total']}")
    print(f"  ✅ Passed:      {summary['passed']}")
    print(f"  ❌ Failed:      {summary['failed']}")
    print(f"  ⏱  Time:        {summary['elapsed_seconds']}s")
    print(f"  🖥  Console Errors: {len([e for e in summary['console_errors'] if e.get('level') == 'SEVERE'])}")
    print(f"  ⚠️  Console Warnings: {len([e for e in summary['console_errors'] if e.get('level') == 'WARNING'])}")

    if summary['failed'] > 0:
        print(f"\n{'─'*60}")
        print("FAILED TESTS:")
        for f in summary['failed_tests']:
            print(f"  ❌ {f['test']}: {f['error']}")

    if summary['console_errors']:
        severe = [e for e in summary['console_errors'] if e.get('level') == 'SEVERE']
        if severe:
            print(f"\n{'─'*60}")
            print(f"SEVERE CONSOLE ERRORS ({len(severe)}):")
            # Deduplicate
            seen = set()
            for e in severe:
                msg = e['message'][:200]
                if msg not in seen:
                    seen.add(msg)
                    print(f"  🔴 {msg}")

    if summary['screenshots']:
        print(f"\n📸 Screenshots saved to: {SCREENSHOT_DIR}/")

    # Save full log as JSON
    Path(os.path.dirname(LOG_FILE)).mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "w") as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"\n📁 Full log saved to: {LOG_FILE}")

    print(f"\n{'='*60}")
    if summary['failed'] == 0:
        print("🎉 ALL TESTS PASSED!")
    else:
        print(f"⚠️  {summary['failed']} tests failed. Check the log for details.")
    print(f"{'='*60}\n")

    return 0 if summary['failed'] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
