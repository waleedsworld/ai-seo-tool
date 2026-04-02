import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Flask
    HOST = os.getenv("FLASK_HOST", "0.0.0.0")
    PORT = int(os.getenv("FLASK_PORT", 8000))
    DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    BASE_URL = os.getenv("BASE_URL", f"http://localhost:{os.getenv('FLASK_PORT', '8000')}")

    # CSV DB
    CSV_DB_PATH = os.getenv("CSV_DB_PATH", "csv_db")

    # Anthropic (Primary LLM)
    KIRO_API_KEY = os.getenv("ANTHROPIC_API_KEY", os.getenv("KIRO_API_KEY", ""))
    KIRO_BASE_URL = os.getenv("ANTHROPIC_BASE_URL", os.getenv("KIRO_BASE_URL", "https://api.kiro.cheap/v1"))
    KIRO_MODEL = os.getenv("KIRO_MODEL", "claude-sonnet-4-20250514")

    # OpenAI (Fallback LLM)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

    # Groq (Fast free fallback - OpenAI compatible)
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
    GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    # OpenRouter (Multi-model fallback - OpenAI compatible)
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")

    # Firecrawl (Page to Markdown)
    FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")
    FIRECRAWL_BASE_URL = os.getenv("FIRECRAWL_BASE_URL", "https://api.firecrawl.dev/v1")

    # LLM Provider order
    LLM_PROVIDERS = ["kiro", "groq", "openrouter", "openai"]

    # Blog defaults
    DEFAULT_BLOG_LENGTH = 1500  # words
    DEFAULT_TONE = "professional"
    DEFAULT_LANGUAGE = "en"
    DEFAULT_INDUSTRY = "SaaS & Cloud"

    # SEO defaults
    MIN_KEYWORD_DENSITY = 1.0
    MAX_KEYWORD_DENSITY = 3.0
    MIN_WORD_COUNT = 800
    IDEAL_WORD_COUNT = 1500
    MAX_META_TITLE_LENGTH = 60
    MAX_META_DESC_LENGTH = 160


