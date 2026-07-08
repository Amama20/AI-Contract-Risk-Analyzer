"""
Application configuration.
All settings are loaded from environment variables (see .env.example).
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    # --- App ---
    APP_NAME: str = "AI Contract & Legal Document Risk Analyzer"
    ENV: str = os.getenv("ENV", "development")

    # --- Security / Auth ---
    SECRET_KEY: str = os.getenv("SECRET_KEY", "CHANGE_ME_SUPER_SECRET_KEY_12345")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 12  # 12 hours

    # --- Database ---
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'storage' / 'app.db'}"
    )

    # --- File storage ---
    UPLOAD_DIR: str = str(BASE_DIR / "storage" / "uploads")
    REPORT_DIR: str = str(BASE_DIR / "storage" / "reports")
    VECTOR_DIR: str = str(BASE_DIR / "storage" / "vector_db")
    MAX_FILE_SIZE_MB: int = 20
    ALLOWED_EXTENSIONS: tuple = (".pdf", ".docx", ".txt")

    # --- LLM Providers (all optional; app degrades gracefully if absent) ---
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "auto")  # auto|gemini|openai|ollama|rule_based

    # --- Vector search ---
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

# Ensure storage directories exist
for _d in (settings.UPLOAD_DIR, settings.REPORT_DIR, settings.VECTOR_DIR):
    Path(_d).mkdir(parents=True, exist_ok=True)
