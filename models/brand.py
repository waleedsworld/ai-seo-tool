from models.base_model import BaseModel


class Brand(BaseModel):
    CSV_FILE = "brands.csv"
    COLUMNS = [
        "id", "name", "slug", "description", "website", "logo_url",
        "phone", "email", "address", "city", "emirate", "country",
        "social_facebook", "social_instagram", "social_twitter", "social_linkedin",
        "social_youtube", "social_tiktok",
        "nap_name", "nap_address", "nap_phone",  # NAP for local SEO
        "google_business_url", "primary_color", "secondary_color",
        "tagline", "founded_year", "industry",
        "default_tone", "default_language", "default_author_id",
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["name", "description", "industry", "city", "emirate", "email"]
    SORTABLE = ["name", "created_at", "city"]


