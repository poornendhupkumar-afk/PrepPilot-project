from flask import Blueprint, g, jsonify, request
from sqlalchemy import desc, select
from backend.data.coding_problems import (
    SUPPORTED_LANGUAGES,
    get_coding_problem,
    list_coding_problems,
)
from backend.database import get_db
from backend.models import ActivityLog, CodingDraft, CodingSubmission
from backend.security import rate_limit, require_auth
from backend.services.code_execution_service import (
    get_execution_engine_status,
    run_test_suite,
)
from backend.services.coding_coach_service import coach_coding_attempt

coding_bp = Blueprint("coding", __name__, url_prefix="/api/v1/coding")


@coding_bp.route("/problems", methods=["GET"])
@require_auth
def get_problems():
    db = get_db()
    subs = (
        db.execute(
            select(CodingSubmission)
            .where(
                CodingSubmission.user_id == g.current_user.id,
                CodingSubmission.submission_type == "submit",
            )
            .order_by(desc(CodingSubmission.created_at))
        )
        .scalars()
        .all()
    )
    solved_slugs = {s.problem_slug for s in subs if s.status == "passed"}
    attempted_slugs = {s.problem_slug for s in subs}

    problems = []
    for p in list_coding_problems():
        slug = p["slug"]
        status = "solved" if slug in solved_slugs else ("attempted" if slug in attempted_slugs else "unstarted")
        problems.append({**p, "userStatus": status})

    return jsonify(
        {
            "status": "success",
            "problems": problems,
            "languages": SUPPORTED_LANGUAGES,
            "engine": get_execution_engine_status(),
        }
    )


@coding_bp.route("/problems/<slug>", methods=["GET"])
@require_auth
def get_problem_detail(slug: str):
    problem = get_coding_problem(slug, include_hidden=False)
    if not problem:
        return jsonify({"status": "error", "message": "Coding problem not found."}), 404

    db = get_db()
    drafts = (
        db.execute(
            select(CodingDraft).where(
                CodingDraft.user_id == g.current_user.id,
                CodingDraft.problem_slug == slug,
            )
        )
        .scalars()
        .all()
    )
    draft_map = {d.language: d.code for d in drafts}

    submissions = (
        db.execute(
            select(CodingSubmission)
            .where(
                CodingSubmission.user_id == g.current_user.id,
                CodingSubmission.problem_slug == slug,
            )
            .order_by(desc(CodingSubmission.created_at))
            .limit(12)
        )
        .scalars()
        .all()
    )

    return jsonify(
        {
            "status": "success",
            "problem": problem,
            "drafts": draft_map,
            "submissions": [s.to_dict() for s in submissions],
            "engine": get_execution_engine_status(),
        }
    )


@coding_bp.route("/problems/<slug>/draft", methods=["PUT"])
@require_auth
def save_draft(slug: str):
    if not get_coding_problem(slug, include_hidden=False):
        return jsonify({"status": "error", "message": "Coding problem not found."}), 404

    data = request.get_json(silent=True) or {}
    language = str(data.get("language") or "python").strip().lower()
    code = str(data.get("code") or "")
    if language not in {"python", "c", "cpp", "java", "javascript"}:
        return jsonify({"status": "error", "message": "Unsupported language."}), 400
    if len(code.encode("utf-8")) > 32 * 1024:
        return jsonify({"status": "error", "message": "Code draft exceeds 32 KB limit."}), 400

    db = get_db()
    existing = db.execute(
        select(CodingDraft).where(
            CodingDraft.user_id == g.current_user.id,
            CodingDraft.problem_slug == slug,
            CodingDraft.language == language,
        )
    ).scalar_one_or_none()

    if existing:
        existing.code = code
    else:
        db.add(
            CodingDraft(
                user_id=g.current_user.id,
                problem_slug=slug,
                language=language,
                code=code,
            )
        )
    db.commit()
    return jsonify({"status": "success", "message": "Progress saved."})


@coding_bp.route("/problems/<slug>/run", methods=["POST"])
@require_auth
@rate_limit(limit=25, window_seconds=300, key_prefix="code_run")
def run_sample_tests(slug: str):
    problem = get_coding_problem(slug, include_hidden=False)
    if not problem:
        return jsonify({"status": "error", "message": "Coding problem not found."}), 404

    data = request.get_json(silent=True) or {}
    language = str(data.get("language") or "python").strip().lower()
    code = str(data.get("code") or "")

    result = run_test_suite(
        language=language,
        code=code,
        sample_tests=problem["sampleTests"],
        include_hidden=False,
    )
    if result.get("status") == "invalid":
        return jsonify({"status": "error", "message": result["message"]}), 400

    return jsonify({"status": "success", "execution": result})


@coding_bp.route("/problems/<slug>/submit", methods=["POST"])
@require_auth
@rate_limit(limit=15, window_seconds=300, key_prefix="code_submit")
def submit_solution(slug: str):
    problem = get_coding_problem(slug, include_hidden=True)
    if not problem:
        return jsonify({"status": "error", "message": "Coding problem not found."}), 404

    data = request.get_json(silent=True) or {}
    language = str(data.get("language") or "python").strip().lower()
    code = str(data.get("code") or "")

    result = run_test_suite(
        language=language,
        code=code,
        sample_tests=problem["sampleTests"],
        hidden_tests=problem["hiddenTests"],
        include_hidden=True,
    )
    if result.get("status") == "invalid":
        return jsonify({"status": "error", "message": result["message"]}), 400

    db = get_db()
    submission = CodingSubmission(
        user_id=g.current_user.id,
        problem_slug=slug,
        language=language,
        code=code,
        submission_type="submit",
        status=result["status"],
        sample_passed=int(result.get("samplePassed") or 0),
        sample_total=int(result.get("sampleTotal") or len(problem["sampleTests"])),
        hidden_passed=int(result.get("hiddenPassed") or 0),
        hidden_total=int(result.get("hiddenTotal") or len(problem["hiddenTests"])),
        runtime_ms=result.get("runtimeMs"),
        results_json={
            "provider": result.get("provider"),
            "compileError": result.get("compileError"),
            "hiddenSummary": result.get("hiddenSummary"),
        },
    )
    db.add(submission)

    if result["status"] in ("passed", "failed"):
        db.add(
            ActivityLog(
                user_id=g.current_user.id,
                activity_type="coding_submitted",
                metadata_json={"problemSlug": slug, "status": result["status"], "language": language},
            )
        )
    db.commit()
    db.refresh(submission)

    return jsonify(
        {
            "status": "success",
            "execution": result,
            "submission": submission.to_dict(),
        }
    )


@coding_bp.route("/problems/<slug>/coach", methods=["POST"])
@require_auth
@rate_limit(limit=30, window_seconds=300, key_prefix="code_coach")
def ai_coding_coach(slug: str):
    problem = get_coding_problem(slug, include_hidden=False)
    if not problem:
        return jsonify({"status": "error", "message": "Coding problem not found."}), 404

    data = request.get_json(silent=True) or {}
    language = str(data.get("language") or "python").strip().lower()
    code = str(data.get("code") or "")
    action = str(data.get("action") or "hint").strip().lower()
    last_error = str(data.get("lastError") or "")
    explanation = str(data.get("explanation") or "")

    guidance = coach_coding_attempt(
        problem=problem,
        language=language,
        code=code,
        action=action,
        last_error=last_error,
        explanation=explanation,
    )
    return jsonify({"status": "success", "coach": guidance})
