from flask import current_app
import requests


def is_email_configured() -> bool:
    api_key = str(current_app.config.get("RESEND_API_KEY") or "").strip()
    sender = str(current_app.config.get("MAIL_FROM_EMAIL") or "").strip()
    return bool(api_key and sender)


def send_password_reset_email(to_email: str, full_name: str, raw_token: str) -> tuple[bool, str | None]:
    if not is_email_configured():
        return False, "Transactional email provider is not configured."

    api_key = current_app.config["RESEND_API_KEY"]
    sender = current_app.config["MAIL_FROM_EMAIL"]
    app_url = current_app.config.get("APP_BASE_URL") or ""
    reset_hint = f"{app_url}/forgot-password" if app_url else "the PrepPilot password reset page"

    body_text = (
        f"Hi {full_name},\n\n"
        "A password reset was requested for your PrepPilot AI account.\n\n"
        f"Reset Token (expires in 30 minutes):\n{raw_token}\n\n"
        f"Paste this token on {reset_hint} to set a new password.\n"
        "If you did not request this, you can safely ignore this email."
    )

    try:
        resp = requests.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": sender,
                "to": [to_email],
                "subject": "PrepPilot AI — Password Reset Token",
                "text": body_text,
            },
            timeout=10,
        )
        if 200 <= resp.status_code < 300:
            return True, None
        return False, f"Email provider returned HTTP {resp.status_code}."
    except Exception as exc:
        return False, f"Email delivery error: {exc.__class__.__name__}"
