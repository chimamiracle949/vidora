"""
Central configuration for Vidora, read from environment variables so the exact
same image runs locally (docker-compose) and on Azure Container Apps.
"""
import os


def _bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes", "on")


class Config:
    # Flask
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_MB", "200")) * 1024 * 1024

    # PostgreSQL (relational store) -- SQLAlchemy URL
    # e.g. postgresql+psycopg2://user:pass@host:5432/vidora?sslmode=require
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql+psycopg2://vidora:vidora@localhost:5432/vidora"
    )
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 300}
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Azure Blob Storage (video files + thumbnails)
    STORAGE_CONNECTION_STRING = os.environ.get("STORAGE_CONNECTION_STRING", "")
    VIDEO_CONTAINER = os.environ.get("VIDEO_CONTAINER", "media")

    # Azure Cache for Redis (dashboard cache -- a scalability feature)
    REDIS_URL = os.environ.get("REDIS_URL", "")
    CACHE_TTL = int(os.environ.get("CACHE_TTL", "30"))

    # Azure AI Vision (Image Analysis) -- auto-tags each video's thumbnail
    VISION_ENDPOINT = os.environ.get("VISION_ENDPOINT", "")
    VISION_KEY = os.environ.get("VISION_KEY", "")

    # media
    ALLOWED_EXT = {"mp4", "webm", "mov", "m4v"}
    GENRES = ["Action", "Comedy", "Documentary", "Drama", "Education",
              "Music", "Sports", "Technology", "Vlog", "Other"]
    AGE_RATINGS = ["U", "PG", "12", "15", "18"]
