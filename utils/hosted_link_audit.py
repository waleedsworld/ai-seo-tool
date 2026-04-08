"""Validate in-content links against routes actually served by hosting.py (ISS-05)."""

from __future__ import annotations

import re
from urllib.parse import unquote, urlparse

from config import Config

# Paths that exist on the Flask app but are not marketing pages (allowed for href audit).
_APP_PATH_PREFIXES = (
    "/static/",
    "/api",
    "/admin",
    "/health",
)


def _normalize_href_to_path(href: str, base_url: str) -> str | None:
    """Return site-relative path without query/fragment, or None if not applicable."""
    href = (href or "").strip()
    if not href or href.startswith("#"):
        return None
    low = href.lower()
    if low.startswith(("mailto:", "tel:", "javascript:", "data:")):
        return None
    if low.startswith("http://") or low.startswith("https://"):
        pu = urlparse(href)
        bu = urlparse(base_url or Config.BASE_URL)
        if pu.netloc and bu.netloc and pu.netloc.lower() != bu.netloc.lower():
            return None  # external — not validated here
        path = pu.path or "/"
    elif low.startswith("//"):
        return None
    elif href.startswith("/"):
        path = href
    else:
        path = "/" + href.lstrip("/")
    path = unquote(path.split("?")[0].split("#")[0])
    if not path.startswith("/"):
        path = "/" + path
    return path or "/"


def _path_is_allowed_app_route(path: str) -> bool:
    p = path.rstrip("/") or "/"
    if p == "/":
        return True
    for prefix in _APP_PATH_PREFIXES:
        if p.startswith(prefix) or p == prefix.rstrip("/"):
            return True
    return False


def validate_public_path(path: str) -> tuple[bool, str]:
    """
    Return (ok, reason) for a path as seen by the public blog host.
    Matches hosting.py: /<brand>, /<brand>/<blog>, /category/<slug>, /location/<slug>, AMP.
    """
    from models.blog import Blog
    from models.brand import Brand
    from models.category import Category
    from models.location import Location
    from models.redirect import Redirect

    path = (path or "").strip() or "/"
    path = path.split("?")[0].split("#")[0]
    if not path.startswith("/"):
        path = "/" + path

    if _path_is_allowed_app_route(path):
        return True, "app or static route"

    redir = Redirect.find_redirect(path.rstrip("/") or path)
    if redir:
        return True, "redirect configured"

    segs = [s for s in path.split("/") if s]
    if not segs:
        return True, "root"

    if segs[0] == "category" and len(segs) >= 2:
        slug = segs[1]
        if Category.get_by_field("slug", slug):
            return True, "category listing"
        return False, f"Unknown category: /category/{slug}"

    if segs[0] == "location" and len(segs) >= 2:
        slug = segs[1]
        if Location.get_by_field("slug", slug):
            return True, "location listing"
        return False, f"Unknown location: /location/{slug}"

    if len(segs) == 1:
        brands = Brand.get_by_field("slug", segs[0])
        if brands:
            return True, "brand index"
        return False, f"No published route for /{segs[0]} (not a brand slug, category, or location)"

    if len(segs) == 2:
        brand_slug, blog_slug = segs[0], segs[1]
        blog = Blog.get_by_slug(brand_slug, blog_slug)
        if blog:
            return True, "published blog"
        brands = Brand.get_by_field("slug", brand_slug)
        if not brands:
            return False, f"Unknown brand slug: {brand_slug}"
        return False, f"No published blog at /{brand_slug}/{blog_slug}"

    if len(segs) == 3 and segs[2].lower() == "amp":
        blog = Blog.get_by_slug(segs[0], segs[1])
        if blog:
            return True, "AMP blog"
        return False, f"No published blog for AMP at /{segs[0]}/{segs[1]}/amp"

    return False, "Path is not a known public blog route (see hosting.py)"


_HREF_RE = re.compile(
    r"""<a\s[\s\S]*?href\s*=\s*(['"])(.*?)\1""",
    re.IGNORECASE,
)


def extract_hrefs_from_html(html: str) -> list[str]:
    if not html:
        return []
    seen = set()
    out = []
    for m in _HREF_RE.finditer(html):
        h = (m.group(2) or "").strip()
        if h and h not in seen:
            seen.add(h)
            out.append(h)
    return out


def _self_public_paths(source_blog: dict) -> set[str]:
    """Paths that resolve to this blog once published (draft self-links)."""
    from models.brand import Brand

    out = set()
    if not source_blog:
        return out
    br = Brand.get_by_id(source_blog.get("brand_id") or "")
    slug = (source_blog.get("slug") or "").strip()
    bslug = (br.get("slug") or "").strip() if br else ""
    if not bslug or not slug:
        return out
    base = f"/{bslug}/{slug}".lower()
    out.add(base)
    out.add(f"{base}/amp")
    return out


def audit_html_hosted_links(html: str, base_url: str | None = None, source_blog: dict | None = None) -> dict:
    """
    Scan HTML for anchor hrefs; flag same-site paths that would 404 on hosting layer.

    source_blog: optional blog row — used so self-links to this post's public URL pass while still draft.

    Returns:
      { "checked": int, "skipped_external": int, "broken_links": [ { "href", "path", "reason" } ], "ok": bool }
    """
    base = base_url or Config.BASE_URL
    self_paths = _self_public_paths(source_blog) if source_blog else set()
    broken = []
    skipped = 0
    checked = 0
    for href in extract_hrefs_from_html(html or ""):
        path = _normalize_href_to_path(href, base)
        if path is None:
            skipped += 1
            continue
        checked += 1
        ok, reason = validate_public_path(path)
        if not ok and self_paths:
            pln = path.rstrip("/").lower()
            if pln in {p.rstrip("/").lower() for p in self_paths}:
                ok, reason = True, "this blog (live when published)"
        if not ok:
            broken.append({"href": href, "path": path, "reason": reason})
    return {
        "ok": len(broken) == 0,
        "checked": checked,
        "skipped_external_or_special": skipped,
        "broken_links": broken,
    }
