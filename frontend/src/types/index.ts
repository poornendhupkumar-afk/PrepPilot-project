export interface UserProfile {
  collegeName: string;
  degree: string;
  branch: string;
  academicYear: string;
  graduationYear: number | null;
  technicalSkills: string[];
  preferredLanguages: string[];
  targetRole: string;
  targetCompanies: string[];
  preparationGoals: string;
  dailyStudyMinutes: number;
  allowVideoAnalysis: boolean;
  allowRecordingStorage: boolean;
  updatedAt: string | null;
}

export interface User {
  id: string;
  email: string;
  fullName: string;
  role: string;
  collegeId: string | null;
  onboardingCompleted: boolean;
  createdAt: string | null;
  lastLoginAt: string | null;
  profile: UserProfile | null;
}

export interface SpeechMetrics {
  wordCount: number;
  fillerCount: number;
  fillerRatePct: number;
  fillerBreakdown: Record<string, number>;
  repeatedPhrases?: string[];
  durationSeconds: number | null;
  wordsPerMinute: number | null;
  paceAssessment: string;
}

export interface TimelineEvent {
  second: number;
  label: string;
  kind: "pause" | "look_away" | "off_center" | "face_lost";
}

export interface PresentationMetrics {
  sampledFrames?: number;
  faceVisibilityPct?: number;
  cameraFramingPct?: number;
  gazeAlignmentPct?: number;
  lookAwayCount?: number;
  longPauseCount?: number;
  videoAnalysisEnabled?: boolean;
  timelineEvents?: TimelineEvent[];
}

export interface AnswerEvaluation {
  score: number;
  rubric: Record<string, number>;
  strengths: string[];
  improvements: string[];
  presentationNotes: string[];
  summary: string;
  aiGenerated: boolean;
  speechMetrics: SpeechMetrics;
  presentationMetrics: PresentationMetrics;
  formattedText: string;
}

export interface InterviewAnswerRecord {
  id?: string;
  questionIndex: number;
  question: string;
  answer: string;
  transcript: string;
  feedback: string;
  score: number | null;
  metrics: {
    rubric?: Record<string, number>;
    speechMetrics?: SpeechMetrics;
    presentationMetrics?: PresentationMetrics;
    strengths?: string[];
    improvements?: string[];
    presentationNotes?: string[];
    summary?: string;
    localRecordingUrl?: string;
    localRecordingType?: "audio" | "video";
  };
}

export interface InterviewSessionSummary {
  id: string;
  role: string;
  category: string;
  branch: string | null;
  difficulty: string;
  mode: string;
  questionCount: number;
  answeredCount: number;
  durationSeconds: number;
  averageScore: number | null;
  status: string;
  createdAt: string | null;
  completedAt: string | null;
}

export interface InterviewSessionDetail extends InterviewSessionSummary {
  overallFeedback: string | null;
  structuredSummary: {
    averageScore?: number;
    finalScore?: number;
    competencySummary?: string;
    consistentStrengths?: string[];
    developmentAreas?: string[];
    recommendations?: string[];
    aiGenerated?: boolean;
  } | null;
  answers: InterviewAnswerRecord[];
}

export interface DashboardData {
  hasActivity: boolean;
  metrics: {
    readinessScore: number | null;
    interviewsCompleted: number;
    averagePerformance: number | null;
    technicalScore: number | null;
    codingScore: number | null;
    communicationScore: number | null;
    hrScore: number | null;
    streakDays: number;
  };
  weakAreas: Array<{
    topic: string;
    averageScore: number;
    sessions: number;
    recommendation: string;
  }>;
  recentSessions: InterviewSessionSummary[];
  weeklyProgress: Array<{
    date: string;
    label: string;
    sessions: number;
    averageScore: number | null;
  }>;
  todayTasks: Array<{
    id: string;
    title: string;
    description: string;
    route: string;
    completed: boolean;
    category: string;
  }>;
  rubricNote: string;
}
