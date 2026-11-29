import os
from dotenv import load_dotenv
from urllib.parse import quote

load_dotenv()

# LLM configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL", "gemini-3.5-flash-lite"
)

GEMINI_FALLBACK_MODEL = os.getenv(
    "GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite"
)

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "gemini-embedding-2"
)

# Monitoring API configuration
MONITORING_API_URL = os.getenv(
    "MONITORING_API_URL", "http://127.0.0.1:8001"
)

# Local database configuration
DATABASE_URL = os.getenv("DATABASE_URL")

# AWS RDS configuration
if not DATABASE_URL and os.getenv("DB_HOST"):

    DB_HOST = os.environ["DB_HOST"]
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.environ["DB_NAME"]
    DB_USER = os.environ["DB_USER"]
    DB_PASSWORD = os.environ["DB_PASSWORD"]

    encoded_password = quote(DB_PASSWORD, safe="")
    encoded_user = quote(DB_USER, safe="")

    DATABASE_URL = (
        f"postgresql+psycopg://"
        f"{encoded_user}:{encoded_password}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        f"?sslmode=verify-full"
        f"&sslrootcert=/certs/global-bundle.pem"
    )

# Mandatory configuration validation
if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing.")