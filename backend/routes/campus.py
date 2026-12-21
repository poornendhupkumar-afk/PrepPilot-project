from datetime import datetime, timedelta, timezone
import re
from flask import Blueprint, g, jsonify, request
from sqlalchemy import desc, or_, select
from backend.data.campus_packs import COMPANY_PREP_PACKS, DEFAULT_OPEN_DRIVES
from backend.database import get_db
from backend.models import (
    ActivityLog,
    College,
    DriveEnrollment,
    InterviewSession,
    PlacementDrive,
    QuizAttempt,
    User,
    utcnow,
)
from backend.security import require_auth

campus_bp = Blueprint("campus", __name__, url_prefix="/api/v1/campus")

CODE_RE = re.compile(r"^[A-Z0-9-]{3,32}$")


def _ensure_default_drives(db):
    existing = db.execute(
        select(PlacementDrive).where(PlacementDrive.college_id.is_(None)).limit(1)
    ).scalar_one_or_none()
    if existing:
        return
    for spec in DEFAULT_OPEN_DRIVES:
        db.add(PlacementDrive(college_id=None, **spec))
    db.commit()


def _visible_drive(db, drive_id: str, user: User) -> PlacementDrive | None:
    drive = db.get(PlacementDrive, drive_id)
    if not drive:
        return None
    if drive.college_id is not None and drive.college_id != user.college_id:
        return None
    return drive


@campus_bp.route("/overview", methods=["GET"])
@require_auth
def campus_overview():
    db = get_db()
    _ensure_default_drives(db)

    user = g.current_user
    if user.college_id:
        drive_filter = or_(
            PlacementDrive.college_id.is_(None),
            PlacementDrive.college_id == user.college_id,
        )
    else:
        drive_filter = PlacementDrive.college_id.is_(None)

    drives = (
        db.execute(
            select(PlacementDrive)
            .where(drive_filter, PlacementDrive.is_active.is_(True))
            .order_by(desc(PlacementDrive.created_at))
        )
        .scalars()
        .all()
    )

    enrollments = (
        db.execute(
            select(DriveEnrollment).where(DriveEnrollment.user_id == user.id)
        )
        .scalars()
        .all()
    )
    enrollment_map = {e.drive_id: e.to_dict() for e in enrollments}

    return jsonify(
        {
            "status": "success",
            "college": user.college.to_dict() if user.college else None,
            "userRole": user.role,
            "companyPacks": COMPANY_PREP_PACKS,
            "drives": [
                {**d.to_dict(), "myEnrollment": enrollment_map.get(d.id)}
                for d in drives
            ],
        }
    )


@campus_bp.route("/colleges/register", methods=["POST"])
@require_auth
def register_college():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name") or "").strip()[:200]
    code = re.sub(r"\s+", "-", str(data.get("code") or "").strip().upper())
    city = str(data.get("city") or "").strip()[:120] or None
    domain = str(data.get("domain") or "").strip().lower()[:120] or None

    if len(name) < 3:
        return jsonify({"status": "error", "message": "Please enter a valid college name."}), 400
    if not CODE_RE.match(code):
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "College code must be 3-32 uppercase letters, numbers, or hyphens (e.g., MEC-2026).",
                }
            ),
            400,
        )

    db = get_db()
    existing = db.execute(select(College).where(College.code == code)).scalar_one_or_none()
    if existing:
        return jsonify({"status": "error", "message": "This college code is already registered. Use Join College instead."}), 409

    college = College(name=name, code=code, city=city, domain=domain)
    db.add(college)
    db.flush()

    user = g.current_user
    user.college_id = college.id
    user.role = "coordinator"
    if user.profile and not user.profile.college_name:
        user.profile.college_name = name
    db.commit()
    db.refresh(user)

    return jsonify({"status": "success", "college": college.to_dict(), "user": user.to_dict()}), 201


@campus_bp.route("/colleges/join", methods=["POST"])
@require_auth
def join_college():
    data = request.get_json(silent=True) or {}
    code = re.sub(r"\s+", "-", str(data.get("code") or "").strip().upper())
    if not code:
        return jsonify({"status": "error", "message": "College invite code is required."}), 400

    db = get_db()
    college = db.execute(select(College).where(College.code == code)).scalar_one_or_none()
    if not college:
        return jsonify({"status": "error", "message": "No college found with that invite code."}), 404

    user = g.current_user
    user.college_id = college.id
    if user.profile and not user.profile.college_name:
        user.profile.college_name = college.name
    db.commit()
    db.refresh(user)

    return jsonify({"status": "success", "college": college.to_dict(), "user": user.to_dict()})


