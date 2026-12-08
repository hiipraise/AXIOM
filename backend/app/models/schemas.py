# app/models/schemas.py
# Only the CVData model and new request schemas shown — merge with your existing file.
# All existing fields preserved. Three new fields added to CVData.
# Two new request bodies added for review and keyword gap analysis.

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, EmailStr, Field

# ─── Existing models (unchanged) ─────────────────────────────────────────────

class UserRole(str, Enum):
    user = "user"
    staff = "staff"
    admin = "admin"
    superadmin = "superadmin"


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_\-]+$")
    password: str = Field(..., min_length=6, max_length=72)
    email: EmailStr | None = None
    secret_question: str | None = None
    secret_answer: str | None = None


class UserLogin(BaseModel):
    username: str
    password: str


class RegisterWithCV(BaseModel):
    """Register a new user and import their guest CV data."""
    username: str = Field(..., min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_\-]+$")
    password: str = Field(..., min_length=6, max_length=72)
    email: EmailStr | None = None
    secret_question: str | None = None
    secret_answer: str | None = None
    cv_title: str = "My CV"
    cv_data: dict


class RoadmapProgressItem(BaseModel):
    """Single completed roadmap item."""
    step_id: str
    completed_at: datetime


class RoadmapProgressUpdate(BaseModel):
    """Update user's roadmap progress."""
    step_id: str


class RoadmapStepComplete(BaseModel):
    """Mark a roadmap step as complete."""
    step_id: str


class UserOut(BaseModel):
    id: str
    username: str
    email: str | None
    email_notifications: bool = False
    role: UserRole
    must_change_password: bool
    created_at: datetime
    is_active: bool
    roadmap_progress: list[RoadmapProgressItem] = Field(default_factory=list)


class PasswordChange(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=6)


class ForgotUsername(BaseModel):
    email: str | None = None
    secret_question: str | None = None
    secret_answer: str | None = None


class RecoverAccount(BaseModel):
    username: str
    secret_answer: str
    new_password: str = Field(..., min_length=6)


class PersonalInfo(BaseModel):
    full_name: str = ""
    job_title: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""
    portfolio: str = ""
    website: str = ""


class ExperienceItem(BaseModel):
    company: str = ""
    role: str = ""
    start_date: str = ""
    end_date: str = ""
    current: bool = False
    description: str = ""
    achievements: list[str] = []


class EducationItem(BaseModel):
    institution: str = ""
    degree: str = ""
    field: str = ""
    start_date: str = ""
    end_date: str = ""
    grade: str = ""
    description: str = ""


class CertificationItem(BaseModel):
    name: str = ""
    issuer: str = ""
    date: str = ""
    expiry: str = ""
    credential_id: str = ""
    url: str = ""


class ProjectItem(BaseModel):
    name: str = ""
    description: str = ""
    technologies: list[str] = []
    url: str = ""
    start_date: str = ""
    end_date: str = ""


class AwardItem(BaseModel):
    title: str = ""
    issuer: str = ""
    date: str = ""
    description: str = ""


class LanguageItem(BaseModel):
    language: str = ""
    proficiency: str = ""


class VolunteerItem(BaseModel):
    organization: str = ""
    role: str = ""
    start_date: str = ""
    end_date: str = ""
    description: str = ""


# ─── CVData — three new fields added ─────────────────────────────────────────

class CVData(BaseModel):
    personal_info: PersonalInfo = Field(default_factory=PersonalInfo)
    summary: str = ""
    skills: list[str] = []
    experience: list[ExperienceItem] = []
    education: list[EducationItem] = []
    certifications: list[CertificationItem] = []
    projects: list[ProjectItem] = []
    awards: list[AwardItem] = []
    languages: list[LanguageItem] = []
    volunteer: list[VolunteerItem] = []
    job_description: str = ""

    # ── NEW ──────────────────────────────────────────────────────────────────
    # Stored on the CV, not the user — one CV can be tailored differently
    career_level: str = ""
    # Valid values: student | graduate | mid | senior | career_switch | executive
    # Empty string = general (no level-specific prompt injection)

    industry: str = ""
    # Valid values: tech | business | marketing | health | creative |
    #               engineering | education | legal | general
    # Empty string = general

    target_role: str = ""
    # Free text — e.g. "Senior Product Manager at a fintech startup"
    # Used directly in prompt injection and review scoring


