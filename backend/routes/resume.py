from flask import Blueprint, g, jsonify, request
from sqlalchemy import desc, select
from werkzeug.utils import secure_filename
from backend.database import get_db
from backend.models import ActivityLog, ResumeRecord
from backend.security import rate_limit, require_auth
from backend.services.pdf_service import extract_text_from_pdf_bytes
from backend.services.resume_service import extract_resume_structured, match_resume_with_jd

resume_bp = Blueprint("resume", __name__, url_prefix="/api/v1/resumes")

MAX_RESUME_BYTES = 5 * 1024 * 1024


@resume_bp.route("", methods=["GET"])
@require_auth
def list_resumes():
    db = get_db()
    rows = (
        db.execute(
            select(ResumeRecord)
            .where(ResumeRecord.user_id == g.current_user.id)
            .order_by(desc(ResumeRecord.created_at))
            .limit(15)
        )
        .scalars()
        .all()
    )
    return jsonify({"status": "success", "resumes": [r.to_dict() for r in rows]})


@resume_bp.route("/analyze", methods=["POST"])
@require_auth
@rate_limit(limit=20, window_seconds=300, key_prefix="resume_analyze")
def analyze_resume():
    raw_text = ""
    filename = "pasted-resume.txt"

    if request.files.get("file"):
        uploaded = request.files["file"]
        safe_name = secure_filename(uploaded.filename or "resume.pdf")
        ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
        if ext not in ("pdf", "txt", "md"):
            return jsonify({"status": "error", "message": "Only PDF, TXT, or Markdown resumes are supported."}), 400
        file_bytes = uploaded.read(MAX_RESUME_BYTES + 1)
        if len(file_bytes) > MAX_RESUME_BYTES:
            return jsonify({"status": "error", "message": "Resume file exceeds the 5 MB limit."}), 400
        filename = safe_name
        if ext == "pdf":
            raw_text, err = extract_text_from_pdf_bytes(file_bytes)
            if err:
                return jsonify({"status": "error", "message": err}), 400
        else:
            raw_text = file_bytes.decode("utf-8", errors="ignore").strip()
    else:
        data = request.get_json(silent=True) or {}
        raw_text = str(data.get("resumeText") or "").strip()
        filename = str(data.get("filename") or "pasted-resume.txt").strip()[:120]

    if len(raw_text) < 40:
        return jsonify({"status": "error", "message": "Please upload a readable PDF or provide at least 40 characters of resume text."}), 400

    raw_text = raw_text[:25000]
    extracted = extract_resume_structured(raw_text)

    jd_text = (request.form.get("jobDescription") or "").strip() if request.files.get("file") else str((request.get_json(silent=True) or {}).get("jobDescription") or "").strip()
    match_result = match_resume_with_jd(raw_text, extracted, jd_text) if len(jd_text) >= 20 else None

    db = get_db()
    record = ResumeRecord(
        user_id=g.current_user.id,
        filename=filename,
        raw_text=raw_text,
        extracted_json=extracted,
        last_jd_text=jd_text[:10000] if jd_text else None,
        last_match_json=match_result,
    )
    db.add(record)
    db.add(
        ActivityLog(
            user_id=g.current_user.id,
            activity_type="resume_analyzed",
            metadata_json={"filename": filename, "skillCount": len(extracted.get("skills") or [])},
        )
    )
    db.commit()
    db.refresh(record)

    return jsonify({"status": "success", "resume": record.to_dict()}), 201


@resume_bp.route("/<resume_id>/match", methods=["POST"])
@require_auth
@rate_limit(limit=25, window_seconds=300, key_prefix="resume_match")
def match_resume(resume_id: str):
    db = get_db()
    record = db.execute(
        select(ResumeRecord).where(
            ResumeRecord.id == resume_id,
            ResumeRecord.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if not record:
        return jsonify({"status": "error", "message": "Resume record not found."}), 404

    data = request.get_json(silent=True) or {}
    jd_text = str(data.get("jobDescription") or "").strip()
    if len(jd_text) < 20:
        return jsonify({"status": "error", "message": "Please paste a job description (at least 20 characters)."}), 400

    match_result = match_resume_with_jd(record.raw_text, record.extracted_json or {}, jd_text)
    record.last_jd_text = jd_text[:10000]
    record.last_match_json = match_result
    db.commit()
    db.refresh(record)

    return jsonify({"status": "success", "resume": record.to_dict()})


@resume_bp.route("/<resume_id>", methods=["DELETE"])
@require_auth
def delete_resume(resume_id: str):
    db = get_db()
    record = db.execute(
        select(ResumeRecord).where(
            ResumeRecord.id == resume_id,
            ResumeRecord.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if not record:
        return jsonify({"status": "error", "message": "Resume record not found."}), 404
    db.delete(record)
    db.commit()
    return jsonify({"status": "success", "message": "Resume deleted."})