@campus_bp.route("/colleges/leave", methods=["POST"])
@require_auth
def leave_college():
    db = get_db()
    user = g.current_user
    user.college_id = None
    if user.role == "coordinator":
        user.role = "student"
    db.commit()
    db.refresh(user)
    return jsonify({"status": "success", "user": user.to_dict()})


@campus_bp.route("/drives", methods=["POST"])
@require_auth
def create_college_drive():
    user = g.current_user
    if user.role not in ("coordinator", "admin") or not user.college_id:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Only a college placement coordinator can create institutional mock drives.",
                }
            ),
            403,
        )

    data = request.get_json(silent=True) or {}
    title = str(data.get("title") or "").strip()[:180]
    company_name = str(data.get("companyName") or "Campus Placement Cell").strip()[:140]
    role = str(data.get("role") or "Software Developer").strip()[:150]
    category = str(data.get("category") or "technical").strip().lower()[:40]
    difficulty = str(data.get("difficulty") or "Medium").strip()[:32]
    question_count = max(1, min(6, int(data.get("questionCount") or 3)))
    description = str(data.get("description") or "").strip()[:1500]
    scheduled_date = str(data.get("scheduledDate") or "").strip()[:32] or None

    raw_branches = data.get("targetBranches") or []
    if isinstance(raw_branches, str):
        branches = [b.strip() for b in raw_branches.split(",") if b.strip()]
    elif isinstance(raw_branches, list):
        branches = [str(b).strip() for b in raw_branches if str(b).strip()]
    else:
        branches = []

    if len(title) < 3:
        return jsonify({"status": "error", "message": "Drive title must be at least 3 characters."}), 400

    db = get_db()
    drive = PlacementDrive(
        college_id=user.college_id,
        title=title,
        company_name=company_name,
        drive_type="campus_mock",
        target_branches=branches or ["All Branches"],
        role=role,
        category=category if category in ("technical", "hr", "behavioral", "general", "stress_test") else "technical",
        difficulty=difficulty,
        question_count=question_count,
        description=description,
        scheduled_date=scheduled_date,
        created_by_user_id=user.id,
    )
    db.add(drive)
    db.commit()
    db.refresh(drive)

    return jsonify({"status": "success", "drive": drive.to_dict()}), 201


