from datetime import datetime, timedelta, timezone
import re
from flask import Blueprint, current_app, g, jsonify, make_response, request
from sqlalchemy import select
from backend.database import get_db
from backend.models import ActivityLog, PasswordResetToken, User, UserProfile, utcnow
from backend.security import (
    create_access_token,
    generate_reset_token,
    hash_password,
    hash_token,
    rate_limit,
    require_auth,
    verify_password,
)
from backend.services.email_service import is_email_configured, send_password_reset_email

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _attach_session_cookie(response, token: str):
    is_prod = current_app.config.get("ENV") == "production"
    response.set_cookie(
        "preppilot_token",
        token,
        max_age=current_app.config.get("TOKEN_MAX_AGE_SECONDS", 7 * 24 * 3600),
        httponly=True,
        samesite="None" if is_prod else "Lax",
        secure=is_prod,
        path="/",
    )
    return response


@auth_bp.route("/register", methods=["POST"])
@rate_limit(limit=15, window_seconds=300, key_prefix="register")
def register():
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("fullName") or "").strip()
    email = str(data.get("email") or "").strip().lower()
    password = str(data.get("password") or "")

    if len(full_name) < 2 or len(full_name) > 150:
        return jsonify({"status": "error", "message": "Please enter your full name (2-150 characters)."}), 400
    if not EMAIL_REGEX.match(email):
        return jsonify({"status": "error", "message": "Please provide a valid email address."}), 400
    if len(password) < 8:
        return jsonify({"status": "error", "message": "Password must be at least 8 characters long."}), 400

    db = get_db()
    existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing:
        return jsonify({"status": "error", "message": "An account with this email already exists."}), 409

    user = User(
        email=email,
        full_name=full_name,
        password_hash=hash_password(password),
        role="student",
        onboarding_completed=False,
        last_login_at=utcnow(),
    )
    user.profile = UserProfile()
    db.add(user)
    db.flush()
    db.add(ActivityLog(user_id=user.id, activity_type="account_created", metadata_json={}))
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)
    resp = make_response(
        jsonify({"status": "success", "token": token, "user": user.to_dict()}),
        201,
    )
    return _attach_session_cookie(resp, token)


@auth_bp.route("/login", methods=["POST"])
@rate_limit(limit=20, window_seconds=300, key_prefix="login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email") or "").strip().lower()
    password = str(data.get("password") or "")

    if not email or not password:
        return jsonify({"status": "error", "message": "Email and password are required."}), 400

    db = get_db()
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if not user or not user.is_active or not verify_password(user.password_hash, password):
        return jsonify({"status": "error", "message": "Invalid email or password."}), 401

    user.last_login_at = utcnow()
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)
    resp = make_response(
        jsonify({"status": "success", "token": token, "user": user.to_dict()}),
        200,
    )
    return _attach_session_cookie(resp, token)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    resp = make_response(jsonify({"status": "success", "message": "Signed out."}), 200)
    resp.delete_cookie("preppilot_token", path="/")
    return resp


@auth_bp.route("/me", methods=["GET"])
@require_auth
def me():
    return jsonify({"status": "success", "user": g.current_user.to_dict()})


@auth_bp.route("/password-reset/request", methods=["POST"])
@rate_limit(limit=10, window_seconds=300, key_prefix="reset_req")
def request_password_reset():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email") or "").strip().lower()
    if not EMAIL_REGEX.match(email):
        return jsonify({"status": "error", "message": "Please provide a valid email address."}), 400

    is_prod = current_app.config.get("ENV") == "production"
    email_ready = is_email_configured()

    if is_prod and not email_ready:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": (
                        "Password reset email delivery is not configured on this server yet. "
                        "Please contact your administrator or configure RESEND_API_KEY and MAIL_FROM_EMAIL."
                    ),
                }
            ),
            503,
        )

    db = get_db()
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    dev_token = None

    if user and user.is_active:
        raw_token, token_hash_val = generate_reset_token()
        reset_record = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash_val,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
            used=False,
        )
        db.add(reset_record)
        db.commit()

        if email_ready:
            sent, err = send_password_reset_email(user.email, user.full_name, raw_token)
            if not sent:
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": f"Could not send password reset email right now ({err}). Please try again later.",
                        }
                    ),
                    503,
                )
        elif not is_prod:
            dev_token = raw_token

    payload = {
        "status": "success",
        "message": (
            "If an account exists for that email, password reset instructions have been sent."
            if email_ready
            else "Development mode: reset token generated locally because email delivery is not configured."
        ),
    }
    if dev_token:
        payload["devResetToken"] = dev_token
        payload["devNote"] = "Development mode only: paste this token below to verify password reset."
    return jsonify(payload), 200


@auth_bp.route("/password-reset/confirm", methods=["POST"])
@rate_limit(limit=10, window_seconds=300, key_prefix="reset_confirm")
def confirm_password_reset():
    data = request.get_json(silent=True) or {}
    raw_token = str(data.get("token") or "").strip()
    new_password = str(data.get("newPassword") or "")

    if not raw_token:
        return jsonify({"status": "error", "message": "Reset token is required."}), 400
    if len(new_password) < 8:
        return jsonify({"status": "error", "message": "New password must be at least 8 characters long."}), 400

    db = get_db()
    token_record = db.execute(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(raw_token))
    ).scalar_one_or_none()

    if not token_record or token_record.used:
        return jsonify({"status": "error", "message": "Reset token is invalid or already used."}), 400

    expires_at = token_record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        return jsonify({"status": "error", "message": "Reset token has expired. Please request a new one."}), 400

    user = db.get(User, token_record.user_id)
    if not user:
        return jsonify({"status": "error", "message": "Account not found."}), 404

    user.password_hash = hash_password(new_password)
    token_record.used = True
    db.commit()

    return jsonify({"status": "success", "message": "Password updated successfully. You can now log in."}), 200


@auth_bp.route("/account", methods=["DELETE"])
@require_auth
def delete_account():
    data = request.get_json(silent=True) or {}
    password = str(data.get("password") or "")
    user = g.current_user

    if not verify_password(user.password_hash, password):
        return jsonify({"status": "error", "message": "Password confirmation failed."}), 403

    db = get_db()
    db.delete(user)
    db.commit()

    resp = make_response(
        jsonify({"status": "success", "message": "Your account and private preparation records have been permanently deleted."}),
        200,
    )
    resp.delete_cookie("preppilot_token", path="/")
    return resp