# ─── Existing CV schemas (unchanged) ─────────────────────────────────────────

class CVCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    data: CVData = Field(default_factory=CVData)
    is_public: bool = False
    theme: str = "minimal"
    page_count: int = Field(default=1, ge=1, le=3)
    template: str = "standard"
    show_name: bool = True
    show_email: bool = False
    show_phone: bool = False
    show_experience: bool = True


class CVUpdate(BaseModel):
    title: str | None = None
    data: CVData | None = None
    is_public: bool | None = None
    show_name: bool | None = None
    show_email: bool | None = None
    show_phone: bool | None = None
    show_experience: bool | None = None
    theme: str | None = None
    page_count: int | None = None
    template: str | None = None


class CVHistoryRequest(BaseModel):
    history_id: str


class CVHistoryResponse(BaseModel):
    id: str
    title: str
    saved_at: datetime
    snapshot: dict


class CVOut(BaseModel):
    id: str
    owner_id: str
    owner_username: str
    title: str
    data: CVData
    is_public: bool
    show_name: bool = True
    show_email: bool = False
    show_phone: bool = False
    show_experience: bool = True
    theme: str
    page_count: int
    template: str
    slug: str | None
    created_at: datetime
    updated_at: datetime


class AIPromptRequest(BaseModel):
    message: str
    cv_data: CVData | None = None
    context: str | None = None


class AIInterviewRequest(BaseModel):
    message: str
    history: list[dict] = Field(default_factory=list)
    cv_data: CVData | None = None


class AIEditRequest(BaseModel):
    instruction: str
    cv_data: CVData
    section: str | None = None


class JobMatchRequest(BaseModel):
    cv_data: CVData
    job_description: str


# ─── NEW request schemas ──────────────────────────────────────────────────────

class CVReviewRequest(BaseModel):
    cv_data: CVData
    job_description: str | None = None
    # job_description is optional — review works without it,
    # but ATS keyword gap section only populates when provided


class OptimizeBulletsRequest(BaseModel):
    cv_data: CVData
    experience_index: int = Field(..., ge=0)
    # Index into cv_data.experience — optimises that single entry


class KeywordGapRequest(BaseModel):
    cv_data: CVData
    job_description: str


class JobResult(BaseModel):
    id: str
    title: str
    company: str
    location: str
    remote: bool = False
    salary_min: float | None = None
    salary_max: float | None = None
    currency: str = ""
    description: str = ""
    apply_url: str = ""
    posted_at: datetime
    source: str
    category: str = ""
    logo_url: str | None = None


class NotificationCreate(BaseModel):
    user_id: str
    title: str
    body: str = ""
    kind: str = "general"
    link: str = ""


class NotificationOut(BaseModel):
    id: str
    user_id: str
    title: str
    body: str = ""
    kind: str = "general"
    link: str = ""
    read: bool = False
    created_at: datetime


class SourceHealth(BaseModel):
    configured: int = 0
    succeeded: int = 0
    failed: int = 0
    sources_with_results: list[str] = Field(default_factory=list)
    warning: str = ""


class JobSearchResponse(BaseModel):
    items: list[JobResult]
    total: int = 0
    page: int = 1
    per_page: int = 20
    cached: bool = False
    source_health: SourceHealth = Field(default_factory=SourceHealth)


class CoverLetterRequest(BaseModel):
    cv_data: CVData
    job_title: str = Field(..., min_length=1, max_length=200)
    company: str = Field(..., min_length=1, max_length=200)
    job_description: str = Field(..., max_length=5000)


class CoverLetterResponse(BaseModel):
    cover_letter: str


class JobMatchResponse(BaseModel):
    present_keywords: list[str] = []
    missing_keywords: list[dict] = []
    ats_score_estimate: int = 0
    notes: str = ""
    match_percentage: int = 0
    verdict: str = ""


class SavedJobToggleResponse(BaseModel):
    saved: bool


class JobSaveEntry(BaseModel):
    id: str
    user_id: str
    job_id: str
    saved_at: datetime
    job: JobResult | None = None


