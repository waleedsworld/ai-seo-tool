"""Local SEO specific helpers for NAP, geo tags, schema, etc."""

import json


def generate_geo_meta_tags(location_data):
    """Generate geo meta tags for a location."""
    tags = {}
    if location_data.get("geo_region"):
        tags["geo.region"] = location_data["geo_region"]
    else:
        tags["geo.region"] = ""

    if location_data.get("geo_placename") or location_data.get("name"):
        tags["geo.placename"] = location_data.get("geo_placename") or location_data.get("name", "")

    if location_data.get("lat") and location_data.get("lng"):
        tags["geo.position"] = f"{location_data['lat']};{location_data['lng']}"
        tags["ICBM"] = f"{location_data['lat']}, {location_data['lng']}"

    return tags


def generate_nap_html(brand_data):
    """Generate NAP (Name, Address, Phone) HTML block for local SEO."""
    nap_name = brand_data.get("nap_name") or brand_data.get("name", "")
    nap_address = brand_data.get("nap_address") or brand_data.get("address", "")
    nap_phone = brand_data.get("nap_phone") or brand_data.get("phone", "")

    parts = []
    if nap_name:
        parts.append(f'<span class="nap-name" itemprop="name">{nap_name}</span>')
    if nap_address:
        parts.append(f'<span class="nap-address" itemprop="address">{nap_address}</span>')
    if nap_phone:
        parts.append(f'<span class="nap-phone" itemprop="telephone">{nap_phone}</span>')

    if not parts:
        return ""

    return f'<div class="nap-info" itemscope itemtype="http://schema.org/Organization">{"<br>".join(parts)}</div>'


def generate_local_business_schema(brand_data, location_data=None):
    """Generate Organization/SoftwareApplication JSON-LD schema."""
    schema = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": brand_data.get("nap_name") or brand_data.get("name", ""),
        "description": brand_data.get("description", ""),
    }

    if brand_data.get("nap_address") or brand_data.get("address"):
        address = brand_data.get("nap_address") or brand_data.get("address", "")
        schema["address"] = {
            "@type": "PostalAddress",
            "streetAddress": address,
            "addressLocality": brand_data.get("city", ""),
            "addressRegion": brand_data.get("emirate", ""),
            "addressCountry": brand_data.get("country", ""),
        }

    if brand_data.get("nap_phone") or brand_data.get("phone"):
        schema["telephone"] = brand_data.get("nap_phone") or brand_data.get("phone", "")

    if brand_data.get("website"):
        schema["url"] = brand_data["website"]

    if brand_data.get("email"):
        schema["email"] = brand_data["email"]

    if brand_data.get("logo_url"):
        schema["logo"] = brand_data["logo_url"]

    if location_data and location_data.get("name"):
        schema["knowsAbout"] = location_data["name"]

    # Social profiles
    social_links = []
    for key in ["social_facebook", "social_instagram", "social_twitter",
                 "social_linkedin", "social_youtube", "social_tiktok"]:
        if brand_data.get(key):
            social_links.append(brand_data[key])
    if social_links:
        schema["sameAs"] = social_links

    return schema


def generate_article_schema(blog_data, brand_data=None, author_data=None):
    """Generate Article JSON-LD schema."""
    schema = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": blog_data.get("meta_title") or blog_data.get("title", ""),
        "description": blog_data.get("meta_description") or blog_data.get("excerpt", ""),
        "datePublished": blog_data.get("published_at") or blog_data.get("created_at", ""),
        "dateModified": blog_data.get("updated_at", ""),
    }

    if blog_data.get("featured_image"):
        schema["image"] = blog_data["featured_image"]

    if blog_data.get("canonical_url"):
        schema["url"] = blog_data["canonical_url"]

    if blog_data.get("word_count"):
        schema["wordCount"] = blog_data["word_count"]

    if blog_data.get("target_keyword"):
        schema["keywords"] = blog_data["target_keyword"]

    if author_data:
        schema["author"] = {
            "@type": "Person",
            "name": author_data.get("name", ""),
            "url": author_data.get("website", ""),
        }

    if brand_data:
        schema["publisher"] = {
            "@type": "Organization",
            "name": brand_data.get("name", ""),
            "logo": {
                "@type": "ImageObject",
                "url": brand_data.get("logo_url", ""),
            } if brand_data.get("logo_url") else None,
        }

    return schema


def generate_faq_schema(faqs):
    """Generate FAQ JSON-LD schema from list of Q&A dicts."""
    if not faqs:
        return None
    schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [],
    }
    for faq in faqs:
        schema["mainEntity"].append({
            "@type": "Question",
            "name": faq.get("question", ""),
            "acceptedAnswer": {
                "@type": "Answer",
                "text": faq.get("answer", ""),
            },
        })
    return schema


def generate_breadcrumb_schema(breadcrumbs):
    """Generate BreadcrumbList schema. breadcrumbs: list of {name, url}."""
    schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [],
    }
    for i, crumb in enumerate(breadcrumbs, 1):
        schema["itemListElement"].append({
            "@type": "ListItem",
            "position": i,
            "name": crumb.get("name", ""),
            "item": crumb.get("url", ""),
        })
    return schema


def generate_howto_schema(title, steps):
    """Generate HowTo schema. steps: list of {name, text, image?}."""
    schema = {
        "@context": "https://schema.org",
        "@type": "HowTo",
        "name": title,
        "step": [],
    }
    for i, step in enumerate(steps, 1):
        s = {
            "@type": "HowToStep",
            "position": i,
            "name": step.get("name", f"Step {i}"),
            "text": step.get("text", ""),
        }
        if step.get("image"):
            s["image"] = step["image"]
        schema["step"].append(s)
    return schema


def generate_hreflang_tags(url_en, url_ar=None):
    """Generate hreflang link tags."""
    tags = [f'<link rel="alternate" hreflang="en" href="{url_en}" />']
    if url_ar:
        tags.append(f'<link rel="alternate" hreflang="ar" href="{url_ar}" />')
    tags.append(f'<link rel="alternate" hreflang="x-default" href="{url_en}" />')
    return "\n".join(tags)


