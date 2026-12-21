from datetime import date, timedelta
from sqlalchemy import desc, select
from backend.models import (
    CodingSubmission,
    HrStory,
    InterviewSession,
    ProjectDefenceSession,
    QuizAttempt,
    ResumeRecord,
    RoadmapTask,
    StudyRoadmap,
    User,
)


def _detect_performance_signals(db, user: User) -> dict:
    quizzes = (
        db.execute(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == user.id)
            .order_by(desc(QuizAttempt.created_at))
            .limit(40)
        )
        .scalars()
        .all()
    )
    interviews = (
        db.execute(
            select(InterviewSession)
            .where(InterviewSession.user_id == user.id, InterviewSession.status == "completed")
            .order_by(desc(InterviewSession.created_at))
            .limit(30)
        )
        .scalars()
        .all()
    )
    coding_subs = (
        db.execute(
            select(CodingSubmission)
            .where(CodingSubmission.user_id == user.id, CodingSubmission.submission_type == "submit")
            .order_by(desc(CodingSubmission.created_at))
            .limit(30)
        )
        .scalars()
        .all()
    )
    defences = (
        db.execute(
            select(ProjectDefenceSession)
            .where(
                ProjectDefenceSession.user_id == user.id,
                ProjectDefenceSession.status == "completed",
            )
            .order_by(desc(ProjectDefenceSession.created_at))
            .limit(15)
        )
        .scalars()
        .all()
    )
    latest_resume = (
        db.execute(
            select(ResumeRecord)
            .where(ResumeRecord.user_id == user.id)
            .order_by(desc(ResumeRecord.updated_at))
            .limit(1)
        )
        .scalars()
        .first()
    )
    hr_stories_count = len(
        db.execute(select(HrStory).where(HrStory.user_id == user.id).limit(10)).scalars().all()
    )

    quiz_by_subject: dict[str, list[float]] = {}
    for q in quizzes:
        quiz_by_subject.setdefault(q.subject_slug, []).append(q.score_pct)
    weak_subjects = [
        (slug, round(sum(vals) / len(vals), 1))
        for slug, vals in quiz_by_subject.items()
        if (sum(vals) / len(vals)) < 75.0
    ]
    weak_subjects.sort(key=lambda item: item[1])

    missing_jd_skills = []
    if latest_resume and isinstance(latest_resume.last_match_json, dict):
        missing_jd_skills = list(latest_resume.last_match_json.get("missingSkills") or [])[:4]

    spoken_interviews = [s for s in interviews if (s.mode or "").lower() in ("audio", "video")]
    hr_interviews = [s for s in interviews if (s.category or "").lower() in ("hr", "behavioral")]
    low_interview_cats = []
    cat_scores: dict[str, list[float]] = {}
    for s in interviews:
        if s.average_score is not None:
            cat_scores.setdefault(s.category, []).append(s.average_score)
    for cat, vals in cat_scores.items():
        avg = round(sum(vals) / len(vals), 1)
        if avg < 7.0:
            low_interview_cats.append((cat, avg))

    passed_coding = [c for c in coding_subs if c.status == "passed"]

    return {
        "weakSubjects": weak_subjects,
        "missingJdSkills": missing_jd_skills,
        "hasSpokenInterview": len(spoken_interviews) > 0,
        "hasHrInterview": len(hr_interviews) > 0,
        "hasHrStories": hr_stories_count > 0,
        "hasProjectDefence": len(defences) > 0,
        "lowDefenceScore": any((d.average_score or 10) < 7.0 for d in defences),
        "lowInterviewCats": low_interview_cats,
        "solvedCodingCount": len({c.problem_slug for c in passed_coding}),
        "totalInterviews": len(interviews),
        "totalQuizzes": len(quizzes),
    }


