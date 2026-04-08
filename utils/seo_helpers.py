"""SEO analysis and optimization helpers."""

import re
import json
import math


def calculate_keyword_density(text, keyword):
    """Calculate keyword density as percentage."""
    if not text or not keyword:
        return 0.0
    words = text.lower().split()
    total = len(words)
    if total == 0:
        return 0.0
    kw_words = keyword.lower().split()
    kw_len = len(kw_words)
    if kw_len == 0:
        return 0.0

    count = 0
    for i in range(len(words) - kw_len + 1):
        if words[i:i + kw_len] == kw_words:
            count += 1

    return round((count * kw_len / total) * 100, 2)


def analyze_headings(html_content):
    """Analyze heading structure (H1-H6)."""
    headings = {"h1": [], "h2": [], "h3": [], "h4": [], "h5": [], "h6": []}
    for level in range(1, 7):
        pattern = f'<h{level}[^>]*>(.*?)</h{level}>'
        matches = re.findall(pattern, html_content, re.IGNORECASE | re.DOTALL)
        headings[f"h{level}"] = [re.sub('<[^<]+?>', '', m).strip() for m in matches]

    issues = []
    if len(headings["h1"]) == 0:
        issues.append("Missing H1 tag")
    elif len(headings["h1"]) > 1:
        issues.append(f"Multiple H1 tags ({len(headings['h1'])})")
    if len(headings["h2"]) == 0:
        issues.append("No H2 subheadings found")
    if len(headings["h2"]) < 3:
        issues.append("Consider adding more H2 subheadings (recommended: 3+)")

    return {"headings": headings, "issues": issues}


