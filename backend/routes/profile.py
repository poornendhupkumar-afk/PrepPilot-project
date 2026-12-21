from flask import Blueprint, g, jsonify, request
from backend.database import get_db
from backend.models import UserProfile
from backend.security import require_auth

profile_bp = Blueprint("profile", __name__, url_prefix="/api/v1/profile")


def _clean_string_list(value, max_items: int = 20) -> list[str]:
    if isinstance(value, str):
        items = [part.strip() for part in value.split(",")]
    elif isinstance(value, list):
        items = [str(part).strip() for part in value]
    else:
        return []
    deduped = []
    seen = set()
    for item in items:
        if item and item.lower() not in seen:
            seen.add(item.lower())
            deduped.append(item[:60])
        if len(deduped) >= max_items:
            break
    return deduped


@profile_bp.route("", methods=["GET"])
@require_auth
def get_profile():
    user = g.current_user
    if not user.profile:
        db = get_db()
        user.profile = UserProfile(user_id=user.id)
        db.add(user.profile)
        db.commit()
    return jsonify({"status": "success", "user": user.to_dict()})


@profile_bp.route("", methods=["PUT"])
@require_auth
def update_profile():
    data = request.get_json(silent=True) or {}
    db = get_db()
    user = g.current_user
    if not user.profile:
        user.profile = UserProfile(user_id=user.id)
        db.add(user.profile)

    if "fullName" in data:
        full_name = str(data.get("fullName") or "").strip()
        if len(full_name) < 2 or len(full_name) > 150:
            return jsonify({"status": "error", "message": "Full name must be 2-150 characters."}), 400
        user.full_name = full_name

    profile = user.profile
    if "collegeName" in data:
        profile.college_name = str(data.get("collegeName") or "").strip()[:200] or None
    if "degree" in data:
        profile.degree = str(data.get("degree") or "").strip()[:120] or None
    if "branch" in data:
        profile.branch = str(data.get("branch") or "").strip()[:120] or None
    if "academicYear" in data:
        profile.academic_year = str(data.get("academicYear") or "").strip()[:60] or None
    if "graduationYear" in data:
        raw_year = data.get("graduationYear")
        if raw_year in (None, ""):
            profile.graduation_year = None
        else:
            try:
                year_val = int(raw_year)
                if 2000 <= year_val <= 2040:
                    profile.graduation_year = year_val
            except (TypeError, ValueError):
                return jsonify({"status": "error", "message": "Graduation year must be a valid year."}), 400
    if "technicalSkills" in data:
        profile.technical_skills = _clean_string_list(data.get("technicalSkills"))
    if "preferredLanguages" in data:
        profile.preferred_languages = _clean_string_list(data.get("preferredLanguages"))
    if "targetRole" in data:
        profile.target_role = str(data.get("targetRole") or "").strip()[:150] or None
    if "targetCompanies" in data:
        profile.target_companies = _clean_string_list(data.get("targetCompanies"))
    if "preparationGoals" in data:
        profile.preparation_goals = str(data.get("preparationGoals") or "").strip()[:1000] or None
    if "dailyStudyMinutes" in data:
        try:
            mins = int(data.get("dailyStudyMinutes"))
            profile.daily_study_minutes = max(15, min(600, mins))
        except (TypeError, ValueError):
            pass
    if "allowVideoAnalysis" in data:
        profile.allow_video_analysis = bool(data.get("allowVideoAnalysis"))
    if "allowRecordingStorage" in data:
        profile.allow_recording_storage = bool(data.get("allowRecordingStorage"))
    if "onboardingCompleted" in data:
        user.onboarding_completed = bool(data.get("onboardingCompleted"))

    db.commit()
    db.refresh(user)
    return jsonify({"status": "success", "user": user.to_dict()})
