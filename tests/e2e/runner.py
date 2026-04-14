#!/usr/bin/env python3
"""
Comprehensive E2E test runner for the SEO Blog Admin Dashboard.
Orchestrates all test modules in the correct order.

Usage:
    python -m tests.e2e.runner              # headed mode
    python -m tests.e2e.runner --headless   # headless mode
    python -m tests.e2e.runner --record     # record video
    python -m tests.e2e.runner --help
"""

import sys
import os
import json
import time
import glob
import argparse
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

from tests.e2e.helpers import (
    TestResult, SeleniumHelper, set_base_url, set_recorder,
    LOG_FILE, SCREENSHOT_DIR,
)
from tests.e2e.setup import seed_test_data
from tests.e2e.test_brands import run_brand_tests
from tests.e2e.test_entities import (
    run_category_tests, run_location_tests,
    run_keyword_tests, run_template_tests,
)
from tests.e2e.test_blogs import (
    run_blog_list_tests, run_blog_editor_tests,
    run_blog_ai_tests, run_blog_public_page_test, run_blog_actions_tests,
)
from tests.e2e.test_seo import run_seo_tools_tests
from tests.e2e.test_infra import (
    run_campaign_tests, run_ab_test_tests,
    run_schedule_tests, run_redirect_tests, run_webhook_tests,
)
from tests.e2e.test_remaining import (
    run_dashboard_tests, run_analytics_tests,
    run_schema_tests, run_internal_links_tests,
    run_competitor_tests, run_sitemap_tests,
    run_export_import_tests, run_settings_tests,
)
from tests.e2e.test_integration import (
    run_api_health_checks, run_navigation_tests,
    run_keyboard_shortcut_test, run_modal_guard_test,
    run_full_flow_test,
)


def create_driver(headless=False):
    """Create Chrome WebDriver."""
    opts = Options()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1440,900")
    opts.add_argument("--disable-gpu")
    opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    try:
        driver = webdriver.Chrome(options=opts)
    except Exception:
        # Try with explicit service
        driver = webdriver.Chrome(options=opts, service=Service())
    driver.implicitly_wait(3)
    return driver


