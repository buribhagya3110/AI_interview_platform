"""
config.py
---------
Centralised configuration for the AI Interview Platform.
Loads all settings from the .env file via python-dotenv.
All other modules import from here — never hardcode keys elsewhere.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Base configuration class shared by all environments."""

    # ── Flask ──────────────────────────────────────────────────────────────
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production-please")
    FLASK_ENV  = os.getenv("FLASK_ENV", "development")

    # ── Session ────────────────────────────────────────────────────────────
    SESSION_TYPE           = "filesystem"   # Store sessions on disk (simple)
    SESSION_PERMANENT      = False
    SESSION_USE_SIGNER     = True           # Sign the session cookie
    PERMANENT_SESSION_LIFETIME = 86400      # 24 hours in seconds

    # ── MongoDB ────────────────────────────────────────────────────────────
    MONGO_URI     = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "ai_interview_platform")

    # ── Google Gemini ──────────────────────────────────────────────────────
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL   = "gemini-2.5-flash"     # Fast, cost-effective model

    # ── PDF Reports ────────────────────────────────────────────────────────
    REPORTS_DIR = os.path.join(os.path.dirname(__file__), "reports_output")

    # ── Interview Settings ─────────────────────────────────────────────────
    QUESTIONS_PER_SESSION = 5

    DOMAINS = [
        "Python",
        "Java",
        "DBMS",
        "Operating Systems",
        "Computer Networks",
        "Machine Learning",
        "Web Development",
    ]

    DIFFICULTIES = ["Easy", "Medium", "Hard"]


class DevelopmentConfig(Config):
    """Development-specific overrides."""
    DEBUG = True


class ProductionConfig(Config):
    """Production-specific overrides."""
    DEBUG = False
    SESSION_COOKIE_SECURE   = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


# Map string names to classes — used by app.py
config_map = {
    "development": DevelopmentConfig,
    "production":  ProductionConfig,
}

# The active config object imported by app.py
ActiveConfig = config_map.get(os.getenv("FLASK_ENV", "development"), DevelopmentConfig)