def calculate_seo_score(blog_data):
    """Calculate comprehensive SEO score (0-100)."""
    score = 0
    max_score = 100
    breakdown = {}

    # Title (15 points)
    title = blog_data.get("meta_title", "") or blog_data.get("title", "")
    keyword = blog_data.get("target_keyword", "")
    title_score = 0
    if title:
        title_score += 5
        if len(title) <= 60:
            title_score += 3
        if keyword and keyword.lower() in title.lower():
            title_score += 5
        if len(title) >= 30:
            title_score += 2
    breakdown["title"] = {"score": title_score, "max": 15}
    score += title_score

    # Meta description (10 points)
    meta_desc = blog_data.get("meta_description", "")
    meta_score = 0
    if meta_desc:
        meta_score += 3
        if len(meta_desc) <= 160:
            meta_score += 2
        if len(meta_desc) >= 120:
            meta_score += 2
        if keyword and keyword.lower() in meta_desc.lower():
            meta_score += 3
    breakdown["meta_description"] = {"score": meta_score, "max": 10}
    score += meta_score

    # Content length (15 points)
    raw_content = blog_data.get("content_html", "") or blog_data.get("content_markdown", "")
    content = extract_text_from_html(raw_content)
    word_count = len(content.split())
    length_score = 0
    if word_count >= 300:
        length_score += 3
    if word_count >= 800:
        length_score += 4
    if word_count >= 1200:
        length_score += 4
    if word_count >= 1500:
        length_score += 4
    breakdown["content_length"] = {"score": length_score, "max": 15, "word_count": word_count}
    score += length_score

    # Keyword density (10 points)
    density = calculate_keyword_density(content, keyword)
    density_score = 0
    if 0.5 <= density <= 3.0:
        density_score = 10
    elif 0.3 <= density <= 4.0:
        density_score = 5
    breakdown["keyword_density"] = {"score": density_score, "max": 10, "density": density}
    score += density_score

    # Headings (10 points)
    heading_analysis = analyze_headings(raw_content)
    heading_score = 0
    if heading_analysis["headings"]["h1"]:
        heading_score += 3
    if heading_analysis["headings"]["h2"]:
        heading_score += 3
    if len(heading_analysis["headings"]["h2"]) >= 3:
        heading_score += 2
    if heading_analysis["headings"]["h3"]:
        heading_score += 2
    breakdown["headings"] = {"score": heading_score, "max": 10}
    score += heading_score

    # Internal links (5 points)
    internal_links = blog_data.get("internal_links_json", "")
    link_score = 0
    if internal_links:
        try:
            links = json.loads(internal_links) if isinstance(internal_links, str) else internal_links
            if len(links) >= 1:
                link_score += 2
            if len(links) >= 3:
                link_score += 3
        except (json.JSONDecodeError, TypeError):
            pass
    breakdown["internal_links"] = {"score": link_score, "max": 5}
    score += link_score

    # Schema markup (10 points)
    schema = blog_data.get("schema_json", "")
    schema_score = 0
    if schema:
        schema_score += 5
        try:
            s = json.loads(schema) if isinstance(schema, str) else schema
            if isinstance(s, list) and len(s) > 1:
                schema_score += 5
            elif isinstance(s, dict):
                schema_score += 3
        except (json.JSONDecodeError, TypeError):
            pass
    breakdown["schema_markup"] = {"score": schema_score, "max": 10}
    score += schema_score

    # Images (5 points)
    img_score = 0
    if blog_data.get("featured_image"):
        img_score += 2
    if blog_data.get("image_alt_text"):
        img_score += 3
    breakdown["images"] = {"score": img_score, "max": 5}
    score += img_score

    # FAQ section (5 points)
    faq_score = 0
    if blog_data.get("faq_json"):
        faq_score = 5
    breakdown["faq"] = {"score": faq_score, "max": 5}
    score += faq_score

    # URL/Slug (5 points)
    slug = blog_data.get("slug", "")
    slug_score = 0
    if slug:
        slug_score += 2
        if keyword and keyword.lower().replace(" ", "-") in slug.lower():
            slug_score += 3
    breakdown["url_slug"] = {"score": slug_score, "max": 5}
    score += slug_score

    # Local SEO signals (10 points)
    local_score = 0
    if blog_data.get("geo_region"):
        local_score += 2
    if blog_data.get("geo_placename"):
        local_score += 2
    if blog_data.get("hreflang_en") or blog_data.get("hreflang_ar"):
        local_score += 3
    if blog_data.get("canonical_url"):
        local_score += 3
    breakdown["local_seo"] = {"score": local_score, "max": 10}
    score += local_score

    return {
        "score": min(score, max_score),
        "max_score": max_score,
        "grade": _score_to_grade(score),
        "breakdown": breakdown,
    }


SEO_CATEGORY_LABELS = {
    "title": "Title & meta title",
    "meta_description": "Meta description",
    "content_length": "Content length",
    "keyword_density": "Keyword density",
    "headings": "Headings",
    "internal_links": "Internal links",
    "schema_markup": "Schema markup",
    "images": "Images",
    "faq": "FAQs",
    "url_slug": "URL / slug",
    "local_seo": "Local SEO",
}


def _internal_link_count(blog_data):
    raw = blog_data.get("internal_links_json", "")
    if not raw:
        return 0
    try:
        links = json.loads(raw) if isinstance(raw, str) else raw
        return len(links) if isinstance(links, list) else 0
    except (json.JSONDecodeError, TypeError):
        return 0


def _gap_title(blog_data, _bd):
    title = (blog_data.get("meta_title") or blog_data.get("title") or "").strip()
    kw = (blog_data.get("target_keyword") or "").strip()
    if not title:
        return ("Add a meta title (or post title) of about 30–60 characters.", "editor:meta")
    if kw and kw.lower() not in title.lower():
        return (f'Include "{kw}" naturally in the meta title.', "editor:meta")
    if len(title) > 60:
        return ("Shorten the title to about 60 characters for cleaner SERP display.", "editor:meta")
    if len(title) < 30:
        return ("Lengthen the title toward at least ~30 characters while staying readable.", "editor:meta")
    return ("Refine title length and keyword placement to capture remaining title points.", "editor:meta")


