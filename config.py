import os
from dotenv import load_dotenv

load_dotenv()  # reads .env in the project root if present


class Config:
    # Flask
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    SESSION_PERMANENT = True
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7  # 7 days for "remember me"

    # TiDB / MySQL connection (TiDB Cloud typically uses port 4000 + SSL)
    DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.environ.get("DB_PORT", 4000))
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "shopsphere")
    DB_SSL_CA = os.environ.get("DB_SSL_CA")  # path to CA cert, required by TiDB Cloud

    # Uploads
    UPLOAD_FOLDER = os.path.join("static", "uploads")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB

    # Pagination
    PRODUCTS_PER_PAGE = 12
