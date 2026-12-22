from collections import OrderedDict
import json
import threading
import uuid
from flask import Blueprint, current_app, g, jsonify, request, send_from_directory
from sqlalchemy import desc, select
from werkzeug.utils import secure_filename
from backend.database import get_db
from backend.models import ActivityLog, InterviewAnswer, InterviewSession, utcnow
from backend.security import rate_limit, require_auth
from backend.services.ai_service import (
    analyze_speech_metrics,
    evaluate_interview_answer,
    extract_score_from_feedback,
    generate_interview_question,
    generate_overall_interview_summary,
    transcribe_media_file,
)
from backend.services.media_service import (
    cleanup_temp_file,
    generate_presenter_video_file,
    save_validated_media_upload,
)

interview_bp = Blueprint("interview", __name__)

MAX_CACHED_JOBS = 100
_analysis_jobs: OrderedDict[str, dict] = OrderedDict()
_jobs_lock = threading.Lock()

def _store_job(job_id: str, payload: dict):
    with _jobs_lock:
        _analysis_jobs[job_id] = payload
        _analysis_jobs.move_to_end(job_id)
        while len(_analysis_jobs) > MAX_CACHED_JOBS:
            _analysis_jobs.popitem(last=False)


def _get_job(job_id: str) -> dict:
    with _jobs_lock:
        return _analysis_jobs.get(job_id, {"status": "pending"})


def _parse_optional_json(raw: str | None) -> dict | None:
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _parse_optional_float(raw) -> float | None:
    if raw in (None, ""):
        return None
    try:
        val = float(raw)
        return val if val >= 0 else None
    except (TypeError, ValueError):
        return None


def _is_media_client_error(message: str | None) -> bool:
    if not message:
        return False
    lowered = message.lower()
    return any(
        token in lowered
        for token in (
            "unsupported or invalid audio",
            "audio recording is empty",
            "audio recording is too short",
            "exceeds the 25 mb",
            "could not be transcribed because the media stream was invalid",
        )
    )


def _save_temp_media(file_storage) -> tuple[dict | None, str | None]:
    return save_validated_media_upload(file_storage)


@interview_bp.route("/generate", methods=["POST"])
@interview_bp.route("/api/v1/interviews/generate", methods=["POST"])
@rate_limit(limit=60, window_seconds=300, key_prefix="generate_q")
def generate_question():
    data = request.get_json(silent=True) or {}
    role = str(data.get("role") or "Software Developer").strip()[:120]
    difficulty = str(data.get("difficulty") or "Medium").strip()[:32]
    category = str(data.get("category") or "technical").strip().lower()[:40]
    branch = str(data.get("branch") or "").strip()[:120] or None
    used_questions = data.get("usedQuestions") or []
    previous_answer = str(data.get("previousAnswer") or "").strip()[:800] or None

    question, ai_generated = generate_interview_question(
        role=role,
        difficulty=difficulty,
        category=category,
        branch=branch,
        used_questions=used_questions if isinstance(used_questions, list) else [],
        previous_answer=previous_answer,
    )
    return jsonify({"response": question, "question": question, "aiGenerated": ai_generated})


@interview_bp.route("/evaluate_text", methods=["POST"])
@interview_bp.route("/api/v1/interviews/evaluate/text", methods=["POST"])
@rate_limit(limit=60, window_seconds=300, key_prefix="eval_text")
def evaluate_text():
    data = request.get_json(silent=True) or {}
    question = str(data.get("question") or "").strip()
    answer = str(data.get("answer") or "").strip()
    role = str(data.get("role") or "Software Developer").strip()[:120]
    category = str(data.get("category") or "technical").strip()[:40]
    duration_seconds = _parse_optional_float(data.get("durationSeconds"))

    if not answer:
        return jsonify({"status": "error", "message": "Answer text cannot be empty."}), 400

    evaluation = evaluate_interview_answer(
        question=question,
        answer=answer,
        mode="text",
        role=role,
        category=category,
        duration_seconds=duration_seconds,
    )
    return jsonify(
        {
            "status": "success",
            "feedback": evaluation["formattedText"],
            "evaluation": evaluation,
            "score": evaluation["score"],
        }
    )


