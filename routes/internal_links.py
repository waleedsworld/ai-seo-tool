"""Internal linking API routes."""

import json

from flask import Blueprint, request, jsonify

from agents.internal_linker import InternalLinkerAgent
from config import Config
from models.blog import Blog
from models.internal_link import InternalLink
from utils.internal_link_html import insert_internal_links_fallback, links_verified_in_html
from utils.seo_helpers import extract_text_from_html

internal_links_bp = Blueprint("internal_links", __name__, url_prefix="/api/internal-links")


def _brand_slug_for_blog(target_blog):
    from models.brand import Brand

    if not target_blog:
        return "blog"
    brand = Brand.get_by_id(target_blog.get("brand_id", ""))
    return brand.get("slug", "blog") if brand else "blog"


def normalize_link_suggestion(raw):
    """
    Map agent/UI variants to a stable contract for the editor:
    target_blog_id, anchor_text, target_title, url (+ passthrough fields).
    """
    if not isinstance(raw, dict):
        return None
    tid = str(raw.get("target_blog_id") or raw.get("target_id") or "").strip()
    anchor = (raw.get("anchor_text") or raw.get("anchor") or raw.get("text") or "").strip()
    out = {**raw, "target_blog_id": tid, "anchor_text": anchor}
    target_blog = Blog.get_by_id(tid) if tid else None
    if target_blog:
        out["target_title"] = (target_blog.get("title") or "").strip() or "(Untitled)"
        slug = target_blog.get("slug", "")
        if target_blog.get("status") == "published" and slug:
            brand_slug = _brand_slug_for_blog(target_blog)
            out["url"] = f"{Config.BASE_URL}/{brand_slug}/{slug}"
        else:
            out["url"] = ""
            if target_blog.get("status") != "published":
                out["target_title"] = f"{out['target_title']} (not published)"
    else:
        out["url"] = ""
        out["target_title"] = "(Unknown post)"
    return out


def build_links_to_insert(blog_id, rows, limit=10):
    """
    Build [{url, anchor_text, target_blog_id}, ...] for InternalLinkerAgent.
    Only published targets other than blog_id; preserves caller order, de-dupes targets.
    """
    links = []
    seen = set()
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        tid = str(raw.get("target_blog_id") or raw.get("target_id") or "").strip()
        if not tid or tid == blog_id or tid in seen:
            continue
        target_blog = Blog.get_by_id(tid)
        if not target_blog or target_blog.get("status") != "published":
            continue
        slug = target_blog.get("slug", "")
        if not slug:
            continue
        seen.add(tid)
        anchor = (
            raw.get("anchor_text") or raw.get("anchor") or raw.get("text") or target_blog.get("title", "")
        ).strip()
        brand_slug = _brand_slug_for_blog(target_blog)
        url = f"{Config.BASE_URL}/{brand_slug}/{slug}"
        links.append({"url": url, "anchor_text": anchor, "target_blog_id": tid})
        if len(links) >= limit:
            break
    return links


def _coerce_suggestions_list(parsed):
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict):
        return parsed.get("links") or parsed.get("suggestions") or []
    return []


@internal_links_bp.route("", methods=["GET"])
def list_links():
    filters = {}
    for key in ("source_blog_id", "target_blog_id"):
        val = request.args.get(key)
        if val:
            filters[key] = val
    result = InternalLink.list_all(
        filters=filters if filters else None,
        search=request.args.get("search"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 100)),
    )
    return jsonify(result)


@internal_links_bp.route("/suggest", methods=["POST"])
def suggest_links():
    data = request.get_json(force=True)
    blog_id = data.get("blog_id", "")

    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    # Get all other published blogs as potential link targets
    published = Blog.get_published()
    available = [b for b in published if b["id"] != blog_id]

    if not available:
        return jsonify({"suggestions": [], "message": "No other published blogs to link to"})

    content_summary = extract_text_from_html(blog.get("content_html", ""))[:500]

    try:
        result = InternalLinkerAgent.suggest_links(
            blog_content_summary=content_summary,
            blog_keyword=blog.get("target_keyword", ""),
            available_blogs=available,
        )
        raw_list = _coerce_suggestions_list(result.get("parsed"))
        suggestions = []
        for item in raw_list:
            norm = normalize_link_suggestion(item)
            if norm and str(norm.get("target_blog_id") or "").strip():
                suggestions.append(norm)
        return jsonify({"blog_id": blog_id, "suggestions": suggestions})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@internal_links_bp.route("/auto-link", methods=["POST"])
