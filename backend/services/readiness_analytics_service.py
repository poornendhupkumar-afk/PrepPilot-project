from datetime import datetime, timedelta, timezone
from sqlalchemy import desc, select
from backend.models import (
    ActivityLog,
    CodingSubmission,
    HrStory,
    InterviewSession,
    ProjectDefenceSession,
    QuizAttempt,
    RoadmapTask,
    User,
)


def _avg(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def build_readiness_analytics(db, user: User) -> dict:
    interviews = (
        db.execute(
            select(InterviewSession)
            .where(InterviewSession.user_id == user.id, InterviewSession.status == "completed")
            .order_by(InterviewSession.created_at)
        )
        .scalars()
        .all()
    )
    quizzes = (
        db.execute(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == user.id)
            .order_by(QuizAttempt.created_at)
        )
        .scalars()
        .all()
    )
    coding_subs = (
        db.execute(
            select(CodingSubmission)
            .where(CodingSubmission.user_id == user.id, CodingSubmission.submission_type == "submit")
            .order_by(CodingSubmission.created_at)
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
            .order_by(ProjectDefenceSession.created_at)
        )
        .scalars()
        .all()
    )
    hr_stories = (
        db.execute(select(HrStory).where(HrStory.user_id == user.id))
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
    roadmap_tasks = (
        db.execute(select(RoadmapTask).where(RoadmapTask.user_id == user.id))
        .scalars()
        .all()
    )

    verified_coding = [
        s for s in coding_subs if s.status in ("passed", "failed") and (s.sample_total + s.hidden_total) > 0
    ]
    coding_pcts = [
        round(((s.sample_passed + s.hidden_passed) / max(1, s.sample_total + s.hidden_total)) * 100.0, 1)
        for s in verified_coding
    ]
    dsa_quiz_pcts = [q.score_pct for q in quizzes if q.subject_slug == "dsa"]
    dsa_scores = [*dsa_quiz_pcts, *coding_pcts]

    all_quiz_pcts = [q.score_pct for q in quizzes]
    tech_interview_pcts = [
        s.average_score * 10.0
        for s in interviews
        if s.average_score is not None and (s.category or "").lower() in ("technical", "stress_test")
    ]
    cs_fundamentals_vals = [*all_quiz_pcts, *tech_interview_pcts]

    problem_solving_vals = [
        s.average_score * 10.0
        for s in interviews
        if s.average_score is not None and (s.category or "").lower() in ("technical", "stress_test", "general")
    ]
    comm_vals = [
        s.average_score * 10.0
        for s in interviews
        if s.average_score is not None and (s.mode or "").lower() in ("audio", "video")
    ]
    hr_interview_vals = [
        s.average_score * 10.0
        for s in interviews
        if s.average_score is not None and (s.category or "").lower() in ("hr", "behavioral")
    ]
    hr_story_vals = [
        float(st.feedback_json["score"]) * 10.0
        for st in hr_stories
        if isinstance(st.feedback_json, dict) and st.feedback_json.get("score") is not None
    ]
    hr_vals = [*hr_interview_vals, *hr_story_vals]

    defence_vals = [d.average_score * 10.0 for d in defences if d.average_score is not None]

    cutoff_14d = datetime.now(timezone.utc) - timedelta(days=14)
    recent_active_days = {
        a.created_at.astimezone(timezone.utc).date()
        for a in activities
        if a.created_at and a.created_at.replace(tzinfo=timezone.utc if a.created_at.tzinfo is None else a.created_at.tzinfo) >= cutoff_14d
    }
    consistency_pct = (
        min(100.0, round((len(recent_active_days) / 7.0) * 100.0, 1))
        if recent_active_days
        else None
    )

    skills = [
        {
            "key": "dsa",
            "label": "DSA Proficiency",
            "scorePct": _avg(dsa_scores),
            "evidenceCount": len(dsa_scores),
            "sourceType": "objective",
            "note": "Derived from DSA quiz accuracy and verified Coding Lab test runs.",
        },
        {
            "key": "programming",
            "label": "Programming Ability",
            "scorePct": _avg(coding_pcts),
            "evidenceCount": len(coding_pcts),
            "sourceType": "objective",
            "note": "Derived strictly from verified Coding Lab sample & hidden test pass rates.",
        },
        {
            "key": "fundamentals",
            "label": "CS & Core Fundamentals",
            "scorePct": _avg(cs_fundamentals_vals),
            "evidenceCount": len(cs_fundamentals_vals),
            "sourceType": "blended",
            "note": "Combines objective subject quizzes with technical interview evaluations.",
        },
        {
            "key": "problem_solving",
            "label": "Problem-Solving",
            "scorePct": _avg(problem_solving_vals),
            "evidenceCount": len(problem_solving_vals),
            "sourceType": "ai_qualitative",
            "note": "Evaluated across technical, general, and stress-test mock interviews.",
        },
        {
            "key": "communication",
            "label": "Communication",
            "scorePct": _avg(comm_vals),
            "evidenceCount": len(comm_vals),
            "sourceType": "blended",
            "note": "Derived from spoken Audio/Video rounds with speaking pace & filler signals.",
        },
        {
            "key": "hr_readiness",
            "label": "HR Readiness",
            "scorePct": _avg(hr_vals),
            "evidenceCount": len(hr_vals),
            "sourceType": "ai_qualitative",
            "note": "Derived from HR/Behavioral mock rounds and reviewed STAR stories.",
        },
        {
            "key": "project_explanation",
            "label": "Project Explanation",
            "scorePct": _avg(defence_vals),
            "evidenceCount": len(defence_vals),
            "sourceType": "ai_qualitative",
            "note": "Derived from completed AI Project Defence Simulator panels.",
        },
        {
            "key": "consistency",
            "label": "Interview Consistency",
            "scorePct": consistency_pct,
            "evidenceCount": len(recent_active_days),
            "sourceType": "objective",
            "note": f"Active on {len(recent_active_days)} day(s) in the last 14 days (target: 7+ active days).",
        },
    ]

    scored_events: list[tuple[datetime, float, str]] = []
    for s in interviews:
        if s.average_score is not None and s.created_at:
            scored_events.append((s.created_at, s.average_score * 10.0, f"Interview: {s.role}"))
    for q in quizzes:
        if q.created_at:
            scored_events.append((q.created_at, q.score_pct, f"Quiz: {q.subject_slug.upper()}"))
    for d in defences:
        if d.average_score is not None and d.created_at:
            scored_events.append((d.created_at, d.average_score * 10.0, "Project Defence"))
    scored_events.sort(key=lambda item: item[0])

    comparison = {
        "hasComparison": False,
        "previousAvgPct": None,
        "currentAvgPct": None,
        "deltaPct": None,
        "trend": "baseline",
        "timeline": [
            {"label": lbl, "scorePct": round(val, 1), "date": dt.isoformat()[:10]}
            for dt, val, lbl in scored_events[-10:]
        ],
    }
    if len(scored_events) >= 2:
        mid = len(scored_events) // 2
        prev_vals = [x[1] for x in scored_events[:mid]]
        curr_vals = [x[1] for x in scored_events[mid:]]
        prev_avg = round(sum(prev_vals) / len(prev_vals), 1)
        curr_avg = round(sum(curr_vals) / len(curr_vals), 1)
        delta = round(curr_avg - prev_avg, 1)
        comparison.update(
            {
                "hasComparison": True,
                "previousAvgPct": prev_avg,
                "currentAvgPct": curr_avg,
                "deltaPct": delta,
                "trend": "improving" if delta >= 2.0 else ("declining" if delta <= -2.0 else "steady"),
            }
        )

    weak_topics = []
    for skill in skills:
        if skill["scorePct"] is not None and skill["scorePct"] < 70.0:
            weak_topics.append(
                {
                    "topic": skill["label"],
                    "scorePct": skill["scorePct"],
                    "recommendation": f"Prioritize targeted practice for {skill['label']} — currently averaging {skill['scorePct']}%.",
                }
            )
    weak_topics.sort(key=lambda item: item["scorePct"])

    recommendations = [w["recommendation"] for w in weak_topics[:3]]
    unmeasured = [s["label"] for s in skills if s["scorePct"] is None]
    if unmeasured:
        recommendations.append(
            f"Establish baselines in unmeasured dimensions: {', '.join(unmeasured[:3])}."
        )
    if not recommendations:
        recommendations.append(
            "All measured dimensions are 70%+. Challenge yourself with Hard-level Stress Test and Project Defence panels."
        )

    measured_scores = [s["scorePct"] for s in skills if s["scorePct"] is not None]
    overall_readiness = round(sum(measured_scores) / len(measured_scores)) if measured_scores else None

    completed_roadmap_tasks = len([t for t in roadmap_tasks if t.completed])
    objective_summary = {
        "quizzesCompleted": len(quizzes),
        "averageQuizPct": _avg(all_quiz_pcts),
        "verifiedCodingSubmissions": len(verified_coding),
        "codingProblemsSolved": len({s.problem_slug for s in verified_coding if s.status == "passed"}),
        "activeDaysLast14": len(recent_active_days),
        "roadmapTasksCompleted": completed_roadmap_tasks,
        "roadmapTasksTotal": len(roadmap_tasks),
    }

    qualitative_summary = {
        "interviewsCompleted": len(interviews),
        "averageInterviewScore": _avg([s.average_score for s in interviews if s.average_score is not None]),
        "projectDefencesCompleted": len(defences),
        "averageDefenceScore": _avg([d.average_score for d in defences if d.average_score is not None]),
        "hrStoriesReviewed": len(hr_story_vals),
    }

    return {
        "overallReadinessPct": overall_readiness,
        "measuredDimensions": len(measured_scores),
        "totalDimensions": len(skills),
        "skills": skills,
        "comparison": comparison,
        "weakTopics": weak_topics,
        "recommendations": recommendations,
        "objectiveMetrics": objective_summary,
        "qualitativeMetrics": qualitative_summary,
        "rubric": {
            "methodology": "Overall readiness averages only the skill dimensions you have actually practised (0–100 scale). Objective quiz/coding pass rates are displayed separately from AI qualitative evaluations.",
            "disclaimer": "Placement readiness tracks preparation progress across PrepPilot activities and is NOT a guaranteed probability of getting hired.",
        },
    }
