from flask import Blueprint, g, jsonify, request
from sqlalchemy import desc, select
from werkzeug.utils import secure_filename
from backend.database import get_db
from backend.models import ActivityLog, ProjectDefenceSession, ProjectRecord, utcnow
from backend.security import rate_limit, require_auth
from backend.services.pdf_service import extract_text_from_pdf_bytes
from backend.services.project_defence_service import (
    analyze_project_context,
    build_defence_readiness_report,
    evaluate_defence_answer,
    generate_defence_question,
    inspect_public_github_repo,
)

projects_bp = Blueprint("projects", __name__, url_prefix="/api/v1/projects")

MAX_DOC_BYTES = 5 * 1024 * 1024


def _parse_tech_stack(raw) -> list[str]:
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
            out.append(item[:50])
        if len(out) >= 20:
            break
    return out


@projects_bp.route("", methods=["GET"])
@require_auth
def list_projects():
    db = get_db()
    projects = (
        db.execute(
            select(ProjectRecord)
            .where(ProjectRecord.user_id == g.current_user.id)
            .order_by(desc(ProjectRecord.created_at))
            .limit(20)
        )
        .scalars()
        .all()
    )
    sessions = (
        db.execute(
            select(ProjectDefenceSession)
            .where(ProjectDefenceSession.user_id == g.current_user.id)
            .order_by(desc(ProjectDefenceSession.created_at))
            .limit(20)
        )
        .scalars()
        .all()
    )
    return jsonify(
        {
            "status": "success",
            "projects": [p.to_dict() for p in projects],
            "sessions": [s.to_dict() for s in sessions],
        }
    )