@interview_bp.route("/evaluate_audio", methods=["POST"])
@interview_bp.route("/api/v1/interviews/evaluate/audio", methods=["POST"])
@rate_limit(limit=40, window_seconds=300, key_prefix="eval_audio")
def evaluate_audio():
    audio_file = request.files.get("audio")
    question = request.form.get("question", "")
    role = request.form.get("role", "Software Developer")
    category = request.form.get("category", "technical")
    duration_seconds = _parse_optional_float(request.form.get("duration_seconds"))

    if not audio_file:
        return jsonify({"status": "error", "message": "No audio recording received."}), 400

    media_info, err = _save_temp_media(audio_file)
    if err or not media_info:
        return jsonify({"status": "error", "message": err or "Invalid audio file."}), 400

    try:
        transcript, t_err = transcribe_media_file(
            media_info["path"],
            filename=media_info["filename"],
            content_type=media_info["mime_type"],
        )
    finally:
        cleanup_temp_file(media_info["path"])

    if t_err or transcript is None:
        status_code = 400 if _is_media_client_error(t_err) else 503
        return jsonify({"status": "error", "message": t_err or "Transcription failed."}), status_code

    evaluation = evaluate_interview_answer(
        question=question,
        answer=transcript,
        mode="audio",
        role=role,
        category=category,
        duration_seconds=duration_seconds,
    )
    return jsonify(
        {
            "status": "success",
            "feedback": evaluation["formattedText"],
            "transcript": transcript,
            "evaluation": evaluation,
            "score": evaluation["score"],
        }
    )


@interview_bp.route("/evaluate_video", methods=["POST"])
@interview_bp.route("/api/v1/interviews/evaluate/video", methods=["POST"])
@rate_limit(limit=40, window_seconds=300, key_prefix="eval_video")
def evaluate_video():
    video_file = request.files.get("video") or request.files.get("audio")
    question = request.form.get("question", "")
    role = request.form.get("role", "Software Developer")
    category = request.form.get("category", "technical")
    non_verbal_legacy = request.form.get("non_verbal", "")
    presentation_metrics = _parse_optional_json(request.form.get("presentation_metrics"))
    duration_seconds = _parse_optional_float(request.form.get("duration_seconds"))

    if not video_file:
        return jsonify({"status": "error", "message": "No video recording received."}), 400

    media_info, err = _save_temp_media(video_file)
    if err or not media_info:
        return jsonify({"status": "error", "message": err or "Invalid video file."}), 400

    try:
        transcript, t_err = transcribe_media_file(
            media_info["path"],
            filename=media_info["filename"],
            content_type=media_info["mime_type"],
        )
    finally:
        cleanup_temp_file(media_info["path"])

    if t_err or transcript is None:
        status_code = 400 if _is_media_client_error(t_err) else 503
        return jsonify({"status": "error", "message": t_err or "Transcription failed."}), status_code

    evaluation = evaluate_interview_answer(
        question=question,
        answer=transcript,
        mode="video",
        role=role,
        category=category,
        duration_seconds=duration_seconds,
        presentation_metrics=presentation_metrics,
        non_verbal_legacy=non_verbal_legacy,
    )
    return jsonify(
        {
            "status": "success",
            "feedback": evaluation["formattedText"],
            "transcript": transcript,
            "evaluation": evaluation,
            "score": evaluation["score"],
        }
    )


def _run_background_eval(app_obj, job_id: str, question: str, transcript: str, mode: str, presentation_metrics: dict | None, non_verbal: str):
    with app_obj.app_context():
        try:
            evaluation = evaluate_interview_answer(
                question=question,
                answer=transcript,
                mode=mode,
                presentation_metrics=presentation_metrics,
                non_verbal_legacy=non_verbal,
            )
            _store_job(
                job_id,
                {
                    "status": "done",
                    "feedback": evaluation["formattedText"],
                    "evaluation": evaluation,
                    "transcript": transcript,
                },
            )
        except Exception as exc:
            _store_job(job_id, {"status": "error", "message": str(exc), "transcript": transcript})


