from flask import Blueprint, g, jsonify, request
from sqlalchemy import desc, select
from backend.data.technical_bank import get_branch_list, get_subject_detail
from backend.database import get_db
from backend.models import ActivityLog, QuestionReport, QuizAttempt
from backend.security import require_auth

learning_bp = Blueprint("learning", __name__, url_prefix="/api/v1/learning")


@learning_bp.route("/branches", methods=["GET"])
@require_auth
def list_branches():
    db = get_db()
    attempts = (
        db.execute(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == g.current_user.id)
            .order_by(desc(QuizAttempt.created_at))
            .limit(40)
        )
        .scalars()
        .all()
    )
    best_by_subject: dict[str, float] = {}
    for att in attempts:
        cur = best_by_subject.get(att.subject_slug)
        if cur is None or att.score_pct > cur:
            best_by_subject[att.subject_slug] = round(att.score_pct, 1)

    return jsonify(
        {
            "status": "success",
            "branches": get_branch_list(),
            "bestScores": best_by_subject,
            "recentAttempts": [a.to_dict() for a in attempts[:8]],
        }
    )


@learning_bp.route("/subjects/<branch_slug>/<subject_slug>", methods=["GET"])
@require_auth
def get_subject(branch_slug: str, subject_slug: str):
    detail = get_subject_detail(branch_slug, subject_slug)
    if not detail:
        return jsonify({"status": "error", "message": "Subject not found."}), 404

    sanitized_topics = []
    for topic in detail["topics"]:
        sanitized_mcqs = [
            {
                "id": mcq["id"],
                "difficulty": mcq["difficulty"],
                "question": mcq["question"],
                "options": mcq["options"],
            }
            for mcq in topic["mcqs"]
        ]
        sanitized_topics.append(
            {
                "slug": topic["slug"],
                "name": topic["name"],
                "concept": topic["concept"],
                "qa": topic["qa"],
                "mcqs": sanitized_mcqs,
            }
        )

    db = get_db()
    attempts = (
        db.execute(
            select(QuizAttempt)
            .where(
                QuizAttempt.user_id == g.current_user.id,
                QuizAttempt.subject_slug == subject_slug,
            )
            .order_by(desc(QuizAttempt.created_at))
            .limit(10)
        )
        .scalars()
        .all()
    )

    return jsonify(
        {
            "status": "success",
            "subject": {
                "branchSlug": detail["branchSlug"],
                "branchName": detail["branchName"],
                "slug": detail["slug"],
                "name": detail["name"],
                "summary": detail["summary"],
                "topics": sanitized_topics,
            },
            "attempts": [a.to_dict() for a in attempts],
        }
    )


@learning_bp.route("/quiz/submit", methods=["POST"])
@require_auth
def submit_quiz():
    data = request.get_json(silent=True) or {}
    branch_slug = str(data.get("branchSlug") or "").strip()
    subject_slug = str(data.get("subjectSlug") or "").strip()
    topic_slug = str(data.get("topicSlug") or "").strip() or None
    submitted_answers = data.get("answers") or {}

    if not isinstance(submitted_answers, dict):
        return jsonify({"status": "error", "message": "Answers must be a key-value map."}), 400

    detail = get_subject_detail(branch_slug, subject_slug)
    if not detail:
        return jsonify({"status": "error", "message": "Subject not found."}), 404

    mcqs = []
    for topic in detail["topics"]:
        if topic_slug and topic["slug"] != topic_slug:
            continue
        mcqs.extend(topic["mcqs"])

    if not mcqs:
        return jsonify({"status": "error", "message": "No quiz questions available for this topic."}), 400

    correct_count = 0
    graded = []
    for mcq in mcqs:
        chosen = submitted_answers.get(mcq["id"])
        is_correct = isinstance(chosen, int) and chosen == mcq["correctIndex"]
        if is_correct:
            correct_count += 1
        graded.append(
            {
                "id": mcq["id"],
                "question": mcq["question"],
                "chosenIndex": chosen if isinstance(chosen, int) else None,
                "correctIndex": mcq["correctIndex"],
                "isCorrect": is_correct,
                "explanation": mcq["explanation"],
            }
        )

    total = len(mcqs)
    score_pct = round((correct_count / total) * 100.0, 1)

    db = get_db()
    attempt = QuizAttempt(
        user_id=g.current_user.id,
        branch=branch_slug,
        subject_slug=subject_slug,
        topic_slug=topic_slug,
        correct_count=correct_count,
        total_count=total,
        score_pct=score_pct,
        answers_json={"graded": graded},
    )
    db.add(attempt)
    db.add(
        ActivityLog(
            user_id=g.current_user.id,
            activity_type="quiz_completed",
            metadata_json={"subject": subject_slug, "scorePct": score_pct},
        )
    )
    db.commit()
    db.refresh(attempt)

    return jsonify(
        {
            "status": "success",
            "attempt": attempt.to_dict(),
            "graded": graded,
        }
    )


@learning_bp.route("/report", methods=["POST"])
@require_auth
def report_question():
    data = request.get_json(silent=True) or {}
    content_type = str(data.get("contentType") or "technical").strip()[:32]
    item_id = str(data.get("itemId") or "").strip()[:120]
    reason = str(data.get("reason") or "Inaccurate or unclear").strip()[:120]
    details = str(data.get("details") or "").strip()[:1000] or None

    if not item_id:
        return jsonify({"status": "error", "message": "itemId is required."}), 400

    db = get_db()
    db.add(
        QuestionReport(
            user_id=g.current_user.id,
            content_type=content_type,
            item_id=item_id,
            reason=reason,
            details=details,
        )
    )
    db.commit()
    return jsonify({"status": "success", "message": "Thank you. Your report has been logged for review."}), 201