class CVKeywordTrendItem(BaseModel):
    keyword: str
    priority: str = "medium"
    suggested_placement: str = ""


class CVAnalyticsCreate(BaseModel):
    ats_score: int = Field(..., ge=0, le=100)
    present_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[CVKeywordTrendItem] = Field(default_factory=list)
    job_description: str = ""
    source: str = "keyword_gap"


class CVAnalyticsEventOut(CVAnalyticsCreate):
    id: str
    cv_id: str
    owner_id: str
    created_at: datetime


class CVKeywordTrendOut(BaseModel):
    keyword: str
    count: int
    priority: str = "medium"
    suggested_placement: str = ""
    last_seen_at: datetime


class CVAnalyticsOut(BaseModel):
    cv_id: str
    events: list[CVAnalyticsEventOut] = Field(default_factory=list)
    missing_keyword_trends: list[CVKeywordTrendOut] = Field(default_factory=list)
    present_keyword_trends: list[CVKeywordTrendOut] = Field(default_factory=list)


class SkillGapRequest(BaseModel):
    cv_data: CVData
    target_role: str = Field(..., min_length=2, max_length=140)


class SkillGapItem(BaseModel):
    skill: str
    priority: str = "medium"
    reason: str = ""
    current_evidence: str = ""


class LearningRoadmapStep(BaseModel):
    phase: str
    focus: str
    skills: list[str] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)
    project: str = ""
    outcome: str = ""


class SkillGapResponse(BaseModel):
    target_role: str
    readiness_score: int = Field(..., ge=0, le=100)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[SkillGapItem] = Field(default_factory=list)
    roadmap: list[LearningRoadmapStep] = Field(default_factory=list)
    notes: str = ""

    # ── NEW: Market data ────────────────────────────────────────────────────
    skill_demand: dict[str, float] = Field(default_factory=dict)
    """Skill demand scores (0-100) from real job postings. key=skill, value=demand."""
    total_jobs_analyzed: int = 0
    sample_titles: list[str] = Field(default_factory=list)


# ─── Skill Endorsement models ────────────────────────────────────────────────

class SkillEndorsementCreate(BaseModel):
    skill: str = Field(..., min_length=1, max_length=120)
    cv_id: str | None = None
    comment: str = ""


class SkillEndorsementOut(BaseModel):
    id: str
    user_id: str
    skill: str
    cv_id: str | None = None
    endorser_username: str = ""
    comment: str = ""
    created_at: datetime


class SkillEndorsementSummary(BaseModel):
    skill: str
    count: int = 0
    endorsements: list[SkillEndorsementOut] = Field(default_factory=list)


# ─── Course Link models ───────────────────────────────────────────────────────

class CourseLink(BaseModel):
    title: str
    url: str
    platform: str = ""
    cost: str = "free"  # free | paid


class SkillCourses(BaseModel):
    skill: str
    courses: list[CourseLink] = Field(default_factory=list)


class SkillGapWithCourses(SkillGapItem):
    courses: list[CourseLink] = Field(default_factory=list)

class ReviewCardDifficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class InterviewTopic(BaseModel):
    name: str
    count: int = 0
    avg_score: float | None = None
    trend: str = "stable"  # improving | declining | stable


class ReviewCardCreate(BaseModel):
    session_id: str
    question: str
    answer: str = ""
    topic: str = "general"
    difficulty: ReviewCardDifficulty = ReviewCardDifficulty.medium


class ReviewCardRating(BaseModel):
    card_id: str
    rating: ReviewCardDifficulty


class ReviewCardOut(BaseModel):
    id: str
    user_id: str
    session_id: str
    question: str
    answer: str = ""
    topic: str = "general"
    difficulty: str = "medium"
    last_reviewed: datetime | None = None
    review_count: int = 0
    next_review_at: datetime | None = None
    created_at: datetime


class DifficultyAdjustRequest(BaseModel):
    mode: str = ""
    recent_scores: list[int] = Field(default_factory=list)


class DifficultyAdjustResponse(BaseModel):
    level: str  # beginner | intermediate | advanced
    max_questions: int
    description: str


class InterviewMode(str, Enum):
    behavioural = "behavioural"
    technical = "technical"
    full = "full"


