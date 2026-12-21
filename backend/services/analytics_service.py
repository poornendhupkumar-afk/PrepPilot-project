from datetime import datetime, timedelta, timezone
from sqlalchemy import desc, select
from backend.models import (
    ActivityLog,
    CodingSubmission,
    HrStory,
    InterviewSession,
    ProjectDefenceSession,
    QuizAttempt,
    User,
)


def _compute_streak(activity_dates: list[datetime]) -> int:
    if not activity_dates:
        return 0
    unique_days = sorted({dt.astimezone(timezone.utc).date() for dt in activity_dates}, reverse=True)
    today = datetime.now(timezone.utc).date()
    if unique_days[0] < today - timedelta(days=1):
        return 0
    streak = 0
    expected = unique_days[0]
    for day in unique_days:
        if day == expected:
            streak += 1
            expected = expected - timedelta(days=1)
        else:
            break
    return streak


def build_dashboard_summary(db, user: User) -> dict:
    sessions = (
        db.execute(
            select(InterviewSession)
            .where(InterviewSession.user_id == user.id)
            .order_by(desc(InterviewSession.created_at))
        )
        .scalars()
        .all()
    )

    activities = (
        db.execute(
            select(ActivityLog)
            .where(ActivityLog.user_id == user.id)
            .order_by(desc(ActivityLog.created_at))
            .limit(120)
        )
        .scalars()
        .all()
    )

    coding_subs = (
        db.execute(
            select(CodingSubmission)
            .where(CodingSubmission.user_id == user.id, CodingSubmission.submission_type == "submit")
            .order_by(desc(CodingSubmission.created_at))
            .limit(100)
        )
        .scalars()
        .all()
    )

    quiz_attempts = (
        db.execute(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == user.id)
            .order_by(desc(QuizAttempt.created_at))
            .limit(100)
        )
        .scalars()
        .all()
    )

    hr_stories = (
        db.execute(
            select(HrStory)
            .where(HrStory.user_id == user.id)
            .limit(20)
        )
        .scalars()
        .all()
    )

    project_defences = (
        db.execute(
            select(ProjectDefenceSession)
            .where(
                ProjectDefenceSession.user_id == user.id,
                ProjectDefenceSession.status == "completed",
            )
            .order_by(desc(ProjectDefenceSession.created_at))
            .limit(40)
        )
        .scalars()
        .all()
    )

    completed_sessions = [s for s in sessions if s.status == "completed"]
    scored_sessions = [s for s in completed_sessions if s.average_score is not None]

    avg_overall = (
        round(sum(s.average_score for s in scored_sessions) / len(scored_sessions), 1)
        if scored_sessions
        else None
    )

    def category_avg(categories: tuple[str, ...]) -> float | None:
        subset = [
            s.average_score
            for s in scored_sessions
            if (s.category or "technical").lower() in categories
        ]
        return round(sum(subset) / len(subset), 1) if subset else None

    technical_interview_avg = category_avg(("technical", "stress_test"))
    quiz_avg_10 = (
        round((sum(q.score_pct for q in quiz_attempts) / len(quiz_attempts)) / 10.0, 1)
        if quiz_attempts
        else None
    )
    if technical_interview_avg is not None and quiz_avg_10 is not None:
        technical_score = round((technical_interview_avg + quiz_avg_10) / 2.0, 1)
    else:
        technical_score = technical_interview_avg if technical_interview_avg is not None else quiz_avg_10

    hr_score = category_avg(("hr", "behavioral"))

    spoken_scores = [
        s.average_score
        for s in scored_sessions
        if (s.mode or "text").lower() in ("audio", "video")
    ]
    communication_score = (
        round(sum(spoken_scores) / len(spoken_scores), 1) if spoken_scores else None
    )

    verified_coding = [
        sub for sub in coding_subs if sub.status in ("passed", "failed") and (sub.sample_total + sub.hidden_total) > 0
    ]
    coding_score = None
    if verified_coding:
        ratios = [
            (sub.sample_passed + sub.hidden_passed) / max(1, sub.sample_total + sub.hidden_total)
            for sub in verified_coding
        ]
        coding_score = round((sum(ratios) / len(ratios)) * 10.0, 1)

    defence_scores = [p.average_score for p in project_defences if p.average_score is not None]
    project_defence_score = (
        round(sum(defence_scores) / len(defence_scores), 1) if defence_scores else None
    )

    component_scores = [
        val for val in (avg_overall, quiz_avg_10, coding_score, project_defence_score) if val is not None
    ]
    readiness_score = None
    if component_scores:
        mean_10 = sum(component_scores) / len(component_scores)
        total_completed = (
            len(completed_sessions) + len(quiz_attempts) + len(verified_coding) + len(project_defences)
        )
        consistency_bonus = min(10.0, total_completed * 1.5)
        readiness_score = min(100, int(round((mean_10 / 10.0) * 90 + consistency_bonus)))

    today = datetime.now(timezone.utc).date()
    weekly_series = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        day_sessions = [
            s
            for s in completed_sessions
            if s.created_at and s.created_at.astimezone(timezone.utc).date() == day
        ]
        day_quizzes = [
            q
            for q in quiz_attempts
            if q.created_at and q.created_at.astimezone(timezone.utc).date() == day
        ]
        day_coding = [
            c
            for c in verified_coding
            if c.created_at and c.created_at.astimezone(timezone.utc).date() == day
        ]
        day_scored = [s.average_score for s in day_sessions if s.average_score is not None]
        weekly_series.append(
            {
                "date": day.isoformat(),
                "label": day.strftime("%a"),
                "sessions": len(day_sessions) + len(day_quizzes) + len(day_coding),
                "averageScore": round(sum(day_scored) / len(day_scored), 1) if day_scored else None,
            }
        )

    weak_areas: list[dict] = []
    category_buckets: dict[str, list[float]] = {}
    for session in scored_sessions:
        key = (session.category or "technical").replace("_", " ").title()
        category_buckets.setdefault(key, []).append(session.average_score)
    for attempt in quiz_attempts:
        key = f"Quiz: {attempt.subject_slug.upper()}"
        category_buckets.setdefault(key, []).append(attempt.score_pct / 10.0)

    for label, vals in category_buckets.items():
        mean_val = round(sum(vals) / len(vals), 1)
        if mean_val < 7.0:
            weak_areas.append(
                {
                    "topic": label,
                    "averageScore": mean_val,
                    "sessions": len(vals),
                    "recommendation": f"Revisit core concepts and run a focused {label.lower()} practice set.",
                }
            )
    weak_areas.sort(key=lambda item: item["averageScore"])

    profile = user.profile
    target_role = profile.target_role if profile and profile.target_role else "Software Developer"
    tasks: list[dict] = []

    if not user.onboarding_completed:
        tasks.append(
            {
                "id": "complete-onboarding",
                "title": "Complete your student placement profile",
                "description": "Add your branch, graduation year, and target roles to tailor preparation.",
                "route": "/app/settings",
                "completed": False,
                "category": "Setup",
            }
        )
    tasks.append(
        {
            "id": "first-mock-interview",
            "title": f"Complete a {target_role} mock interview",
            "description": "Run a technical, audio, or video mock round to establish your baseline score.",
            "route": "/app/interviews",
            "completed": len(completed_sessions) > 0,
            "category": "Practice",
        }
    )
    tasks.append(
        {
            "id": "technical-quiz-check",
            "title": "Take a topic quiz in Technical Preparation",
            "description": "Test fundamentals across DSA, DBMS, OS, Networks, or your engineering branch.",
            "route": "/app/technical",
            "completed": len(quiz_attempts) > 0,
            "category": "Learning",
        }
    )
    tasks.append(
        {
            "id": "coding-lab-problem",
            "title": "Solve a placement problem in Coding Lab",
            "description": "Write and test a solution in Python, C++, Java, C, or JavaScript with AI hints.",
            "route": "/app/coding",
            "completed": len(verified_coding) > 0,
            "category": "Coding",
        }
    )
    tasks.append(
        {
            "id": "hr-readiness-check",
            "title": "Build a STAR answer in HR Preparation",
            "description": "Prepare a structured behavioral story for teamwork, ownership, or conflict resolution.",
            "route": "/app/hr",
            "completed": hr_score is not None or len(hr_stories) > 0,
            "category": "HR Prep",
        }
    )

    activity_dates = [a.created_at for a in activities if a.created_at]
    if not activity_dates:
        activity_dates = [s.created_at for s in completed_sessions if s.created_at]

    streak_days = _compute_streak(activity_dates)
    has_any_activity = (
        len(completed_sessions) > 0
        or len(quiz_attempts) > 0
        or len(verified_coding) > 0
        or len(project_defences) > 0
    )

    return {
        "hasActivity": has_any_activity,
        "metrics": {
            "readinessScore": readiness_score,
            "interviewsCompleted": len(completed_sessions),
            "quizzesCompleted": len(quiz_attempts),
            "codingSubmissions": len(verified_coding),
            "projectDefences": len(project_defences),
            "averagePerformance": avg_overall,
            "technicalScore": technical_score,
            "codingScore": coding_score,
            "projectDefenceScore": project_defence_score,
            "communicationScore": communication_score,
            "hrScore": hr_score,
            "streakDays": streak_days,
        },
        "weakAreas": weak_areas,
        "recentSessions": [s.to_summary_dict() for s in completed_sessions[:6]],
        "weeklyProgress": weekly_series,
        "todayTasks": tasks,
        "rubricNote": (
            "Placement readiness reflects your completed mock interviews, technical quizzes, and verified coding submissions. "
            "It tracks preparation progress and is not a hiring guarantee."
        ),
    }
