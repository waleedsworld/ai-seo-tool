"""
Test script for LLM providers and Firecrawl.
Tests Kiro (Anthropic-compatible), OpenAI, and Firecrawl in order.
Run: python tests/test_providers.py
"""

import os
import sys
import json
import time
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config


def test_kiro():
    """Test Kiro API (Anthropic-compatible endpoint)"""
    print("\n" + "=" * 60)
    print("TESTING KIRO (Anthropic-compatible)")
    print("=" * 60)

    if not Config.KIRO_API_KEY:
        print("[SKIP] KIRO_API_KEY not set")
        return False

    url = f"{Config.KIRO_BASE_URL}/messages"
    headers = {
        "Content-Type": "application/json",
        "x-api-key": Config.KIRO_API_KEY,
        "anthropic-version": "2023-06-01",
    }
    payload = {
        "model": Config.KIRO_MODEL,
        "max_tokens": 256,
        "messages": [
            {
                "role": "user",
                "content": "Say 'Kiro test OK' and nothing else.",
            }
        ],
    }

    try:
        start = time.time()
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        elapsed = time.time() - start

        if resp.status_code == 200:
            data = resp.json()
            content = ""
            for block in data.get("content", []):
                if block.get("type") == "text":
                    content += block.get("text", "")
            print(f"[OK] Kiro responded in {elapsed:.2f}s")
            print(f"     Model: {data.get('model', 'unknown')}")
            print(f"     Response: {content[:100]}")
            print(f"     Usage: {data.get('usage', {})}")
            return True
        else:
            print(f"[FAIL] Status {resp.status_code}: {resp.text[:200]}")
            return False
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        return False


def test_kiro_models():
    """List available Kiro models"""
    print("\n" + "-" * 40)
    print("Listing Kiro Models")
    print("-" * 40)

    if not Config.KIRO_API_KEY:
        print("[SKIP] KIRO_API_KEY not set")
        return

    url = f"{Config.KIRO_BASE_URL}/models"
    headers = {"x-api-key": Config.KIRO_API_KEY}

    try:
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            models = data if isinstance(data, list) else data.get("data", data.get("models", []))
            print(f"[OK] Found {len(models)} models:")
            for m in models[:10]:
                name = m.get("id", m) if isinstance(m, dict) else m
                print(f"     - {name}")
        else:
            print(f"[WARN] Could not list models: {resp.status_code}")
    except Exception as e:
        print(f"[WARN] Error listing models: {e}")


def test_openai():
    """Test OpenAI API"""
    print("\n" + "=" * 60)
    print("TESTING OPENAI")
    print("=" * 60)

    if not Config.OPENAI_API_KEY:
        print("[SKIP] OPENAI_API_KEY not set")
        return False

    url = f"{Config.OPENAI_BASE_URL}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {Config.OPENAI_API_KEY}",
    }
    payload = {
        "model": Config.OPENAI_MODEL,
        "max_tokens": 256,
        "messages": [
            {
                "role": "user",
                "content": "Say 'OpenAI test OK' and nothing else.",
            }
        ],
    }

    try:
        start = time.time()
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        elapsed = time.time() - start

        if resp.status_code == 200:
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            print(f"[OK] OpenAI responded in {elapsed:.2f}s")
            print(f"     Model: {data.get('model', 'unknown')}")
            print(f"     Response: {content[:100]}")
            print(f"     Usage: {data.get('usage', {})}")
            return True
        else:
            print(f"[FAIL] Status {resp.status_code}: {resp.text[:200]}")
            return False
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        return False


def test_firecrawl():
    """Test Firecrawl API (page to markdown)"""
    print("\n" + "=" * 60)
    print("TESTING FIRECRAWL")
    print("=" * 60)

    if not Config.FIRECRAWL_API_KEY:
        print("[SKIP] FIRECRAWL_API_KEY not set")
        return False

    url = f"{Config.FIRECRAWL_BASE_URL}/scrape"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {Config.FIRECRAWL_API_KEY}",
    }
    payload = {
        "url": "https://example.com",
        "formats": ["markdown"],
    }

    try:
        start = time.time()
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        elapsed = time.time() - start

        if resp.status_code == 200:
            data = resp.json()
            md = data.get("data", {}).get("markdown", "")
            print(f"[OK] Firecrawl responded in {elapsed:.2f}s")
            print(f"     Markdown length: {len(md)} chars")
            print(f"     Preview: {md[:100]}...")
            return True
        else:
            print(f"[FAIL] Status {resp.status_code}: {resp.text[:200]}")
            return False
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        return False


def test_requests_scrape():
    """Test basic requests + BeautifulSoup scraping (free fallback)"""
    print("\n" + "=" * 60)
    print("TESTING REQUESTS SCRAPE (fallback)")
    print("=" * 60)

    try:
        from bs4 import BeautifulSoup
        from markdownify import markdownify

        start = time.time()
        resp = requests.get("https://example.com", timeout=15)
        elapsed = time.time() - start

        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            # Remove scripts and styles
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            md = markdownify(str(soup), heading_style="ATX")
            print(f"[OK] Requests scrape responded in {elapsed:.2f}s")
            print(f"     Markdown length: {len(md)} chars")
            print(f"     Preview: {md[:100]}...")
            return True
        else:
            print(f"[FAIL] Status {resp.status_code}")
            return False
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        return False


def main():
    print("=" * 60)
    print("  LLM PROVIDER & SCRAPING TEST SUITE")
    print("=" * 60)

    results = {}

    # Test Kiro
    results["kiro"] = test_kiro()
    if results["kiro"]:
        test_kiro_models()

    # Test OpenAI
    results["openai"] = test_openai()

    # Test Firecrawl
    results["firecrawl"] = test_firecrawl()

    # Test requests fallback
    results["requests_scrape"] = test_requests_scrape()

    # Summary
    print("\n" + "=" * 60)
    print("  TEST SUMMARY")
    print("=" * 60)
    for provider, ok in results.items():
        status = "PASS" if ok else ("SKIP" if ok is False else "FAIL")
        icon = "✓" if ok else "✗"
        print(f"  {icon} {provider}: {status}")

    # Determine available LLM provider
    if results["kiro"]:
        print(f"\n  >> Primary LLM: Kiro ({Config.KIRO_MODEL})")
    elif results["openai"]:
        print(f"\n  >> Primary LLM: OpenAI ({Config.OPENAI_MODEL})")
    else:
        print("\n  >> WARNING: No LLM provider available!")

    if results["firecrawl"]:
        print("  >> Scraper: Firecrawl")
    elif results["requests_scrape"]:
        print("  >> Scraper: Requests + BeautifulSoup (fallback)")
    else:
        print("  >> WARNING: No scraping method available!")

    print()


if __name__ == "__main__":
    main()


