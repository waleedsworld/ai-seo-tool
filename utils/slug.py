"""Slug generation utilities with uniqueness checking."""

from slugify import slugify


def generate_slug(text, max_length=80):
    """Generate a URL-friendly slug from text."""
    return slugify(text, max_length=max_length, word_boundary=True)


def ensure_unique_slug(text, existing_slugs, max_length=80):
    """Generate a slug that's unique among existing_slugs."""
    base = generate_slug(text, max_length=max_length)
    slug = base
    counter = 1
    while slug in existing_slugs:
        slug = f"{base}-{counter}"
        counter += 1
    return slug


def generate_seo_slug(keyword, location_name=None, brand_name=None, max_length=80):
    """Generate an SEO-optimized slug with optional location/brand."""
    parts = []
    if keyword:
        parts.append(keyword)
    if location_name:
        parts.append(f"in {location_name}")
    text = " ".join(parts)
    return generate_slug(text, max_length=max_length)


def generate_blog_url(base_url, brand_slug, blog_slug):
    """Generate the full URL for a hosted blog."""
    return f"{base_url}/{brand_slug}/{blog_slug}"


