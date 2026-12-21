import os
from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_from_directory
from backend.config import Config, DEV_SECRET_KEY, load_runtime_config, normalize_cors_origins
from backend.database import init_db, init_engine, remove_session
from backend.routes.analytics import analytics_bp
from backend.routes.auth import auth_bp
from backend.routes.campus import campus_bp
from backend.routes.coding import coding_bp
from backend.routes.dashboard import dashboard_bp
from backend.routes.health import health_bp
from backend.routes.hr import hr_bp
from backend.routes.interview import interview_bp
from backend.routes.learning import learning_bp
from backend.routes.profile import profile_bp
from backend.routes.projects import projects_bp
from backend.routes.resume import resume_bp
from backend.routes.roadmap import roadmap_bp


def create_app(config_override: dict | None = None) -> Flask:
    runtime_cfg = load_runtime_config()

    app = Flask(
        __name__,
        static_folder=str(Config.STATIC_DIR),
        static_url_path="/static",
        template_folder=str(Config.TEMPLATES_DIR),
    )
    app.config.update(runtime_cfg)
    if config_override:
        if isinstance(config_override.get("CORS_ORIGINS"), str):
            config_override = {
                **config_override,
                "CORS_ORIGINS": normalize_cors_origins(config_override["CORS_ORIGINS"]),
            }
        elif isinstance(config_override.get("CORS_ORIGINS"), list):
            config_override = {
                **config_override,
                "CORS_ORIGINS": [
                    str(o).strip().rstrip("/") for o in config_override["CORS_ORIGINS"] if str(o).strip()
                ],
            }
        app.config.update(config_override)

    if app.config.get("ENV") == "production":
        secret = str(app.config.get("SECRET_KEY") or "").strip()
        if not secret or secret == DEV_SECRET_KEY or len(secret) < 24:
            raise RuntimeError(
                "Production startup blocked: SECRET_KEY must be configured to a strong random value (at least 24 characters) and cannot use the development default."
            )

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    init_engine(app.config["DATABASE_URL"])
    init_db()
    app.teardown_appcontext(remove_session)

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(interview_bp)
    app.register_blueprint(learning_bp)
    app.register_blueprint(hr_bp)
    app.register_blueprint(coding_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(roadmap_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(campus_bp)

    @app.before_request
    def handle_cors_preflight():
        if request.method == "OPTIONS":
            return app.make_default_options_response()
        return None

    @app.after_request
    def apply_headers(response):
        origin = request.headers.get("Origin", "").strip().rstrip("/")
        allowed = [str(o).strip().rstrip("/") for o in app.config.get("CORS_ORIGINS", [])]
        if origin and (origin in allowed or "*" in allowed):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"

        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.errorhandler(413)
    def handle_file_too_large(_err):
        return jsonify({"status": "error", "message": "Uploaded file exceeds maximum allowed size."}), 413

    @app.errorhandler(500)
    def handle_internal_error(_err):
        if request.path.startswith("/api/"):
            return jsonify({"status": "error", "message": "An unexpected server error occurred. Please try again."}), 500
        return "Internal Server Error", 500

    dist_dir = Path(app.config["FRONTEND_DIST_DIR"])

    def _serve_spa_or_fallback(fallback_template: str):
        index_html = dist_dir / "index.html"
        if index_html.exists():
            return send_from_directory(str(dist_dir), "index.html")
        return render_template(fallback_template)

    @app.route("/")
    def root_index():
        return _serve_spa_or_fallback("landing.html")

    @app.route("/interview")
    def legacy_interview_page():
        return _serve_spa_or_fallback("index.html")

    @app.route("/assets/<path:filename>")
    def serve_frontend_assets(filename: str):
        assets_dir = dist_dir / "assets"
        if assets_dir.exists():
            return send_from_directory(str(assets_dir), filename)
        return jsonify({"status": "error", "message": "Asset not found"}), 404

    @app.route("/<path:subpath>")
    def spa_catch_all(subpath: str):
        if subpath.startswith("api/"):
            return jsonify({"status": "error", "message": "API endpoint not found."}), 404
        candidate = dist_dir / subpath
        if dist_dir.exists() and candidate.is_file():
            return send_from_directory(str(dist_dir), subpath)
        if (dist_dir / "index.html").exists():
            return send_from_directory(str(dist_dir), "index.html")
        return jsonify({"status": "error", "message": "Not found."}), 404

    return app
