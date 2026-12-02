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
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes = 15)
    JWT_TOKEN_LOCATION = ["headers","cookies"]
    JWT_COOKIE_SECURE = False #Production must use HTTPS and True
    JWT_COOKIE_CSRF_PROTECT = True 
    SQLALCHEMY_TRACK_MODIFICATIONS = False