@projects_bp.route("", methods=["POST"])
@require_auth
@rate_limit(limit=20, window_seconds=300, key_prefix="project_create")
def create_project():
    is_multipart = bool(request.files) or request.content_type and "multipart/form-data" in request.content_type
    if is_multipart:
        title = str(request.form.get("title") or "").strip()
        objective = str(request.form.get("objective") or "").strip()
        tech_stack = _parse_tech_stack(request.form.get("techStack") or "")
        architecture_notes = str(request.form.get("architectureNotes") or "").strip()
        documentation_text = str(request.form.get("documentationText") or "").strip()
        individual_contribution = str(request.form.get("individualContribution") or "").strip()
        github_url = str(request.form.get("githubUrl") or "").strip()
    else:
        data = request.get_json(silent=True) or {}
        title = str(data.get("title") or "").strip()
        objective = str(data.get("objective") or "").strip()
        tech_stack = _parse_tech_stack(data.get("techStack") or [])
        architecture_notes = str(data.get("architectureNotes") or "").strip()
        documentation_text = str(data.get("documentationText") or "").strip()
        individual_contribution = str(data.get("individualContribution") or "").strip()
        github_url = str(data.get("githubUrl") or "").strip()

    if len(title) < 2 or len(title) > 180:
        return jsonify({"status": "error", "message": "Please enter a project title (2-180 characters)."}), 400
    if not objective and not architecture_notes and not documentation_text and not github_url:
        return jsonify({"status": "error", "message": "Provide a project objective, architecture notes, documentation, or a public GitHub URL."}), 400

    inspected_sources = ["User-supplied project description"]
    uploaded_file = request.files.get("file")
    if uploaded_file and uploaded_file.filename:
        safe_name = secure_filename(uploaded_file.filename)
        ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
        if ext not in ("pdf", "md", "txt"):
            return jsonify({"status": "error", "message": "Project documentation file must be PDF, Markdown (.md), or TXT."}), 400
        raw_bytes = uploaded_file.read(MAX_DOC_BYTES + 1)
        if len(raw_bytes) > MAX_DOC_BYTES:
            return jsonify({"status": "error", "message": "Uploaded document exceeds 5 MB limit."}), 400
        if ext == "pdf":
            extracted_doc, err = extract_text_from_pdf_bytes(raw_bytes)
            if err:
                return jsonify({"status": "error", "message": err}), 400
        else:
            extracted_doc = raw_bytes.decode("utf-8", errors="ignore").strip()
        if extracted_doc:
            documentation_text = (documentation_text + "\n\n" + extracted_doc).strip()[:20000]
            inspected_sources.append(f"Uploaded documentation: {safe_name}")

    github_info = inspect_public_github_repo(github_url)
    inspected_sources.extend(github_info.get("sources") or [])

    analysis = analyze_project_context(
        title=title,
        objective=objective,
        tech_stack=tech_stack,
        architecture_notes=architecture_notes,
        documentation_text=documentation_text,
        individual_contribution=individual_contribution,
        github_info=github_info,
    )

    db = get_db()
    record = ProjectRecord(
        user_id=g.current_user.id,
        title=title,
        objective=objective[:3000],
        tech_stack=tech_stack,
        architecture_notes=architecture_notes[:6000],
        documentation_text=documentation_text[:20000],
        individual_contribution=individual_contribution[:3000],
        github_url=github_url[:300] or None,
        inspected_sources=inspected_sources,
        analysis_json=analysis,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return jsonify({"status": "success", "project": record.to_dict()}), 201


@projects_bp.route("/<project_id>", methods=["DELETE"])
@require_auth
def delete_project(project_id: str):
    db = get_db()
    record = db.execute(
        select(ProjectRecord).where(
            ProjectRecord.id == project_id,
            ProjectRecord.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if not record:
        return jsonify({"status": "error", "message": "Project not found."}), 404
    db.delete(record)
    db.commit()
    return jsonify({"status": "success", "message": "Project deleted."})


@projects_bp.route("/<project_id>/defence/start", methods=["POST"])
@require_auth
@rate_limit(limit=25, window_seconds=300, key_prefix="defence_start")
def start_defence(project_id: str):
    db = get_db()
    project = db.execute(
        select(ProjectRecord).where(
            ProjectRecord.id == project_id,
            ProjectRecord.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if not project:
        return jsonify({"status": "error", "message": "Project not found."}), 404

    data = request.get_json(silent=True) or {}
    difficulty = str(data.get("difficulty") or "Medium").strip()[:32]
    total_questions = max(2, min(6, int(data.get("questionCount") or 4)))

    first_q = generate_defence_question(project.to_dict(), 0, [], difficulty)
    turns = [
        {
            "index": 1,
            "focusArea": first_q["focusArea"],
            "question": first_q["question"],
            "answer": None,
            "score": None,
        }
    ]

    session = ProjectDefenceSession(
        user_id=g.current_user.id,
        project_id=project.id,
        status="in_progress",
        difficulty=difficulty,
        total_questions=total_questions,
        turns_json=turns,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return jsonify({"status": "success", "session": session.to_dict()}), 201


@projects_bp.route("/defence/<session_id>/answer", methods=["POST"])
@require_auth
@rate_limit(limit=40, window_seconds=300, key_prefix="defence_answer")
def answer_defence_turn(session_id: str):
    db = get_db()
    session = db.execute(
        select(ProjectDefenceSession).where(
            ProjectDefenceSession.id == session_id,
            ProjectDefenceSession.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if not session:
        return jsonify({"status": "error", "message": "Defence session not found."}), 404
    if session.status == "completed":
        return jsonify({"status": "error", "message": "This defence session is already completed."}), 400

    data = request.get_json(silent=True) or {}
    answer = str(data.get("answer") or "").strip()
    if len(answer) < 5:
        return jsonify({"status": "error", "message": "Please enter a detailed answer before submitting."}), 400

    project_dict = session.project.to_dict()
    turns = list(session.turns_json or [])
    current_turn = dict(turns[-1])

    eval_res = evaluate_defence_answer(
        project=project_dict,
        question=current_turn["question"],
        focus_area=current_turn.get("focusArea", "Architecture"),
        answer=answer,
    )
    current_turn.update(
        {
            "answer": answer,
            "score": eval_res["score"],
            "criteria": eval_res["criteria"],
            "strengths": eval_res["strengths"],
            "gaps": eval_res["gaps"],
            "summary": eval_res["summary"],
        }
    )
    turns[-1] = current_turn

    answered_count = len([t for t in turns if t.get("answer")])
    if answered_count >= session.total_questions:
        report = build_defence_readiness_report(project_dict, turns)
        session.turns_json = turns
        session.average_score = report["averageScore"]
        session.report_json = report
        session.status = "completed"
        session.completed_at = utcnow()
        db.add(
            ActivityLog(
                user_id=g.current_user.id,
                activity_type="project_defence_completed",
                metadata_json={
                    "projectId": project_dict["id"],
                    "projectTitle": project_dict["title"],
                    "score": report["averageScore"],
                },
            )
        )
    else:
        next_q = generate_defence_question(
            project_dict, answered_count, turns, session.difficulty
        )
        turns.append(
            {
                "index": answered_count + 1,
                "focusArea": next_q["focusArea"],
                "question": next_q["question"],
                "answer": None,
                "score": None,
            }
        )
        session.turns_json = turns

    db.commit()
    db.refresh(session)

    return jsonify({"status": "success", "session": session.to_dict()})
