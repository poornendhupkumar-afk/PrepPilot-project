from flask import Blueprint, g, jsonify
from backend.database import get_db
from backend.security import require_auth
from backend.services.analytics_service import build_dashboard_summary

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/v1/dashboard")


@dashboard_bp.route("", methods=["GET"])
@require_auth
def get_dashboard():
    db = get_db()
    summary = build_dashboard_summary(db, g.current_user)
    return jsonify({"status": "success", "dashboard": summary})
