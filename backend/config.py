
import os
from pathlib import Path
from dotenv import load_dotenv
from datetime import timedelta

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


class Config:
    SQLALCHEMY_DATABASE_URI = (
        f"postgresql+psycopg://{os.getenv('DB_USER')}:"
        f"{os.getenv('DB_PASSWORD')}@"
        f"{os.getenv('DB_HOST')}:"
        f"{os.getenv('DB_PORT')}/"
        f"{os.getenv('DB_NAME')}"
    )

    JWT_SECRET_KEY = os.getenv("JWT_KEY")

    # Access token expires after 15 minutes
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)

    # Refresh token expires after 7 days
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)

    JWT_TOKEN_LOCATION = ["headers", "cookies"]

    JWT_COOKIE_SECURE = False  # True in production with HTTPS
    JWT_COOKIE_CSRF_PROTECT = True

    # Make cookies persistent instead of session-only cookies
    JWT_SESSION_COOKIE = False

    SQLALCHEMY_TRACK_MODIFICATIONS = False