def main():
    parser = argparse.ArgumentParser(description="Comprehensive E2E Selenium Test Suite")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode")
    parser.add_argument("--base-url", default="http://localhost:5051", help="Base URL")
    parser.add_argument("--skip-ai", action="store_true", help="Skip AI-dependent tests (blog gen)")
    parser.add_argument("--record", action="store_true", help="Record browser video with element highlights")
    parser.add_argument("--fps", type=int, default=4, help="Video FPS (default: 4)")
    parser.add_argument("--phase", type=str, default="all",
                        help="Run specific phase: setup,brands,entities,blogs,seo,infra,remaining,integration,all")
    args = parser.parse_args()

    set_base_url(args.base_url)

    # ── Clean old screenshots ──
    for old_ss in glob.glob(f"{SCREENSHOT_DIR}/*.png"):
        try:
            os.remove(old_ss)
        except Exception:
            pass

    print("=" * 70)
    print(f"  🧪 COMPREHENSIVE E2E TEST SUITE")
    print(f"  Base URL: {args.base_url}")
    print(f"  Headless: {args.headless}")
    print(f"  Record:   {args.record}")
    print(f"  Phase:    {args.phase}")
    print(f"  Started:  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    driver = create_driver(headless=args.headless)
    result = TestResult()
    h = SeleniumHelper(driver, result)
    ids = {}

    # ── Setup recorder if --record ──
    recorder = None
    if args.record:
        from tests.e2e.recorder import VideoRecorder
        recorder = VideoRecorder(driver, fps=args.fps)
        set_recorder(recorder)
        print(f"\n  🎬 Video recording enabled @ {args.fps} FPS")

    try:
        # ── Verify server is up ──
        print("\n── Server Check ────────────────────────────────────")
        try:
            h.navigate("/health")
            time.sleep(1)
            body = driver.find_element_by_tag_name("body").text if hasattr(driver, "find_element_by_tag_name") else driver.find_element("tag name", "body").text
            if "status" in body.lower() or "ok" in body.lower() or len(body) > 2:
                result.ok("Server is running", body[:100])
            else:
                result.fail("Server is running", f"Unexpected response: {body[:100]}", driver)
                return
        except Exception as e:
            result.fail("Server is running", str(e), driver)
            print("\n🔴 Server is not running! Start it first: python app.py")
            return

        phases = args.phase.lower().split(",") if args.phase != "all" else [
            "setup", "dashboard", "brands", "entities", "blogs",
            "seo", "infra", "remaining", "integration",
        ]

        # ── Start recording ──
        if recorder:
            recorder.title_card(
                "AI SEO Tool — E2E Test Suite",
                f"Automated browser testing  •  {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                duration=8,
            )
            recorder.start()

        # ── Phase: Setup ──
        if "setup" in phases:
            if recorder:
                recorder.title_card("Phase 0: Setup", "Seeding brands, categories, locations, keywords, templates...", duration=5)
            ids = seed_test_data(h, result)

        # ── Phase: Dashboard ──
        if "dashboard" in phases:
            if recorder:
                recorder.title_card("Phase 1: Dashboard", "Testing global overview, KPIs, charts, and quick actions", duration=6)
            run_dashboard_tests(h, result, ids)

        # ── Phase: Brands ──
        if "brands" in phases:
            if recorder:
                recorder.title_card("Phase 2: Brands", "CRUD operations, brand detail tabs, SEO & Local SEO", duration=6)
            run_brand_tests(h, result, ids)

        # ── Phase: Entities ──
        if "entities" in phases:
            if recorder:
                recorder.title_card("Phase 3: Entities", "Categories, Locations, Keywords, and Templates CRUD", duration=6)
            run_category_tests(h, result, ids)
            run_location_tests(h, result, ids)
            run_keyword_tests(h, result, ids)
            run_template_tests(h, result, ids)

        # ── Phase: Blogs ──
        if "blogs" in phases:
            if args.skip_ai:
                if recorder:
                    recorder.title_card("Phase 4: Blogs (Skip AI)", "Blog editor, public page, and actions (AI generation skipped)", duration=6)
                print("\n── Skipping AI blog generation (--skip-ai) ────────")
                try:
                    from models.blog import Blog
                    from utils.slug import generate_slug
                    brand_id = ids.get("brand_id", "")
                    record = Blog.create({
                        "title": "Test Plumber Blog (No AI)",
                        "slug": generate_slug("Test Plumber Blog No AI"),
                        "target_keyword": "plumber dubai",
                        "brand_id": brand_id,
                        "category_id": ids.get("category_id", ""),
                        "location_id": ids.get("location_id", ""),
                        "content_html": "<h1>Test Plumber Blog</h1><p>This is a test blog created without AI for Selenium testing.</p><h2>Services</h2><p>We offer emergency plumbing in Dubai.</p>",
                        "meta_title": "Test Plumber Blog - Best Plumber Dubai",
                        "meta_description": "Test plumber blog for selenium testing.",
                        "status": "draft",
                        "language": "en",
                        "word_count": "25",
                        "seo_score": "45",
                        "views": "0",
                    })
                    blog_id = record["id"]
                    ids["blog_id"] = blog_id
                    result.ok("Create blog directly (skip-ai)", f"id={blog_id}")
                except Exception as e:
                    result.fail("Create blog directly", str(e), driver)

                run_blog_editor_tests(h, result, ids)
                run_blog_public_page_test(h, result, ids)
                run_blog_actions_tests(h, result, ids)
            else:
                if recorder:
                    recorder.title_card("Phase 4: Blog Generation", "AI-powered blog creation with keyword targeting", duration=6)
                run_blog_list_tests(h, result, ids)

                if recorder:
                    recorder.title_card("Phase 4b: Blog Editor", "Editing content, meta, SEO tabs, and checklist", duration=5)
                run_blog_editor_tests(h, result, ids)

                if recorder:
                    recorder.title_card("Phase 4c: AI Features", "Optimize, Rewrite, Translate, FAQ, Schema, Meta, Internal Links", duration=6)
                run_blog_ai_tests(h, result, ids)

                if recorder:
                    recorder.title_card("Phase 4d: Public Page & Actions", "Public blog rendering, publish, delete", duration=5)
                run_blog_public_page_test(h, result, ids)
                run_blog_actions_tests(h, result, ids)

        # ── Phase: SEO ──
        if "seo" in phases:
            if recorder:
                recorder.title_card("Phase 5: SEO Tools", "Scoreboard, Meta Generator, Headlines, Cannibalization, Content Gap, Topical Map", duration=6)
            run_seo_tools_tests(h, result, ids)

        # ── Phase: Infrastructure ──
        if "infra" in phases:
            if recorder:
                recorder.title_card("Phase 6: Infrastructure", "Campaigns, A/B Tests, Schedules, Redirects, Webhooks", duration=6)
            run_campaign_tests(h, result, ids)
            run_ab_test_tests(h, result, ids)
            run_schedule_tests(h, result, ids)
            run_redirect_tests(h, result, ids)
            run_webhook_tests(h, result, ids)

        # ── Phase: Remaining pages ──
        if "remaining" in phases:
            if recorder:
                recorder.title_card("Phase 7: Remaining Pages", "Analytics, Schema, Internal Links, Competitors, Sitemap, Export/Import, Settings", duration=6)
            run_analytics_tests(h, result, ids)
            run_schema_tests(h, result, ids)
            run_internal_links_tests(h, result, ids)
            run_competitor_tests(h, result, ids)
            run_sitemap_tests(h, result, ids)
            run_export_import_tests(h, result, ids)
            run_settings_tests(h, result, ids)

        # ── Phase: Integration ──
        if "integration" in phases:
            if recorder:
                recorder.title_card("Phase 8: Integration Tests", "API health checks, navigation, keyboard shortcuts, full flow", duration=6)
            run_api_health_checks(h, result, ids)
            run_navigation_tests(h, result, ids)
            run_keyboard_shortcut_test(h, result, ids)
            run_modal_guard_test(h, result, ids)
            run_full_flow_test(h, result, ids)

        # ── Collect final console errors ──
        h.collect_console_errors()

    except KeyboardInterrupt:
        print("\n⚠️  Test interrupted by user")
    except Exception as e:
        result.fail("UNHANDLED EXCEPTION", str(e), driver)
    finally:
        # ── Stop recording + compile ──
        if recorder:
            recorder.stop()
            # Add results title card
            summary_preview = result.summary()
            status_emoji = "✅" if summary_preview["failed"] == 0 else "❌"
            recorder.title_card(
                f"{status_emoji} Test Results",
                f"Passed: {summary_preview['passed']}  |  Failed: {summary_preview['failed']}  |  Total: {summary_preview['total']}",
                duration=8,
            )
            video_path = recorder.compile()
            if video_path:
                print(f"\n  🎬 Video saved: {video_path}")
        driver.quit()

    # ── Summary ──
    summary = result.summary()
    print("\n" + "=" * 70)
    print(f"  📊 TEST RESULTS")
    print(f"  Total:    {summary['total']}")
    print(f"  ✅ Passed: {summary['passed']}")
    print(f"  ❌ Failed: {summary['failed']}")
    print(f"  ⏱  Time:   {summary['elapsed_seconds']}s")
    print("=" * 70)

    if summary["failed_tests"]:
        print(f"\n  🔴 FAILED TESTS ({summary['failed']}):")
        for ft in summary["failed_tests"]:
            print(f"    • {ft['test']} — {ft['error'][:120]}")

    if summary["console_errors"]:
        print(f"\n  ⚠️  Console errors: {len(summary['console_errors'])}")
        for ce in summary["console_errors"][:10]:
            print(f"    [{ce['level']}] {ce['message'][:120]}")

    if summary["screenshots"]:
        print(f"\n  📸 Screenshots: {len(summary['screenshots'])}")
        for ss in summary["screenshots"][:5]:
            print(f"    • {ss}")

    # ── Save report ──
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, "w") as f:
            json.dump(summary, f, indent=2, default=str)
        print(f"\n  📄 Full report saved to: {LOG_FILE}")
    except Exception as e:
        print(f"\n  ⚠️  Could not save report: {e}")

    # Exit code
    sys.exit(0 if summary["failed"] == 0 else 1)


if __name__ == "__main__":
    main()