def _gap_meta_description(blog_data, _bd):
    md = (blog_data.get("meta_description") or "").strip()
    kw = (blog_data.get("target_keyword") or "").strip()
    if not md:
        return ("Write a meta description (target roughly 120–160 characters).", "editor:meta")
    if len(md) > 160:
        return ("Trim the meta description to 160 characters or fewer.", "editor:meta")
    if len(md) < 120:
        return ("Expand the meta description toward at least ~120 useful characters.", "editor:meta")
    if kw and kw.lower() not in md.lower():
        return (f'Work "{kw}" into the description naturally.', "editor:meta")
    return ("Polish the meta description for length and keyword coverage.", "editor:meta")


def _gap_content_length(_blog_data, bd):
    wc = int(bd.get("word_count") or 0)
    if wc < 300:
        return ("Add substantial body copy — under 300 words earns almost no length points.", "editor:score")
    if wc < 800:
        return ("Grow the article toward 800+ words to unlock most length points.", "editor:score")
    if wc < 1200:
        return ("Aim for 1,200+ words for the next tier of length scoring.", "editor:score")
    return ("Push toward 1,500+ words if the topic supports it for the last length tier.", "editor:score")


def _gap_keyword_density(_blog_data, bd):
    d = float(bd.get("density") or 0)
    if d < 0.3:
        return ("Keyword usage is very low; weave the target keyword into headings and body copy.", "editor:density")
    if d < 0.5:
        return ("Increase natural mentions slightly to reach roughly 0.5–3% density for full credit.", "editor:density")
    if d > 4.0:
        return ("Reduce repetition — density above ~4% reads as spam and costs points.", "editor:density")
    if d > 3.0:
        return ("Tune wording to land between ~0.5% and 3% keyword density.", "editor:density")
    return ("Adjust keyword usage toward the ideal ~0.5–3% range.", "editor:density")


def _gap_headings(blog_data, _bd):
    raw = blog_data.get("content_html") or blog_data.get("content_markdown") or ""
    an = analyze_headings(raw)
    h1c = len(an["headings"]["h1"])
    h2c = len(an["headings"]["h2"])
    if h1c == 0:
        return ("Add exactly one H1 in the body that reflects the main topic.", "editor:headings")
    if h1c > 1:
        return ("Use a single H1; demote extras to H2/H3 for a clearer outline.", "editor:headings")
    if h2c < 3:
        return ("Add more H2 subheadings (3+ recommended) to structure the article.", "editor:headings")
    if not an["headings"]["h3"]:
        return ("Add H3s under major H2s where it helps scanability.", "editor:headings")
    return ("Improve heading hierarchy for remaining heading points.", "editor:headings")


def _gap_internal_links(blog_data, _bd):
    n = _internal_link_count(blog_data)
    if n == 0:
        return ("Add internal links — use the Links tab to record same-site URLs.", "editor:links")
    if n < 3:
        return (f"You have {n} internal link(s); add {3 - n} more for full internal-link points.", "editor:links")
    return ("Review internal links in the Links tab.", "editor:links")


def _gap_schema_markup(blog_data, bd):
    sch = blog_data.get("schema_json")
    if not sch or not str(sch).strip():
        return ("Add JSON-LD schema (Schema tab or the Add Schema action).", "add_schema")
    earned = int(bd.get("score") or 0)
    if earned < 10:
        return ("Enrich structured data (e.g. multiple types or fuller Article/FAQ markup) for full schema points.", "editor:schema")
    return ("Review schema JSON for completeness.", "editor:schema")


def _gap_images(blog_data, _bd):
    if not blog_data.get("featured_image"):
        return ("Set a featured image on the post.", "editor:score")
    if not blog_data.get("image_alt_text"):
        return ("Add descriptive alt text for the featured image.", "editor:score")
    return ("Complete featured image and alt text for full image SEO points.", "editor:score")


def _gap_faq(_blog_data, _bd):
    return ("Add an FAQ block (FAQs tab or Add FAQs action).", "add_faqs")


