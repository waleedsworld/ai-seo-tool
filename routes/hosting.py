"""Blog hosting routes - serves generated blogs on their slugs."""

import json
from datetime import datetime, timezone
from flask import Blueprint, render_template, abort, redirect
from models.blog import Blog
from models.brand import Brand
from models.category import Category
from models.location import Location
from models.author import Author
from models.redirect import Redirect
from config import Config

hosting_bp = Blueprint("hosting", __name__)


@hosting_bp.route("/<brand_slug>/<blog_slug>")
def view_blog(brand_slug, blog_slug):
    """Serve a published blog post."""
    # Check for redirects
    path = f"/{brand_slug}/{blog_slug}"
    redir = Redirect.find_redirect(path)
    if redir:
        Redirect.update(redir["id"], {
            "hits": str(int(redir.get("hits", 0)) + 1),
            "last_hit_at": datetime.now(timezone.utc).isoformat(),
        })
        code = int(redir.get("redirect_type", 301))
        return redirect(redir["target_path"], code=code)

    blog = Blog.get_by_slug(brand_slug, blog_slug)
    if not blog:
        abort(404)

    # Increment view count
    views = int(blog.get("views", 0)) + 1
    Blog.update(blog["id"], {"views": str(views)})

    # Load related data
    brand = Brand.get_by_id(blog["brand_id"]) if blog.get("brand_id") else None
    category = Category.get_by_id(blog["category_id"]) if blog.get("category_id") else None
    location = Location.get_by_id(blog["location_id"]) if blog.get("location_id") else None
    author = Author.get_by_id(blog["author_id"]) if blog.get("author_id") else None

    # Parse schemas
    schemas = []
    if blog.get("schema_json"):
        try:
            schemas = json.loads(blog["schema_json"])
            if not isinstance(schemas, list):
                schemas = [schemas]
        except (json.JSONDecodeError, TypeError):
            pass

    # Parse FAQs
    faqs = []
    if blog.get("faq_json"):
        try:
            faqs = json.loads(blog["faq_json"])
        except (json.JSONDecodeError, TypeError):
            pass

    # Get related blogs (same category or same location)
    related_blogs = []
    if blog.get("category_id"):
        related_blogs = Blog.get_by_category(blog["category_id"])
    if not related_blogs and blog.get("location_id"):
        related_blogs = Blog.get_by_location(blog["location_id"])
    related_blogs = [b for b in related_blogs if b["id"] != blog["id"] and b.get("status") == "published"]

    return render_template("blog_post.html",
        blog=blog,
        brand=brand,
        category=category,
        location=location,
        author=author,
        schemas=schemas,
        faqs=faqs,
        related_blogs=related_blogs[:4],
        base_url=Config.BASE_URL,
        now_year=datetime.now().year,
    )


@hosting_bp.route("/<brand_slug>/<blog_slug>/amp")
def view_blog_amp(brand_slug, blog_slug):
    """Serve AMP version of a blog post."""
    blog = Blog.get_by_slug(brand_slug, blog_slug)
    if not blog:
        abort(404)

    brand = Brand.get_by_id(blog["brand_id"]) if blog.get("brand_id") else None
    author = Author.get_by_id(blog["author_id"]) if blog.get("author_id") else None

    faqs = []
    if blog.get("faq_json"):
        try:
            faqs = json.loads(blog["faq_json"])
        except (json.JSONDecodeError, TypeError):
            pass

    return render_template("amp_post.html",
        blog=blog,
        brand=brand,
        author=author,
        faqs=faqs,
    )


@hosting_bp.route("/<brand_slug>")
def brand_index(brand_slug):
    """Brand blog listing page."""
    brands = Brand.get_by_field("slug", brand_slug)
    if not brands:
        abort(404)
    brand = brands[0]

    blogs = Blog.get_by_brand(brand["id"])
    published = [b for b in blogs if b.get("status") == "published"]
    published.sort(key=lambda b: b.get("published_at", ""), reverse=True)

    return render_template("blog_index.html",
        title=brand.get("name", ""),
        description=brand.get("description", ""),
        canonical_url=f"{Config.BASE_URL}/{brand_slug}",
        blogs=published,
        brand_slug=brand_slug,
        base_url=Config.BASE_URL,
        now_year=datetime.now().year,
    )


@hosting_bp.route("/category/<category_slug>")
def category_index(category_slug):
    """Category blog listing page."""
    cats = Category.get_by_field("slug", category_slug)
    if not cats:
        abort(404)
    category = cats[0]

    blogs = Blog.get_by_category(category["id"])
    published = [b for b in blogs if b.get("status") == "published"]
    published.sort(key=lambda b: b.get("published_at", ""), reverse=True)

    return render_template("category_page.html",
        category=category,
        blogs=published,
        base_url=Config.BASE_URL,
        now_year=datetime.now().year,
    )


@hosting_bp.route("/location/<location_slug>")
def location_index(location_slug):
    """Location blog listing page."""
    locs = Location.get_by_field("slug", location_slug)
    if not locs:
        abort(404)
    location = locs[0]

    blogs = Blog.get_by_location(location["id"])
    published = [b for b in blogs if b.get("status") == "published"]
    published.sort(key=lambda b: b.get("published_at", ""), reverse=True)

    return render_template("blog_index.html",
        title=f"Blogs in {location.get('name', '')}",
        description=f"Blog posts about services and topics in {location.get('name', '')}, {location.get('emirate', '')}, UAE",
        canonical_url=f"{Config.BASE_URL}/location/{location_slug}",
        blogs=published,
        brand_slug="blog",
        base_url=Config.BASE_URL,
        now_year=datetime.now().year,
    )