def auto_link():
    """Auto-insert internal links into a blog."""
    data = request.get_json(force=True)
    blog_id = data.get("blog_id", "")

    blog = Blog.get_by_id(blog_id)
    if not blog:
        return jsonify({"error": "Blog not found"}), 404

    published = Blog.get_published()
    available = [b for b in published if b["id"] != blog_id]

    if not available:
        return jsonify({"message": "No other published blogs to link to"})

    content_summary = extract_text_from_html(blog.get("content_html", ""))[:500]

    try:
        selected = data.get("links")
        if selected and isinstance(selected, list) and len(selected) > 0:
            links_to_insert = build_links_to_insert(blog_id, selected, limit=10)
        else:
            suggest_result = InternalLinkerAgent.suggest_links(
                blog_content_summary=content_summary,
                blog_keyword=blog.get("target_keyword", ""),
                available_blogs=available,
            )
            raw_list = _coerce_suggestions_list(suggest_result.get("parsed"))
            links_to_insert = build_links_to_insert(blog_id, raw_list, limit=5)

        if not links_to_insert:
            had_selection = bool(selected and isinstance(selected, list) and len(selected) > 0)
            if had_selection:
                return jsonify({
                    "error": "No valid published targets in selection; nothing was inserted.",
                    "links_inserted": 0,
                }), 400
            return jsonify({"message": "No suitable links found", "links_inserted": 0}), 200

        # Insert links into content (LLM first; deterministic fallback on failure / empty output)
        original_html = blog.get("content_html", "") or ""
        llm_html = None
        llm_err = None
        try:
            insert_result = InternalLinkerAgent.auto_insert_links(
                content_html=original_html,
                links_to_insert=links_to_insert,
            )
            if isinstance(insert_result, dict):
                llm_html = insert_result.get("content")
        except Exception as e:
            llm_err = str(e)

        new_html = None
        links_recorded: list = []

        if (
            llm_html
            and isinstance(llm_html, str)
            and len(llm_html.strip()) > 10
            and llm_html.strip() != original_html.strip()
        ):
            verified = links_verified_in_html(llm_html, links_to_insert)
            if verified:
                new_html = llm_html
                links_recorded = verified

        if new_html is None:
            fb_html, fb_links = insert_internal_links_fallback(original_html, links_to_insert)
            if fb_html != original_html and fb_links:
                new_html = fb_html
                links_recorded = fb_links
            elif llm_err:
                return jsonify({
                    "message": f"AI link insertion failed ({llm_err}). No anchors could be linked automatically.",
                    "links_inserted": 0,
                }), 200
            else:
                return jsonify({
                    "message": "No new links could be inserted (anchors may already exist or text not found).",
                    "links_inserted": 0,
                }), 200

        Blog.update(blog_id, {"content_html": new_html})

        # Save link records (only links we actually applied in fallback; all for successful LLM path)
        for link in links_recorded:
            InternalLink.create({
                "source_blog_id": blog_id,
                "target_blog_id": link["target_blog_id"],
                "anchor_text": link["anchor_text"],
                "link_url": link["url"],
                "link_type": "contextual",
                "is_auto_generated": "true",
                "status": "active",
            })

        Blog.update(blog_id, {"internal_links_json": json.dumps(links_recorded)})

        return jsonify({
            "blog_id": blog_id,
            "links_inserted": len(links_recorded),
            "links": links_recorded,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@internal_links_bp.route("/orphan-check", methods=["POST"])
def orphan_check():
    """Find published blogs with no incoming internal links."""
    orphans = InternalLink.get_orphan_blogs()
    return jsonify({
        "orphan_blogs": [{"id": b["id"], "title": b.get("title", ""), "slug": b.get("slug", "")} for b in orphans],
        "total": len(orphans),
    })

