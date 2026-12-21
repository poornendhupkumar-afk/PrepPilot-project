from flask import Blueprint, g, jsonify, request
from sqlalchemy import select
from backend.database import get_db
from backend.models import ActivityLog, RoadmapTask, StudyRoadmap, utcnow
from backend.security import require_auth
from backend.services.roadmap_service import build_roadmap_payload, generate_adaptive_tasks

roadmap_bp = Blueprint("roadmap", __name__, url_prefix="/api/v1/roadmap")


def _clean_list(raw, max_items: int = 12) -> list[str]:
    if isinstance(raw, list):
        items = [str(x).strip() for x in raw]
    elif isinstance(raw, str):
        items = [part.strip() for part in raw.split(",")]
    else:
        return []
    out = []
    seen = set()
    for item in items:
        if item and item.lower() not in seen:
            seen.add(item.lower())
            out.append(item[:60])
        if len(out) >= max_items:
            break
    return out


@roadmap_bp.route("", methods=["GET"])
@require_auth
def get_roadmap():
    db = get_db()
    roadmap = db.execute(
        select(StudyRoadmap).where(StudyRoadmap.user_id == g.current_user.id)
    ).scalar_one_or_none()

    if not roadmap:
        return jsonify({"status": "success", "exists": False, "data": None})

    return jsonify({"status": "success", "exists": True, "data": build_roadmap_payload(roadmap)})


@roadmap_bp.route("/configure", methods=["POST"])
@require_auth
def configure_roadmap():
    data = request.get_json(silent=True) or {}
    profile = g.current_user.profile

    target_role = str(
        data.get("targetRole") or (profile.target_role if profile else "") or "Software Developer"
    ).strip()[:150]
    target_companies = _clean_list(
        data.get("targetCompanies")
        if "targetCompanies" in data
        else (profile.target_companies if profile else [])
    )
    expected_date = str(data.get("expectedPlacementDate") or "").strip()[:32] or None
    try:
        daily_minutes = max(20, min(300, int(data.get("dailyStudyMinutes") or (profile.daily_study_minutes if profile else 60))))
    except (TypeError, ValueError):
        daily_minutes = 60
    current_level = str(data.get("currentLevel") or "intermediate").strip().lower()
    if current_level not in ("beginner", "intermediate", "advanced"):
        current_level = "intermediate"
    focus_topics = _clean_list(data.get("focusTopics") or [])

    db = get_db()
    roadmap = db.execute(
        select(StudyRoadmap).where(StudyRoadmap.user_id == g.current_user.id)
    ).scalar_one_or_none()

    if not roadmap:
        roadmap = StudyRoadmap(user_id=g.current_user.id)
        db.add(roadmap)
        db.flush()

    roadmap.target_role = target_role
    roadmap.target_companies = target_companies
    roadmap.expected_placement_date = expected_date
    roadmap.daily_study_minutes = daily_minutes
    roadmap.current_level = current_level
    roadmap.focus_topics = focus_topics

    for old_task in list(roadmap.tasks):
        if not old_task.completed:
            db.delete(old_task)
    db.flush()

    new_tasks, summary = generate_adaptive_tasks(db, g.current_user, roadmap)
    for task in new_tasks:
        db.add(task)
    roadmap.adaptation_summary = summary
    db.add(
        ActivityLog(
            user_id=g.current_user.id,
            activity_type="roadmap_generated",
            metadata_json={"targetRole": target_role, "taskCount": len(new_tasks)},
        )
    )
    db.commit()
    db.refresh(roadmap)

    return jsonify({"status": "success", "exists": True, "data": build_roadmap_payload(roadmap)})


@roadmap_bp.route("/adapt", methods=["POST"])
@require_auth
def adapt_roadmap():
    db = get_db()
    roadmap = db.execute(
        select(StudyRoadmap).where(StudyRoadmap.user_id == g.current_user.id)
    ).scalar_one_or_none()
    if not roadmap:
        return jsonify({"status": "error", "message": "Configure a roadmap first."}), 404

    for old_task in list(roadmap.tasks):
        if not old_task.completed:
            db.delete(old_task)
    db.flush()

    new_tasks, summary = generate_adaptive_tasks(db, g.current_user, roadmap)
    for task in new_tasks:
        db.add(task)
    roadmap.adaptation_summary = summary
    db.commit()
    db.refresh(roadmap)

    return jsonify({"status": "success", "data": build_roadmap_payload(roadmap)})


@roadmap_bp.route("/tasks/<task_id>", methods=["PATCH"])
@require_auth
def toggle_roadmap_task(task_id: str):
    db = get_db()
    task = db.execute(
        select(RoadmapTask).where(
            RoadmapTask.id == task_id,
            RoadmapTask.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if not task:
        return jsonify({"status": "error", "message": "Roadmap task not found."}), 404

    data = request.get_json(silent=True) or {}
    next_done = bool(data.get("completed", not task.completed))
    task.completed = next_done
    task.completed_at = utcnow() if next_done else None

    if next_done:
        db.add(
            ActivityLog(
                user_id=g.current_user.id,
                activity_type="roadmap_task_completed",
                metadata_json={"taskId": task.id, "category": task.category},
            )
        )
    db.commit()

    roadmap = db.get(StudyRoadmap, task.roadmap_id)
    return jsonify({"status": "success", "task": task.to_dict(), "data": build_roadmap_payload(roadmap)})