@campus_bp.route("/drives/<drive_id>/enroll", methods=["POST"])
@require_auth
def enroll_in_drive(drive_id: str):
    db = get_db()
    drive = _visible_drive(db, drive_id, g.current_user)
    if not drive:
        return jsonify({"status": "error", "message": "Placement drive not found."}), 404

    data = request.get_json(silent=True) or {}
    opt_in = bool(data.get("optInLeaderboard", False))

    enrollment = db.execute(
        select(DriveEnrollment).where(
            DriveEnrollment.drive_id == drive.id,
            DriveEnrollment.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()

    if enrollment:
        enrollment.opt_in_leaderboard = opt_in
    else:
        enrollment = DriveEnrollment(
            drive_id=drive.id,
            user_id=g.current_user.id,
            status="enrolled",
            opt_in_leaderboard=opt_in,
        )
        db.add(enrollment)

    db.commit()
    db.refresh(enrollment)
    return jsonify({"status": "success", "enrollment": enrollment.to_dict()})


@campus_bp.route("/drives/<drive_id>/complete", methods=["POST"])
@require_auth
def complete_drive(drive_id: str):
    db = get_db()
    drive = _visible_drive(db, drive_id, g.current_user)
    if not drive:
        return jsonify({"status": "error", "message": "Placement drive not found."}), 404

    latest_session = (
        db.execute(
            select(InterviewSession)
            .where(
                InterviewSession.user_id == g.current_user.id,
                InterviewSession.status == "completed",
                InterviewSession.average_score.is_not(None),
            )
            .order_by(desc(InterviewSession.created_at))
            .limit(1)
        )
        .scalars()
        .first()
    )
    if not latest_session:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Complete at least one mock interview round first to record your verified drive score.",
                }
            ),
            400,
        )

    enrollment = db.execute(
        select(DriveEnrollment).where(
            DriveEnrollment.drive_id == drive.id,
            DriveEnrollment.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()

    data = request.get_json(silent=True) or {}
    if not enrollment:
        enrollment = DriveEnrollment(
            drive_id=drive.id,
            user_id=g.current_user.id,
            opt_in_leaderboard=bool(data.get("optInLeaderboard", False)),
        )
        db.add(enrollment)
    elif "optInLeaderboard" in data:
        enrollment.opt_in_leaderboard = bool(data["optInLeaderboard"])

    enrollment.status = "completed"
    enrollment.score = latest_session.average_score
    enrollment.completed_at = utcnow()
    db.add(
        ActivityLog(
            user_id=g.current_user.id,
            activity_type="drive_completed",
            metadata_json={"driveId": drive.id, "score": enrollment.score},
        )
    )
    db.commit()
    db.refresh(enrollment)
    return jsonify({"status": "success", "enrollment": enrollment.to_dict()})


@campus_bp.route("/drives/<drive_id>/leaderboard", methods=["GET"])
@require_auth
def drive_leaderboard(drive_id: str):
    db = get_db()
    drive = _visible_drive(db, drive_id, g.current_user)
    if not drive:
        return jsonify({"status": "error", "message": "Placement drive not found."}), 404

    opted_in_rows = (
        db.execute(
            select(DriveEnrollment)
            .where(
                DriveEnrollment.drive_id == drive.id,
                DriveEnrollment.opt_in_leaderboard.is_(True),
                DriveEnrollment.score.is_not(None),
            )
            .order_by(desc(DriveEnrollment.score))
            .limit(25)
        )
        .scalars()
        .all()
    )

    entries = []
    for idx, row in enumerate(opted_in_rows, start=1):
        student = row.user
        entries.append(
            {
                "rank": idx,
                "displayName": student.full_name if student else "Participant",
                "branch": student.profile.branch if student and student.profile and student.profile.branch else "Engineering",
                "score": round(row.score, 1) if row.score is not None else None,
            }
        )

    return jsonify(
        {
            "status": "success",
            "driveTitle": drive.title,
            "optInOnly": True,
            "entries": entries,
        }
    )


@campus_bp.route("/coordinator/analytics", methods=["GET"])
@require_auth
def coordinator_aggregate_analytics():
    user = g.current_user
    if user.role not in ("coordinator", "admin") or not user.college_id:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Coordinator privileges and an active college workspace are required.",
                }
            ),
            403,
        )

    db = get_db()
    college = db.get(College, user.college_id)
    members = (
        db.execute(select(User).where(User.college_id == user.college_id, User.is_active.is_(True)))
        .scalars()
        .all()
    )
    member_ids = [m.id for m in members]

    sessions = (
        db.execute(
            select(InterviewSession).where(
                InterviewSession.user_id.in_(member_ids),
                InterviewSession.status == "completed",
            )
        )
        .scalars()
        .all()
        if member_ids
        else []
    )
    quizzes = (
        db.execute(select(QuizAttempt).where(QuizAttempt.user_id.in_(member_ids)))
        .scalars()
        .all()
        if member_ids
        else []
    )

    cutoff = datetime.now(timezone.utc) - timedelta(days=14)
    recent_active_users = set()
    if member_ids:
        recent_logs = (
            db.execute(
                select(ActivityLog).where(
                    ActivityLog.user_id.in_(member_ids),
                    ActivityLog.created_at >= cutoff,
                )
            )
            .scalars()
            .all()
        )
        recent_active_users = {log.user_id for log in recent_logs}

    branch_counts: dict[str, int] = {}
    for m in members:
        b = (m.profile.branch if m.profile and m.profile.branch else "Unspecified").strip()
        branch_counts[b] = branch_counts.get(b, 0) + 1

    scored_sessions = [s.average_score for s in sessions if s.average_score is not None]
    avg_interview = round(sum(scored_sessions) / len(scored_sessions), 1) if scored_sessions else None
    avg_quiz = round(sum(q.score_pct for q in quizzes) / len(quizzes), 1) if quizzes else None

    college_drives = (
        db.execute(select(PlacementDrive).where(PlacementDrive.college_id == user.college_id))
        .scalars()
        .all()
    )
    drive_stats = []
    for d in college_drives:
        done = [e for e in d.enrollments if e.status == "completed" and e.score is not None]
        drive_stats.append(
            {
                "id": d.id,
                "title": d.title,
                "enrolledCount": len(d.enrollments),
                "completedCount": len(done),
                "averageScore": round(sum(e.score for e in done) / len(done), 1) if done else None,
            }
        )

    return jsonify(
        {
            "status": "success",
            "college": college.to_dict() if college else None,
            "aggregate": {
                "totalStudents": len(members),
                "activeLast14Days": len(recent_active_users),
                "totalInterviewsCompleted": len(sessions),
                "totalQuizzesCompleted": len(quizzes),
                "averageInterviewScore": avg_interview,
                "averageQuizPct": avg_quiz,
                "branchBreakdown": [
                    {"branch": k, "count": v}
                    for k, v in sorted(branch_counts.items(), key=lambda kv: kv[1], reverse=True)
                ],
                "driveStats": drive_stats,
            },
            "privacyNotice": (
                "Coordinator analytics are strictly anonymous and aggregate-only. "
                "Individual student interview transcripts, recordings, resumes, and personal AI feedback are never exposed."
            ),
        }
    )
