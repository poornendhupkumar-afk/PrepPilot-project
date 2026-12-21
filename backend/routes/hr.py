from flask import Blueprint, g, jsonify, request
from sqlalchemy import select
from backend.data.hr_bank import HR_CATEGORIES, find_hr_question
from backend.database import get_db
from backend.models import ActivityLog, HrStory
from backend.security import rate_limit, require_auth
from backend.services.coding_coach_service import review_hr_story

hr_bp = Blueprint("hr", __name__, url_prefix="/api/v1/hr")


@hr_bp.route("/questions", methods=["GET"])
@require_auth
def list_hr_questions():
    db = get_db()
    stories = (
        db.execute(select(HrStory).where(HrStory.user_id == g.current_user.id))
        .scalars()
        .all()
    )
    story_map = {s.question_id: s.to_dict() for s in stories}
    return jsonify(
        {
            "status": "success",
            "categories": HR_CATEGORIES,
            "stories": story_map,
        }
    )


@hr_bp.route("/stories/<question_id>", methods=["PUT"])
@require_auth
@rate_limit(limit=40, window_seconds=300, key_prefix="hr_story")
def save_and_review_hr_story(question_id: str):
    q_obj = find_hr_question(question_id)
    if not q_obj:
        return jsonify({"status": "error", "message": "HR question not found."}), 404

    data = request.get_json(silent=True) or {}
    situation = str(data.get("situation") or "").strip()[:1500]
    task = str(data.get("task") or "").strip()[:1500]
    action = str(data.get("action") or "").strip()[:2500]
    result = str(data.get("result") or "").strip()[:1500]
    run_review = bool(data.get("review", True))

    feedback = (
        review_hr_story(q_obj["question"], situation, task, action, result)
        if run_review
        else None
    )

    db = get_db()
    existing = db.execute(
        select(HrStory).where(
            HrStory.user_id == g.current_user.id,
            HrStory.question_id == question_id,
        )
    ).scalar_one_or_none()

    if existing:
        existing.situation = situation
        existing.task = task
        existing.action = action
        existing.result = result
        if feedback is not None:
            existing.feedback_json = feedback
        story = existing
    else:
        story = HrStory(
            user_id=g.current_user.id,
            question_id=question_id,
            question_text=q_obj["question"],
            situation=situation,
            task=task,
            action=action,
            result=result,
            feedback_json=feedback,
        )
        db.add(story)

    db.add(
        ActivityLog(
            user_id=g.current_user.id,
            activity_type="hr_story_updated",
            metadata_json={"questionId": question_id},
        )
    )
    db.commit()
    db.refresh(story)

    return jsonify({"status": "success", "story": story.to_dict()})