@interview_bp.route("/evaluate_audio_quick", methods=["POST"])
def evaluate_audio_quick():
    audio_file = request.files.get("audio")
    question = request.form.get("question", "")
    if not audio_file:
        return jsonify({"status": "error", "message": "No audio"}), 400

    media_info, err = _save_temp_media(audio_file)
    if err or not media_info:
        return jsonify({"status": "error", "message": err or "Invalid audio"}), 400
    try:
        transcript, t_err = transcribe_media_file(
            media_info["path"],
            filename=media_info["filename"],
            content_type=media_info["mime_type"],
        )
    finally:
        cleanup_temp_file(media_info["path"])

    if t_err or transcript is None:
        status_code = 400 if _is_media_client_error(t_err) else 503
        return jsonify({"status": "error", "message": t_err or "Transcription failed"}), status_code

    metrics = analyze_speech_metrics(transcript)
    quick_feedback = (
        f"Quick check: {metrics['wordCount']} words detected • "
        f"Fillers: {metrics['fillerCount']} • Generating full structured evaluation."
    )
    job_id = str(uuid.uuid4())
    _store_job(job_id, {"status": "pending"})
    app_obj = current_app._get_current_object()
    threading.Thread(
        target=_run_background_eval,
        args=(app_obj, job_id, question, transcript, "audio", None, ""),
        daemon=True,
    ).start()
    return jsonify(
        {
            "status": "queued",
            "job_id": job_id,
            "quick_feedback": quick_feedback,
            "transcript": transcript,
            "speechMetrics": metrics,
        }
    )


@interview_bp.route("/evaluate_video_quick", methods=["POST"])
def evaluate_video_quick():
    video_file = request.files.get("video") or request.files.get("audio")
    question = request.form.get("question", "")
    non_verbal = request.form.get("non_verbal", "")
    presentation_metrics = _parse_optional_json(request.form.get("presentation_metrics"))
    if not video_file:
        return jsonify({"status": "error", "message": "No video"}), 400

    media_info, err = _save_temp_media(video_file)
    if err or not media_info:
        return jsonify({"status": "error", "message": err or "Invalid video"}), 400
    try:
        transcript, t_err = transcribe_media_file(
            media_info["path"],
            filename=media_info["filename"],
            content_type=media_info["mime_type"],
        )
    finally:
        cleanup_temp_file(media_info["path"])

    if t_err or transcript is None:
        status_code = 400 if _is_media_client_error(t_err) else 503
        return jsonify({"status": "error", "message": t_err or "Transcription failed"}), status_code

    metrics = analyze_speech_metrics(transcript)
    quick_feedback = (
        f"Quick check: {metrics['wordCount']} words detected • "
        f"Fillers: {metrics['fillerCount']} • Generating full structured evaluation."
    )
    job_id = str(uuid.uuid4())
    _store_job(job_id, {"status": "pending"})
    app_obj = current_app._get_current_object()
    threading.Thread(
        target=_run_background_eval,
        args=(app_obj, job_id, question, transcript, "video", presentation_metrics, non_verbal),
        daemon=True,
    ).start()
    return jsonify(
        {
            "status": "queued",
            "job_id": job_id,
            "quick_feedback": quick_feedback,
            "transcript": transcript,
            "speechMetrics": metrics,
        }
    )


@interview_bp.route("/analysis_result/<job_id>", methods=["GET"])
def analysis_result(job_id: str):
    return jsonify(_get_job(job_id))


@interview_bp.route("/overall_feedback", methods=["POST"])
@interview_bp.route("/api/v1/interviews/overall-feedback", methods=["POST"])
def overall_feedback():
    data = request.get_json(silent=True) or {}
    role = str(data.get("role") or "Software Developer").strip()[:120]
    feedbacks = data.get("feedbacks") or []
    mode = str(data.get("mode") or "audio").strip().lower()[:24]
    category = str(data.get("category") or "technical").strip().lower()[:40]

    formatted, structured = generate_overall_interview_summary(
        role=role,
        mode=mode,
        feedbacks=feedbacks if isinstance(feedbacks, list) else [],
        category=category,
    )
    return jsonify(
        {
            "status": "success",
            "feedback": formatted,
            "summary": structured,
        }
    )


@interview_bp.route("/generate_presenter_video", methods=["POST"])
def generate_presenter_video():
    data = request.get_json(silent=True) or {}
    question = str(data.get("text") or "").strip()
    if not question:
        return jsonify({"status": "error", "message": "No question provided"}), 400
    payload, status_code = generate_presenter_video_file(question)
    return jsonify(payload), status_code


