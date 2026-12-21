from flask import Blueprint, current_app, jsonify
from sqlalchemy import text
from backend.database import get_db
from backend.services.ai_service import get_openai_client
from backend.services.code_execution_service import get_execution_engine_status
from backend.services.email_service import is_email_configured

health_bp = Blueprint("health", __name__)


@health_bp.route("/api/v1/health", methods=["GET"])
def health_check():
    db_ok = True
    try:
        db = get_db()
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    return jsonify(
        {
            "status": "ok" if db_ok else "degraded",
            "database": "connected" if db_ok else "error",
            "aiConfigured": get_openai_client() is not None,
            "emailConfigured": is_email_configured(),
            "codeExecution": get_execution_engine_status(),
            "environment": current_app.config.get("ENV", "development"),
        }
    )