class InterviewStartRequest(BaseModel):
    cv_id: str
    job_id: str | None = None
    job_description: str | None = None
    mode: InterviewMode = InterviewMode.behavioural
    use_star: bool = True
    force: bool = False


class InterviewStartResponse(BaseModel):
    session_id: str
    first_question: str


class InterviewAnswerRequest(BaseModel):
    session_id: str
    answer: str = Field(..., min_length=1)


class InterviewScore(BaseModel):
    clarity: int = Field(default=0, ge=0, le=10)
    specificity: int = Field(default=0, ge=0, le=10)
    evidence: int = Field(default=0, ge=0, le=10)
    length: int = Field(default=0, ge=0, le=10)


class InterviewFeedback(BaseModel):
    score: InterviewScore = Field(default_factory=InterviewScore)
    overall_score: int = Field(default=0, ge=0, le=100)
    what_was_strong: str = ""
    what_was_vague: str = ""
    suggested_improvement: str = ""


class InterviewAnswerResponse(BaseModel):
    feedback: InterviewFeedback
    next_question: str | None = None
    done: bool = False


class InterviewSessionListItem(BaseModel):
    id: str
    cv_id: str
    job_id: str | None = None
    job_title: str = ""
    company: str = ""
    mode: InterviewMode
    status: str = "active"
    created_at: datetime
    updated_at: datetime
    question_count: int = 0
    answered_count: int = 0
    overall_score: int | None = None
    share_token: str | None = None
    share_expires_at: datetime | None = None


class InterviewMessageOut(BaseModel):
    id: str
    session_id: str
    question: str
    answer: str = ""
    feedback: InterviewFeedback | None = None
    created_at: datetime
    answered_at: datetime | None = None


class InterviewSessionDetail(InterviewSessionListItem):
    job_description: str = ""
    summary: dict | None = None
    messages: list[InterviewMessageOut] = Field(default_factory=list)


# ─── Input validation schemas ────────────────────────────────────────────────

