from datetime import datetime, timezone
import uuid
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database import Base


def utcnow():
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class College(Base):
    __tablename__ = "colleges"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    domain: Mapped[str | None] = mapped_column(String(120), nullable=True)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    users: Mapped[list["User"]] = relationship(back_populates="college")
    drives: Mapped[list["PlacementDrive"]] = relationship(
        back_populates="college", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "domain": self.domain or "",
            "city": self.city or "",
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="student", nullable=False)
    college_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("colleges.id", ondelete="SET NULL"), nullable=True
    )
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    college: Mapped[College | None] = relationship(back_populates="users")
    profile: Mapped["UserProfile | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    interview_sessions: Mapped[list["InterviewSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    reset_tokens: Mapped[list["PasswordResetToken"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    activities: Mapped[list["ActivityLog"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    coding_submissions: Mapped[list["CodingSubmission"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    coding_drafts: Mapped[list["CodingDraft"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    quiz_attempts: Mapped[list["QuizAttempt"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    hr_stories: Mapped[list["HrStory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    resumes: Mapped[list["ResumeRecord"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    projects: Mapped[list["ProjectRecord"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    project_defences: Mapped[list["ProjectDefenceSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    roadmap: Mapped["StudyRoadmap | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    roadmap_tasks: Mapped[list["RoadmapTask"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    drive_enrollments: Mapped[list["DriveEnrollment"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "fullName": self.full_name,
            "role": self.role,
            "collegeId": self.college_id,
            "college": self.college.to_dict() if self.college else None,
            "onboardingCompleted": self.onboarding_completed,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "lastLoginAt": self.last_login_at.isoformat() if self.last_login_at else None,
            "profile": self.profile.to_dict() if self.profile else None,
        }


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    college_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    degree: Mapped[str | None] = mapped_column(String(120), nullable=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    academic_year: Mapped[str | None] = mapped_column(String(60), nullable=True)
    graduation_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    technical_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    preferred_languages: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    target_role: Mapped[str | None] = mapped_column(String(150), nullable=True)
    target_companies: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    preparation_goals: Mapped[str | None] = mapped_column(Text, nullable=True)
    daily_study_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    allow_video_analysis: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    allow_recording_storage: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="profile")

    def to_dict(self) -> dict:
        return {
            "collegeName": self.college_name or "",
            "degree": self.degree or "",
            "branch": self.branch or "",
            "academicYear": self.academic_year or "",
            "graduationYear": self.graduation_year,
            "technicalSkills": self.technical_skills or [],
            "preferredLanguages": self.preferred_languages or [],
            "targetRole": self.target_role or "",
            "targetCompanies": self.target_companies or [],
            "preparationGoals": self.preparation_goals or "",
            "dailyStudyMinutes": self.daily_study_minutes,
            "allowVideoAnalysis": self.allow_video_analysis,
            "allowRecordingStorage": self.allow_recording_storage,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped[User] = relationship(back_populates="reset_tokens")


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(50), default="technical", nullable=False)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    difficulty: Mapped[str] = mapped_column(String(32), default="Medium", nullable=False)
    mode: Mapped[str] = mapped_column(String(24), default="audio", nullable=False)
    question_count: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    average_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    overall_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    structured_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="completed", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="interview_sessions")
    answers: Mapped[list["InterviewAnswer"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="InterviewAnswer.question_index",
    )

    def to_summary_dict(self) -> dict:
        return {
            "id": self.id,
            "role": self.role,
            "category": self.category,
            "branch": self.branch,
            "difficulty": self.difficulty,
            "mode": self.mode,
            "questionCount": self.question_count,
            "answeredCount": len(self.answers),
            "durationSeconds": self.duration_seconds,
            "averageScore": round(self.average_score, 1) if self.average_score is not None else None,
            "status": self.status,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
        }

    def to_detail_dict(self) -> dict:
        base = self.to_summary_dict()
        base["overallFeedback"] = self.overall_feedback
        base["structuredSummary"] = self.structured_summary
        base["answers"] = [answer.to_dict() for answer in self.answers]
        return base


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_index: Mapped[int] = mapped_column(Integer, nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    answer_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    feedback_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    metrics_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    session: Mapped[InterviewSession] = relationship(back_populates="answers")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "questionIndex": self.question_index,
            "question": self.question_text,
            "answer": self.answer_text or self.transcript or "",
            "transcript": self.transcript or self.answer_text or "",
            "feedback": self.feedback_text or "",
            "score": round(self.score, 1) if self.score is not None else None,
            "metrics": self.metrics_json or {},
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    activity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    user: Mapped[User] = relationship(back_populates="activities")


class CodingSubmission(Base):
    __tablename__ = "coding_submissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    problem_slug: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    language: Mapped[str] = mapped_column(String(32), nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    submission_type: Mapped[str] = mapped_column(String(16), default="submit", nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    sample_passed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sample_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    hidden_passed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    hidden_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    runtime_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    results_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    user: Mapped[User] = relationship(back_populates="coding_submissions")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "problemSlug": self.problem_slug,
            "language": self.language,
            "submissionType": self.submission_type,
            "status": self.status,
            "samplePassed": self.sample_passed,
            "sampleTotal": self.sample_total,
            "hiddenPassed": self.hidden_passed,
            "hiddenTotal": self.hidden_total,
            "runtimeMs": self.runtime_ms,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class CodingDraft(Base):
    __tablename__ = "coding_drafts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    problem_slug: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    language: Mapped[str] = mapped_column(String(32), nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="coding_drafts")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    branch: Mapped[str] = mapped_column(String(64), nullable=False)
    subject_slug: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    topic_slug: Mapped[str | None] = mapped_column(String(120), nullable=True)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False)
    total_count: Mapped[int] = mapped_column(Integer, nullable=False)
    score_pct: Mapped[float] = mapped_column(Float, nullable=False)
    answers_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    user: Mapped[User] = relationship(back_populates="quiz_attempts")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "branch": self.branch,
            "subjectSlug": self.subject_slug,
            "topicSlug": self.topic_slug,
            "correctCount": self.correct_count,
            "totalCount": self.total_count,
            "scorePct": round(self.score_pct, 1),
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class HrStory(Base):
    __tablename__ = "hr_stories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    situation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    task: Mapped[str] = mapped_column(Text, default="", nullable=False)
    action: Mapped[str] = mapped_column(Text, default="", nullable=False)
    result: Mapped[str] = mapped_column(Text, default="", nullable=False)
    feedback_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="hr_stories")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "questionId": self.question_id,
            "questionText": self.question_text,
            "situation": self.situation,
            "task": self.task,
            "action": self.action,
            "result": self.result,
            "feedback": self.feedback_json,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }


class QuestionReport(Base):
    __tablename__ = "question_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    content_type: Mapped[str] = mapped_column(String(32), nullable=False)
    item_id: Mapped[str] = mapped_column(String(120), nullable=False)
    reason: Mapped[str] = mapped_column(String(120), nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ResumeRecord(Base):
    __tablename__ = "resume_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    filename: Mapped[str] = mapped_column(String(200), nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    last_jd_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_match_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="resumes")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "filename": self.filename,
            "extracted": self.extracted_json or {},
            "lastJdText": self.last_jd_text or "",
            "lastMatch": self.last_match_json,
            "charCount": len(self.raw_text or ""),
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }


class ProjectRecord(Base):
    __tablename__ = "project_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    objective: Mapped[str] = mapped_column(Text, default="", nullable=False)
    tech_stack: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    architecture_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    documentation_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    individual_contribution: Mapped[str] = mapped_column(Text, default="", nullable=False)
    github_url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    inspected_sources: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    analysis_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="projects")
    defence_sessions: Mapped[list["ProjectDefenceSession"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "objective": self.objective,
            "techStack": self.tech_stack or [],
            "architectureNotes": self.architecture_notes,
            "individualContribution": self.individual_contribution,
            "githubUrl": self.github_url or "",
            "inspectedSources": self.inspected_sources or [],
            "analysis": self.analysis_json or {},
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class ProjectDefenceSession(Base):
    __tablename__ = "project_defence_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("project_records.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(24), default="in_progress", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Medium", nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    average_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    turns_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    report_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="project_defences")
    project: Mapped[ProjectRecord] = relationship(back_populates="defence_sessions")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "projectId": self.project_id,
            "projectTitle": self.project.title if self.project else "",
            "status": self.status,
            "difficulty": self.difficulty,
            "totalQuestions": self.total_questions,
            "answeredCount": len([t for t in (self.turns_json or []) if t.get("answer")]),
            "averageScore": round(self.average_score, 1) if self.average_score is not None else None,
            "turns": self.turns_json or [],
            "report": self.report_json,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
        }


class StudyRoadmap(Base):
    __tablename__ = "study_roadmaps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    target_role: Mapped[str] = mapped_column(String(150), default="Software Developer", nullable=False)
    target_companies: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    expected_placement_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    daily_study_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    current_level: Mapped[str] = mapped_column(String(32), default="intermediate", nullable=False)
    focus_topics: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    adaptation_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="roadmap")
    tasks: Mapped[list["RoadmapTask"]] = relationship(
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="RoadmapTask.due_date, RoadmapTask.priority",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "targetRole": self.target_role,
            "targetCompanies": self.target_companies or [],
            "expectedPlacementDate": self.expected_placement_date or "",
            "dailyStudyMinutes": self.daily_study_minutes,
            "currentLevel": self.current_level,
            "focusTopics": self.focus_topics or [],
            "adaptationSummary": self.adaptation_summary or "",
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }


class RoadmapTask(Base):
    __tablename__ = "roadmap_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    roadmap_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("study_roadmaps.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    week_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    due_date: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="technical", nullable=False)
    route: Mapped[str] = mapped_column(String(120), default="/app/technical", nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    priority: Mapped[str] = mapped_column(String(16), default="normal", nullable=False)
    adaptation_reason: Mapped[str | None] = mapped_column(String(240), nullable=True)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    roadmap: Mapped[StudyRoadmap] = relationship(back_populates="tasks")
    user: Mapped[User] = relationship(back_populates="roadmap_tasks")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "weekNumber": self.week_number,
            "dueDate": self.due_date,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "route": self.route,
            "durationMinutes": self.duration_minutes,
            "priority": self.priority,
            "adaptationReason": self.adaptation_reason,
            "completed": self.completed,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
        }


class PlacementDrive(Base):
    __tablename__ = "placement_drives"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    college_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("colleges.id", ondelete="CASCADE"), index=True, nullable=True
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    company_name: Mapped[str] = mapped_column(String(140), nullable=False)
    drive_type: Mapped[str] = mapped_column(String(40), default="campus_mock", nullable=False)
    target_branches: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    role: Mapped[str] = mapped_column(String(150), default="Software Developer", nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="technical", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Medium", nullable=False)
    question_count: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    scheduled_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    college: Mapped[College | None] = relationship(back_populates="drives")
    enrollments: Mapped[list["DriveEnrollment"]] = relationship(
        back_populates="drive", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "collegeId": self.college_id,
            "collegeName": self.college.name if self.college else "Open Campus Track",
            "title": self.title,
            "companyName": self.company_name,
            "driveType": self.drive_type,
            "targetBranches": self.target_branches or [],
            "role": self.role,
            "category": self.category,
            "difficulty": self.difficulty,
            "questionCount": self.question_count,
            "description": self.description,
            "scheduledDate": self.scheduled_date or "",
            "isActive": self.is_active,
            "enrolledCount": len(self.enrollments),
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class DriveEnrollment(Base):
    __tablename__ = "drive_enrollments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    drive_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("placement_drives.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(24), default="enrolled", nullable=False)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    opt_in_leaderboard: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    drive: Mapped[PlacementDrive] = relationship(back_populates="enrollments")
    user: Mapped[User] = relationship(back_populates="drive_enrollments")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "driveId": self.drive_id,
            "status": self.status,
            "score": round(self.score, 1) if self.score is not None else None,
            "optInLeaderboard": self.opt_in_leaderboard,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
        }
