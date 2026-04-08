"""Deterministic internal-link insertion when the LLM path fails or returns empty HTML."""

from __future__ import annotations

import re
from urllib.parse import urlparse


def _inside_anchor_tag(tag) -> bool:
    cur = tag
    while cur is not None:
        if getattr(cur, "name", None) == "a":
            return True
        cur = getattr(cur, "parent", None)
    return False


def _serialize_soup(soup) -> str:
    if soup.body:
        inner = "".join(str(c) for c in soup.body.children)
        if inner.strip():
            return inner
    return "".join(str(c) for c in soup.contents)


def links_verified_in_html(html: str, links: list) -> list:
    """
    Return links whose target URL appears in an href= attribute in the HTML
    (full URL or same path), so we do not treat no-op LLM output as success.
    """
    if not html or not links:
        return []
    verified = []
    for link in links:
        url = (link.get("url") or "").strip()
        if not url:
            continue
        escaped = re.escape(url)
        if re.search(rf'href\s*=\s*["\']{escaped}["\']', html, re.IGNORECASE):
            verified.append(link)
            continue
        path = (urlparse(url).path or "").strip()
        if len(path) > 1:
            esc_path = re.escape(path)
            if re.search(rf'href\s*=\s*["\']{esc_path}["\']', html, re.IGNORECASE):
                verified.append(link)
    return verified


def _already_linked(soup, href: str, anchor: str) -> bool:
    for a in soup.find_all("a", href=href):
        if anchor == a.get_text(strip=True):
            return True
    return False


def insert_internal_links_fallback(html: str, links_to_insert: list) -> tuple[str, list]:
    """
    Replace the first plain-text occurrence of each anchor_text (outside <a>) with <a href>.

    Returns:
        (new_html, links_that_were_inserted) — may be fewer than input if anchors missing or already linked.
    """
    if not html or not links_to_insert:
        return html or "", []

    try:
        from bs4 import BeautifulSoup, NavigableString
    except ImportError:
        return html, []

    soup = BeautifulSoup(html, "html.parser")
    inserted: list = []

    for link in links_to_insert:
        anchor = (link.get("anchor_text") or "").strip()
        href = (link.get("url") or "").strip()
        if not anchor or not href:
            continue

        if _already_linked(soup, href, anchor):
            continue

        replaced = False
        for text in soup.find_all(string=True):
            parent = getattr(text, "parent", None)
            if parent is None or parent.name in ("script", "style", "noscript"):
                continue
            if _inside_anchor_tag(parent):
                continue
            full = str(text)
            if anchor not in full:
                continue
            idx = full.index(anchor)
            before = full[:idx]
            after = full[idx + len(anchor) :]
            new_a = soup.new_tag("a", href=href)
            new_a.string = anchor
            text.replace_with(NavigableString(before), new_a, NavigableString(after))
            inserted.append(link)
            replaced = True
            break
        if not replaced:
            continue

    out = _serialize_soup(soup)
    if out == html:
        return html, []
    return out, inserted