class AnnouncementCreate(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    type: str = Field(default="info", pattern=r"^(info|success|warning|error)$")
    scheduled_at: datetime | None = None
    target_segment: str = Field(default="all", pattern=r"^(all|new_users|active_users|role:user|role:staff|role:admin)$")


class AnnouncementUpdate(BaseModel):
    text: str | None = Field(None, min_length=1, max_length=2000)
    type: str | None = Field(None, pattern=r"^(info|success|warning|error)$")
    scheduled_at: datetime | None = None
    target_segment: str | None = Field(None, pattern=r"^(all|new_users|active_users|role:user|role:staff|role:admin)$")


TARGET_SEGMENT_LABELS = {
    "all": "All users",
    "new_users": "New users (first 7 days)",
    "active_users": "Active users (last 30 days)",
    "role:user": "Role: User",
    "role:staff": "Role: Staff",
    "role:admin": "Role: Admin",
}


class FeedbackSubmit(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    type: str = Field(default="other", pattern=r"^(rate|keep|add|remove|other)$")
    rating: int | None = Field(None, ge=1, le=5)
    page_url: str | None = None


class AnalyticsEvent(BaseModel):
    event_type: str = Field(..., min_length=1, max_length=100)
    event_data: dict | None = None
    page_url: str | None = None


class ProfileUpdate(BaseModel):
    email: EmailStr | None = None
    email_notifications: bool | None = None


class ExportRequest(BaseModel):
    cv_id: str | None = Field(default=None, min_length=24, max_length=24)
    format: str = Field(default="pdf", pattern=r"^(pdf|html|markdown)$")
    theme: str | None = None
    html: str | None = Field(None, max_length=5_000_000)
    data: dict | None = None
    title: str | None = Field(None, max_length=120)
    username: str | None = Field(None, max_length=30)
    template: str | None = None


class ForgotUsernameRequest(BaseModel):
    email: EmailStr | None = None


class UserRoleUpdate(BaseModel):
    role: str = Field(..., pattern=r"^(user|staff|admin|superadmin)$")


# Email request/response models
class EmailSendRequest(BaseModel):
    to: str | list[str] = Field(..., min_length=1)
    subject: str = Field(..., min_length=1, max_length=200)
    html: str | None = Field(None, max_length=500_000)
    template_key: str | None = None
    variables: dict | None = None


class EmailBatchRequest(BaseModel):
    to: list[str] = Field(..., min_length=1)
    subject: str = Field(..., min_length=1, max_length=200)
    html: str | None = Field(None, max_length=500_000)
    template_key: str | None = None
    variables: dict | None = None
    batch_size: int = Field(default=50, ge=1, le=500)
    batch_interval_minutes: int = Field(default=15, ge=1, le=1440)


class EmailSendResponse(BaseModel):
    success: bool
    message: str = ""


# ─── Notification preferences ──────────────────────────────────────────────────

class QuietHours(BaseModel):
    enabled: bool = False
    start: str = "22:00"  # HH:MM in UTC
    end: str = "08:00"    # HH:MM in UTC


class NotificationPreferences(BaseModel):
    email_notifications: bool = True
    push_notifications: bool = False
    quiet_hours: QuietHours = Field(default_factory=QuietHours)
    kinds: dict[str, bool] = Field(default_factory=lambda: {
        "general": True,
        "application": True,
        "interview": True,
        "review_card": True,
        "announcement": True,
    })


class PushSubscription(BaseModel):
    endpoint: str
    keys: dict  # { p256dh: str, auth: str }


class PushSubscriptionResponse(BaseModel):
    success: bool
    message: str = ""


# Search result models
class CVSearchResult(BaseModel):
    id: str
    title: str
    owner_username: str
    updated_at: str | None = None


class JobSearchResult(BaseModel):
    id: str
    title: str
    company: str
    location: str
    source: str = "indeed"
    posted_at: str | None = None


class SearchResults(BaseModel):
    cvs: list[CVSearchResult] = []
    jobs: list[JobSearchResult] = []


# ─── Comment & Suggestion models ─────────────────────────────────────────────

class CommentCreate(BaseModel):
    section: str = Field(..., min_length=1, max_length=50)
    field_path: str = ""
    text: str = Field(..., min_length=1, max_length=2000)
    is_suggestion: bool = False
    suggested_value: str | None = Field(None, max_length=5000)
    parent_id: str | None = None


class CommentUpdate(BaseModel):
    text: str | None = Field(None, min_length=1, max_length=2000)
    resolved: bool | None = None


class CommentOut(BaseModel):
    id: str
    cv_id: str
    section: str
    field_path: str = ""
    user_id: str
    username: str = ""
    text: str
    is_suggestion: bool = False
    suggested_value: str | None = None
    resolved: bool = False
    parent_id: str | None = None
    created_at: datetime
    updated_at: datetime


# ─── CV Review (structured score) models ───────────────────────────────────────

class DimensionScore(BaseModel):
    """Single dimension score for a CV review."""
    name: str
    score: int = Field(..., ge=1, le=10)
    verdict: str = ""


class CVReviewResult(BaseModel):
    """Structured result of an AI CV review with validated scores."""
    overall_score: int = Field(..., ge=1, le=10)
    dimensions: list[DimensionScore] = Field(default_factory=list)
    critical_failures: list[str] = Field(default_factory=list)
    high_impact_improvements: list[str] = Field(default_factory=list)
    ats_keyword_gaps: list[str] = Field(default_factory=list)
    section_notes: str = ""
    what_is_working: list[str] = Field(default_factory=list)
    verdict: str = ""


# ─── Section Suggestion models ────────────────────────────────────────────────

class SectionSuggestion(BaseModel):
    section: str
    field: str = ""
    title: str
    description: str
    suggested_change: str | None = None
    priority: str = "medium"  # high | medium | low


class SectionSuggestionsResponse(BaseModel):
    suggestions: list[SectionSuggestion] = Field(default_factory=list)


# ─── Tone Adjustment models ───────────────────────────────────────────────────

class ToneAdjustRequest(BaseModel):
    cv_data: CVData
    section: str
    tone: str = "professional"  # professional | concise | assertive | confident | moderate | enthusiastic
    custom_instruction: str | None = Field(None, max_length=500)


TONE_OPTIONS = [
    "professional",
    "concise",
    "assertive",
    "confident",
    "moderate",
    "enthusiastic",
]


class ToneAdjustResponse(BaseModel):
    original: str
    adjusted: str
    section: str
    tone: str
