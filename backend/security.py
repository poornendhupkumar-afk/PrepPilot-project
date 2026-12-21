from collections import defaultdict, deque
from functools import wraps
import hashlib
import secrets
import time
from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash
from backend.database import get_db
from backend.models import User

_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="scrypt")


def verify_password(password_hash: str, password: str) -> bool:
    return check_password_hash(password_hash, password)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_reset_token() -> tuple[str, str]:
    raw_token = secrets.token_urlsafe(32)
    return raw_token, hash_token(raw_token)


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="preppilot-auth-v1")


def create_access_token(user_id: str) -> str:
    return _serializer().dumps({"uid": user_id})


def decode_access_token(token: str) -> str | None:
    max_age = current_app.config.get("TOKEN_MAX_AGE_SECONDS", 7 * 24 * 3600)
    try:
        payload = _serializer().loads(token, max_age=max_age)
        return payload.get("uid")
    except (BadSignature, SignatureExpired):
        return None


def extract_token_from_request() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    cookie_token = request.cookies.get("preppilot_token")
    if cookie_token:
        return cookie_token
    return None


def get_optional_user() -> User | None:
    token = extract_token_from_request()
    if not token:
        return None
    user_id = decode_access_token(token)
    if not user_id:
        return None
    db = get_db()
    user = db.get(User, user_id)
    if user and user.is_active:
        return user
    return None


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_optional_user()
        if not user:
            return jsonify({"status": "error", "message": "Authentication required."}), 401
        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def rate_limit(limit: int, window_seconds: int, key_prefix: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
            bucket_key = f"{key_prefix}:{client_ip}"
            now = time.time()
            bucket = _rate_buckets[bucket_key]
            cutoff = now - window_seconds
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": "Too many requests. Please wait a moment and try again.",
                        }
                    ),
                    429,
                )
            bucket.append(now)
            return fn(*args, **kwargs)

        return wrapper

    return decorator