@interview_bp.route("/videos/<path:filename>", methods=["GET"])
def serve_video(filename: str):
    safe_name = secure_filename(filename)
    if not safe_name or safe_name != filename:
        return jsonify({"status": "error", "message": "Invalid filename"}), 400
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], safe_name, mimetype="video/mp4")


@interview_bp.route("/api/v1/interviews", methods=["GET"])
@require_auth
def list_interviews():
    db = get_db()
    sessions = (
        db.execute(
            select(InterviewSession)
            .where(InterviewSession.user_id == g.current_user.id)
            .order_by(desc(InterviewSession.created_at))
            .limit(50)
        )
        .scalars()
        .all()
    )
    return jsonify(
        {
            "status": "success",
            "sessions": [s.to_summary_dict() for s in sessions],
        }
    )


@interview_bp.route("/api/v1/interviews", methods=["POST"])
@require_auth
def save_interview_session():
    data = request.get_json(silent=True) or {}
    role = str(data.get("role") or "Software Developer").strip()[:150]
    category = str(data.get("category") or "technical").strip().lower()[:50]
    branch = str(data.get("branch") or "").strip()[:120] or None
    difficulty = str(data.get("difficulty") or "Medium").strip()[:32]
    mode = str(data.get("mode") or "text").strip().lower()[:24]
    duration_seconds = max(0, int(data.get("durationSeconds") or 0))
    overall_text = str(data.get("overallFeedback") or "").strip() or None
    structured_summary = data.get("structuredSummary") if isinstance(data.get("structuredSummary"), dict) else None
    answers_payload = data.get("answers") or []

    if not isinstance(answers_payload, list) or len(answers_payload) == 0:
        return jsonify({"status": "error", "message": "At least one evaluated answer is required to save a session."}), 400

    scores: list[float] = []
    answer_rows: list[InterviewAnswer] = []
    for idx, item in enumerate(answers_payload):
        if not isinstance(item, dict):
            continue
        q_text = str(item.get("question") or "").strip()
        ans_text = str(item.get("answer") or item.get("transcript") or "").strip()
        fb_text = str(item.get("feedback") or "").strip()
        raw_score = item.get("score")
        parsed_score = (
            float(raw_score)
            if raw_score is not None
            else extract_score_from_feedback(fb_text)
        )
        if parsed_score is not None:
            parsed_score = max(0.0, min(10.0, parsed_score))
            scores.append(parsed_score)
        metrics = item.get("metrics") if isinstance(item.get("metrics"), dict) else {}
        answer_rows.append(
            InterviewAnswer(
                question_index=idx + 1,
                question_text=q_text or f"Question {idx + 1}",
                answer_text=ans_text,
                transcript=ans_text,
                feedback_text=fb_text,
                score=parsed_score,
                metrics_json=metrics,
            )
        )

    avg_score = round(sum(scores) / len(scores), 1) if scores else None
    now = utcnow()
    session = InterviewSession(
        user_id=g.current_user.id,
        role=role,
        category=category,
        branch=branch,
        difficulty=difficulty,
        mode=mode,
        question_count=len(answer_rows),
        duration_seconds=duration_seconds,
        average_score=avg_score,
        overall_feedback=overall_text,
        structured_summary=structured_summary,
        status="completed",
        created_at=now,
        completed_at=now,
        answers=answer_rows,
    )

    db = get_db()
    db.add(session)
    db.flush()
    db.add(
        ActivityLog(
            user_id=g.current_user.id,
            activity_type="interview_completed",
            metadata_json={"sessionId": session.id, "role": role, "category": category, "score": avg_score},
        )
    )
    db.commit()
    db.refresh(session)

    return jsonify({"status": "success", "session": session.to_detail_dict()}), 201


@interview_bp.route("/api/v1/interviews/<session_id>", methods=["GET"])
@require_auth
def get_interview_session(session_id: str):
    db = get_db()
    session = db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if not session:
        return jsonify({"status": "error", "message": "Interview session not found."}), 404
    return jsonify({"status": "success", "session": session.to_detail_dict()})


@interview_bp.route("/api/v1/interviews/<session_id>", methods=["DELETE"])
@require_auth
def delete_interview_session(session_id: str):
    db = get_db()
    session = db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if not session:
        return jsonify({"status": "error", "message": "Interview session not found."}), 404
    db.delete(session)
    db.commit()
    return jsonify({"status": "success", "message": "Interview session deleted."})