def _gap_url_slug(blog_data, _bd):
    slug = (blog_data.get("slug") or "").strip()
    kw = (blog_data.get("target_keyword") or "").strip()
    if not slug:
        return ("Set a URL slug for the post.", "editor:meta")
    if kw:
        hint = kw.lower().replace(" ", "-")
        if hint not in slug.lower():
            return (f'Include key terms from "{kw}" in the slug (hyphenated).', "editor:meta")
    return ("Tighten the slug to include your target keyword phrase.", "editor:meta")


def _gap_local_seo(_blog_data, _bd):
    return (
        "Fill region, placename, hreflang, and canonical URL for local and technical signals.",
        "editor:meta",
    )


_GAP_HANDLERS = {
    "title": _gap_title,
    "meta_description": _gap_meta_description,
    "content_length": _gap_content_length,
    "keyword_density": _gap_keyword_density,
    "headings": _gap_headings,
    "internal_links": _gap_internal_links,
    "schema_markup": _gap_schema_markup,
    "images": _gap_images,
    "faq": _gap_faq,
    "url_slug": _gap_url_slug,
    "local_seo": _gap_local_seo,
}


def build_seo_improvements(blog_data, score_result, limit=8):
    """
    From calculate_seo_score output, return prioritized gaps (largest point loss first)
    with short hints and UI action codes.

    action codes: editor, editor:<tab>, add_faqs, add_schema, optimize
    """
    breakdown = score_result.get("breakdown") or {}
    items = []
    for key, raw in breakdown.items():
        if not isinstance(raw, dict):
            continue
        earned = int(raw.get("score", 0))
        max_pts = int(raw.get("max", 0))
        lost = max_pts - earned
        if lost <= 0:
            continue
        handler = _GAP_HANDLERS.get(key)
        if handler:
            hint, action = handler(blog_data, raw)
        else:
            hint, action = ("Review this category in the editor Score tab.", "editor:score")
        label = SEO_CATEGORY_LABELS.get(key, key.replace("_", " ").title())
        items.append({
            "key": key,
            "label": label,
            "earned": earned,
            "max": max_pts,
            "lost": lost,
            "hint": hint,
            "action": action,
        })
    items.sort(key=lambda x: (-x["lost"], x["key"]))
    return items[:limit]


def _score_to_grade(score):
    if score >= 90:
        return "A+"
    elif score >= 80:
        return "A"
    elif score >= 70:
        return "B"
    elif score >= 60:
        return "C"
    elif score >= 50:
        return "D"
    else:
        return "F"


def generate_serp_preview(title, url, description):
    """Generate a SERP snippet preview."""
    return {
        "title": title[:60] if title else "",
        "title_truncated": len(title) > 60 if title else False,
        "url": url or "",
        "description": description[:160] if description else "",
        "description_truncated": len(description) > 160 if description else False,
        "title_pixel_width_estimate": len(title) * 8 if title else 0,  # rough
    }


def detect_keyword_cannibalization(blogs):
    """Find blogs targeting the same keyword."""
    keyword_map = {}
    for blog in blogs:
        kw = blog.get("target_keyword", "").lower().strip()
        if kw:
            if kw not in keyword_map:
                keyword_map[kw] = []
            keyword_map[kw].append({
                "blog_id": blog["id"],
                "title": blog.get("title", ""),
                "slug": blog.get("slug", ""),
            })

    cannibalized = {kw: blogs for kw, blogs in keyword_map.items() if len(blogs) > 1}
    return cannibalized


def find_content_gaps(existing_keywords, suggested_keywords):
    """Find keywords in suggested that are not covered in existing."""
    existing_set = {kw.lower().strip() for kw in existing_keywords}
    gaps = [kw for kw in suggested_keywords if kw.lower().strip() not in existing_set]
    return gaps


def calculate_reading_time(word_count, wpm=200):
    """Calculate estimated reading time in minutes."""
    return max(1, math.ceil(word_count / wpm))


def extract_text_from_html(html):
    """Strip HTML tags to get plain text."""
    clean = re.sub('<[^<]+?>', '', html)
    clean = re.sub(r'\s+', ' ', clean).strip()
    return clean