def generate_adaptive_tasks(db, user: User, roadmap: StudyRoadmap) -> tuple[list[RoadmapTask], str]:
    signals = _detect_performance_signals(db, user)
    today = date.today()
    daily_mins = max(20, min(240, roadmap.daily_study_minutes or 60))
    unit = max(15, min(45, daily_mins // 2))
    target_role = roadmap.target_role or "Software Developer"
    focus_topics = list(roadmap.focus_topics or [])

    planned: list[dict] = []
    adaptation_notes: list[str] = []

    for slug, avg_pct in signals["weakSubjects"][:2]:
        label = slug.upper()
        reason = f"Adapted from your {label} quiz average ({avg_pct}%)."
        adaptation_notes.append(reason)
        planned.append(
            {
                "dayOffset": 0,
                "title": f"Revise {label} fundamentals & retake topic quiz",
                "description": f"Review concept briefs and common interview mistakes in {label}, then aim for 80%+ on the quiz.",
                "category": "revision",
                "route": "/app/technical",
                "duration": unit,
                "priority": "high",
                "reason": reason,
            }
        )

    for cat, avg in signals["lowInterviewCats"][:2]:
        nice = cat.replace("_", " ").title()
        reason = f"Adapted from your {nice} interview average ({avg}/10)."
        adaptation_notes.append(reason)
        planned.append(
            {
                "dayOffset": 1,
                "title": f"Focused {nice} mock interview drill",
                "description": f"Complete a 3-question {nice} round for {target_role} focusing on structured trade-offs and concrete examples.",
                "category": "mock_interview",
                "route": f"/app/interviews?category={cat}",
                "duration": unit,
                "priority": "high",
                "reason": reason,
            }
        )

    if signals["missingJdSkills"]:
        skills_str = ", ".join(signals["missingJdSkills"][:3])
        reason = f"Adapted from your latest JD match gaps: {skills_str}."
        adaptation_notes.append(reason)
        planned.append(
            {
                "dayOffset": 2,
                "title": f"Close JD skill gaps: {skills_str}",
                "description": "Review core concepts and prepare concise talking points connecting your existing projects to these required skills.",
                "category": "technical",
                "route": "/app/resume",
                "duration": unit,
                "priority": "high",
                "reason": reason,
            }
        )

    for idx, topic in enumerate(focus_topics[:2]):
        planned.append(
            {
                "dayOffset": 1 + idx,
                "title": f"Deep-dive revision: {topic}",
                "description": f"Study beginner-to-advanced interview Q&As and common pitfalls for {topic}.",
                "category": "technical",
                "route": "/app/technical",
                "duration": unit,
                "priority": "normal",
                "reason": "Scheduled from your selected focus topics.",
            }
        )

    if signals["solvedCodingCount"] < 5:
        planned.append(
            {
                "dayOffset": 0 if not signals["weakSubjects"] else 2,
                "title": "Solve 2 DSA problems in Coding Lab",
                "description": "Practise Arrays, Hashing, or Stacks/Queues and use Explain Approach to rehearse Big-O complexity aloud.",
                "category": "coding",
                "route": "/app/coding",
                "duration": max(25, unit),
                "priority": "high" if roadmap.current_level == "beginner" else "normal",
                "reason": "Builds consistent placement coding speed.",
            }
        )

    if not signals["hasProjectDefence"] or signals["lowDefenceScore"]:
        reason = (
            "Adapted because your last Project Defence scored under 7.0/10."
            if signals["lowDefenceScore"]
            else "Essential before campus technical interviews."
        )
        planned.append(
            {
                "dayOffset": 3,
                "title": "Run an AI Project Defence on your top resume project",
                "description": "Practise defending tech-stack choices, failure handling, scaling limits, and your individual contribution.",
                "category": "project_defence",
                "route": "/app/project-defence",
                "duration": unit,
                "priority": "high" if signals["lowDefenceScore"] else "normal",
                "reason": reason,
            }
        )

    if not signals["hasHrStories"] or not signals["hasHrInterview"]:
        planned.append(
            {
                "dayOffset": 4,
                "title": "Draft 2 STAR stories & practise an HR round",
                "description": "Prepare teamwork and conflict-resolution stories in HR Prep, then deliver them aloud.",
                "category": "hr",
                "route": "/app/hr",
                "duration": unit,
                "priority": "normal",
                "reason": "Ensures structured behavioral answers under campus time pressure.",
            }
        )

    planned.append(
        {
            "dayOffset": 5,
            "title": f"Timed spoken mock interview ({target_role})",
            "description": "Run an Audio or Video round to benchmark WPM speaking pace, filler words, and camera framing.",
            "category": "mock_interview",
            "route": "/app/interviews",
            "duration": max(20, unit),
            "priority": "normal",
            "reason": (
                "No spoken interview recorded yet."
                if not signals["hasSpokenInterview"]
                else "Weekly spoken delivery check."
            ),
        }
    )

    planned.append(
        {
            "dayOffset": 6,
            "title": "Weekly review & stress-test round",
            "description": "Inspect weak categories on Progress and run a 2-question Stress Test to verify clarity under pressure.",
            "category": "revision",
            "route": "/app/interviews?category=stress_test",
            "duration": unit,
            "priority": "normal",
            "reason": "Spaced repetition check at end of Week 1.",
        }
    )

    planned.append(
        {
            "dayOffset": 8,
            "title": "Week 2 DSA drill: Trees, Graphs & Dynamic Programming",
            "description": "Solve 2 medium placement problems and review optimal vs brute-force complexity trade-offs.",
            "category": "coding",
            "route": "/app/coding",
            "duration": max(30, unit),
            "priority": "normal",
            "reason": "Week 2 progressive difficulty step.",
        }
    )

    planned.append(
        {
            "dayOffset": 10,
            "title": "Week 2 Core CS/Branch Quiz Checkpoint",
            "description": "Complete 2 subject quizzes in Technical Preparation to measure week-over-week retention.",
            "category": "technical",
            "route": "/app/technical",
            "duration": unit,
            "priority": "normal",
            "reason": "Measures retention against Week 1 baseline.",
        }
    )

    planned.append(
        {
            "dayOffset": 12,
            "title": "Full 5-question placement simulation + PDF self-audit",
            "description": "Run a full mock round for your target role and export your Candidate Assessment Report.",
            "category": "mock_interview",
            "route": "/app/interviews",
            "duration": max(30, unit),
            "priority": "normal",
            "reason": "End-of-cycle readiness benchmark.",
        }
    )

    tasks: list[RoadmapTask] = []
    for item in planned[:12]:
        due = today + timedelta(days=item["dayOffset"])
        week_num = 1 if item["dayOffset"] < 7 else 2
        tasks.append(
            RoadmapTask(
                roadmap_id=roadmap.id,
                user_id=user.id,
                week_number=week_num,
                due_date=due.isoformat(),
                title=item["title"][:220],
                description=item["description"],
                category=item["category"],
                route=item["route"],
                duration_minutes=item["duration"],
                priority=item["priority"],
                adaptation_reason=item.get("reason"),
                completed=False,
            )
        )

    summary = (
        " ".join(adaptation_notes)
        if adaptation_notes
        else f"Balanced 2-week baseline roadmap configured for {target_role} ({daily_mins} min/day). Complete quizzes and mock interviews to automatically adapt future priorities."
    )
    return tasks, summary


def build_roadmap_payload(roadmap: StudyRoadmap) -> dict:
    today_iso = date.today().isoformat()
    tasks = list(roadmap.tasks or [])
    total = len(tasks)
    completed = [t for t in tasks if t.completed]
    overdue = [t for t in tasks if not t.completed and t.due_date < today_iso]
    due_today = [t for t in tasks if not t.completed and t.due_date == today_iso]
    revision_reminders = [
        t.to_dict()
        for t in tasks
        if not t.completed and (t.category == "revision" or t.priority == "high")
    ][:4]

    week_stats = []
    for wk in sorted({t.week_number for t in tasks}):
        wk_tasks = [t for t in tasks if t.week_number == wk]
        wk_done = len([t for t in wk_tasks if t.completed])
        week_stats.append(
            {
                "week": wk,
                "total": len(wk_tasks),
                "completed": wk_done,
                "pct": round((wk_done / len(wk_tasks)) * 100) if wk_tasks else 0,
            }
        )

    return {
        "roadmap": roadmap.to_dict(),
        "stats": {
            "totalTasks": total,
            "completedTasks": len(completed),
            "completionPct": round((len(completed) / total) * 100) if total else 0,
            "missedCount": len(overdue),
            "dueTodayCount": len(due_today),
            "weeklyGoals": week_stats,
        },
        "missedTasks": [t.to_dict() for t in overdue],
        "revisionReminders": revision_reminders,
        "tasks": [t.to_dict() for t in tasks],
    }
