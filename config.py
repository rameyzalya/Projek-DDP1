import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, ".env"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    # default: SQLite di folder instance/. Bisa diganti lewat DATABASE_URL di .env
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///findit.db")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"   # cookie tidak ikut request lintas-situs (anti-CSRF dasar)
    UPLOAD_FOLDER = os.path.join(basedir, "app", "static", "uploads")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # maks foto 5 MB
