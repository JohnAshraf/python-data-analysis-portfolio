"""
Database connection helper: credentials come from environment variables (or a local .env file), never from code.

    DB_HOST (default 127.0.0.1)   DB_PORT (default 3306)   DB_USER (default root)
    DB_PASSWORD (required)        DB_NAME (optional)

Copy `.env.example` to `.env` and fill it in. `.env` is listed in `.gitignore`, so it is never committed.
"""
import os
from urllib.parse import quote_plus
from sqlalchemy import create_engine

try:                                    # optional convenience: load a local .env file if python-dotenv is installed
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def get_engine(database: str | None = None):
    password = os.environ.get("DB_PASSWORD")
    if password is None:
        raise RuntimeError("Set DB_PASSWORD (environment variable or .env file). Credentials are never stored in the notebooks.")
    user = os.environ.get("DB_USER", "root"); host = os.environ.get("DB_HOST", "127.0.0.1"); port = os.environ.get("DB_PORT", "3306")
    db = database or os.environ.get("DB_NAME", "")
    return create_engine(f"mysql+pymysql://{quote_plus(user)}:{quote_plus(password)}@{host}:{port}/{db}", pool_pre_ping=True)
