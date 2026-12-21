from flask import Blueprint, g, jsonify
from backend.database import get_db
from backend.security import require_auth
from backend.services.readiness_analytics_service import build_readiness_analytics

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/v1/analytics")


@analytics_bp.route("/readiness", methods=["GET"])
@require_auth
def get_readiness():
    db = get_db()
    payload = build_readiness_analytics(db, g.current_user)
    return jsonify({"status": "success", "analytics": payload})
