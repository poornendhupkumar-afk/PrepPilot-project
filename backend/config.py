import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DEV_SECRET_KEY = "preppilot-dev-secret-change-in-production"

load_dotenv(BASE_DIR / ".env")


def normalize_cors_origins(raw: str) -> list[str]:
    origins: list[str] = []
    seen: set[str] = set()
    for part in (raw or "").split(","):
        cleaned = part.strip().rstrip("/")
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            origins.append(cleaned)
    return origins


def load_runtime_config() -> dict:
    load_dotenv(BASE_DIR / ".env")
    default_sqlite_path = BASE_DIR / "instance" / "preppilot.db"
    env_name = os.getenv("FLASK_ENV", "development").strip().lower()
    raw_secret = (os.getenv("SECRET_KEY") or "").strip()

    return {
        "ENV": env_name,
        "DEBUG": os.getenv("FLASK_DEBUG", "false").lower() == "true",
        "SECRET_KEY": raw_secret or DEV_SECRET_KEY,
        "TOKEN_MAX_AGE_SECONDS": int(os.getenv("TOKEN_MAX_AGE_SECONDS", str(7 * 24 * 3600))),
        "DATABASE_URL": os.getenv("DATABASE_URL") or f"sqlite:///{default_sqlite_path.as_posix()}",
        "OPENAI_API_KEY": (os.getenv("OPENAI_API_KEY") or "").strip(),
        "OPENAI_MODEL_FAST": os.getenv("OPENAI_MODEL_FAST", "gpt-4o-mini").strip(),
        "OPENAI_MODEL_EVAL": os.getenv("OPENAI_MODEL_EVAL", "gpt-4o-mini").strip(),
        "OPENAI_TIMEOUT_SECONDS": float(os.getenv("OPENAI_TIMEOUT_SECONDS", "45")),
        "CODE_EXECUTION_PROVIDER": os.getenv("CODE_EXECUTION_PROVIDER", "auto").strip().lower(),
        "JUDGE0_API_URL": (os.getenv("JUDGE0_API_URL") or "").strip().rstrip("/"),
        "JUDGE0_API_KEY": (os.getenv("JUDGE0_API_KEY") or "").strip(),
        "JUDGE0_API_HOST": (os.getenv("JUDGE0_API_HOST") or "").strip(),
        "PISTON_API_URL": os.getenv("PISTON_API_URL", "https://emkc.org/api/v2/piston").strip().rstrip("/"),
        "CODE_EXEC_TIMEOUT_SECONDS": float(os.getenv("CODE_EXEC_TIMEOUT_SECONDS", "5")),
        "CODE_EXEC_MEMORY_KB": int(os.getenv("CODE_EXEC_MEMORY_KB", "131072")),
        "RESEND_API_KEY": (os.getenv("RESEND_API_KEY") or "").strip(),
        "MAIL_FROM_EMAIL": (os.getenv("MAIL_FROM_EMAIL") or "").strip(),
        "APP_BASE_URL": (os.getenv("APP_BASE_URL") or "").strip().rstrip("/"),
        "UPLOAD_FOLDER": str(BASE_DIR / "uploads"),
        "MAX_CONTENT_LENGTH": int(os.getenv("MAX_UPLOAD_MB", "100")) * 1024 * 1024,
        "BASE_INTERVIEWER_VIDEO": str(BASE_DIR / "base_interviewer_video.mp4"),
        "CORS_ORIGINS": normalize_cors_origins(
            os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5000,http://127.0.0.1:5000",
            )
        ),
        "FRONTEND_DIST_DIR": BASE_DIR / "frontend" / "dist",
        "STATIC_DIR": BASE_DIR / "static",
        "TEMPLATES_DIR": BASE_DIR / "templates",
    }


class Config:
    BASE_DIR = BASE_DIR
    STATIC_DIR = BASE_DIR / "static"
    TEMPLATES_DIR = BASE_DIR / "templates"
