import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Camera,
  CameraOff,
  CheckCircle2,
  Clock,
  Download,
  Loader2,
  Mic,
  MicOff,
  Play,
  RotateCcw,
  Send,
  Square,
  Type,
  Video,
  Volume2,
  VolumeX,
} from "lucide-react";
import { BrandMark } from "../components/BrandMark";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiFetch, ApiError, buildApiUrl } from "../lib/api";
import { exportInterviewReportPdf } from "../lib/pdfExport";
import type {
  AnswerEvaluation,
  InterviewAnswerRecord,
  PresentationMetrics,
  TimelineEvent,
} from "../types";

declare global {
  interface Window {
    faceapi?: {
      nets: {
        tinyFaceDetector: { loadFromUri: (uri: string) => Promise<void> };
        faceLandmark68TinyNet: { loadFromUri: (uri: string) => Promise<void> };
      };
      TinyFaceDetectorOptions: new () => unknown;
      detectSingleFace: (
        input: HTMLVideoElement,
        options: unknown
      ) => {
        withFaceLandmarks: (
          useTinyModel: boolean
        ) => Promise<{
          detection: {
            box: { x: number; y: number; width: number; height: number };
          };
          landmarks: {
            getLeftEye: () => Array<{ x: number; y: number }>;
            getRightEye: () => Array<{ x: number; y: number }>;
            getNose: () => Array<{ x: number; y: number }>;
          };
        } | null>;
      };
    };
  }
}

type InterviewMode = "text" | "audio" | "video";
type InterviewCategory = "technical" | "hr" | "behavioral" | "general" | "stress_test";

const ROLE_LIST = [
  "Software Developer",
  "Backend Developer",
  "Frontend Developer",
  "Full Stack Developer",
  "Data Analyst",
  "Data Scientist",
  "Machine Learning Engineer",
  "DevOps Engineer",
  "Cloud Architect",
  "Cybersecurity Analyst",
  "QA Engineer",
  "Embedded Systems Engineer",
  "Mechanical Design Engineer",
  "Electronics Engineer",
  "Electrical Engineer",
  "Civil Structural Engineer",
  "Product Manager",
  "Business Analyst",
];

const BRANCH_LIST = [
  "",
  "Computer Science and Engineering (CSE)",
  "Information Technology (IT)",
  "Electronics and Communication (ECE)",
  "Electrical and Electronics (EEE)",
  "Mechanical Engineering",
  "Civil Engineering",
];

function formatTimer(totalSec: number): string {
  const mins = Math.floor(totalSec / 60);
  const secs = totalSec % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

const MAX_WHISPER_UPLOAD_BYTES = 25 * 1024 * 1024;

function selectSupportedRecordingMime(mode: InterviewMode): string {
  if (typeof MediaRecorder === "undefined" || typeof MediaRecorder.isTypeSupported !== "function") {
    return "";
  }
  const candidates =
    mode === "video"
      ? [
          "video/webm;codecs=vp8,opus",
          "video/webm;codecs=vp9,opus",
          "video/webm",
          "video/mp4",
        ]
      : [
          "audio/webm;codecs=opus",
          "audio/webm",
          "audio/mp4",
          "audio/ogg;codecs=opus",
          "audio/ogg",
        ];
  return candidates.find((candidate) => MediaRecorder.isTypeSupported(candidate)) || "";
}

function resolveExtensionForMime(mimeType: string): string | null {
  const base = (mimeType || "").split(";")[0].trim().toLowerCase();
  if (!base) return null;
  if (base === "audio/webm" || base === "video/webm") return ".webm";
  if (base === "audio/mp4" || base === "video/mp4") return ".mp4";
  if (base === "audio/m4a" || base === "audio/x-m4a") return ".m4a";
  if (base === "audio/ogg" || base === "video/ogg") return ".ogg";
  if (base === "audio/wav" || base === "audio/wave" || base === "audio/x-wav") return ".wav";
  if (base === "audio/mpeg" || base === "audio/mp3") return ".mp3";
  if (base === "audio/flac") return ".flac";
  return null;
}

function avgPoint(pts: Array<{ x: number; y: number }>) {
  const sum = pts.reduce((acc, p) => ({ x: acc.x + p.x, y: acc.y + p.y }), { x: 0, y: 0 });
  return { x: sum.x / pts.length, y: sum.y / pts.length };
}

export function MockInterviewPage({ guestMode = false }: { guestMode?: boolean }) {
  const { user } = useAuth();
  const { notify } = useToast();
  const [searchParams] = useSearchParams();

  const initialCategory = (searchParams.get("category") as InterviewCategory) || "technical";
  const profile = user?.profile;

  const [role, setRole] = useState(profile?.targetRole || "Software Developer");
  const [customRole, setCustomRole] = useState("");
  const [branch, setBranch] = useState(profile?.branch || "");
  const [category, setCategory] = useState<InterviewCategory>(
    ["technical", "hr", "behavioral", "general", "stress_test"].includes(initialCategory)
      ? initialCategory
      : "technical"
  );
  const [difficulty, setDifficulty] = useState("Medium");
  const [questionCount, setQuestionCount] = useState(3);
  const [mode, setMode] = useState<InterviewMode>("text");
  const [voiceOutputEnabled, setVoiceOutputEnabled] = useState(true);
  const [videoAnalysisEnabled, setVideoAnalysisEnabled] = useState(
    profile?.allowVideoAnalysis ?? true
  );

  const [stage, setStage] = useState<"setup" | "active" | "analyzing" | "complete">("setup");
  const [currentIndex, setCurrentIndex] = useState(0);
  const [currentQuestion, setCurrentQuestion] = useState("");
  const [loadingQuestion, setLoadingQuestion] = useState(false);
  const [textAnswer, setTextAnswer] = useState("");
  const [isRecording, setIsRecording] = useState(false);
  const [isSubmittingAnswer, setIsSubmittingAnswer] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [mediaError, setMediaError] = useState("");
  const [modelsReady, setModelsReady] = useState(false);
  const [aiConfigured, setAiConfigured] = useState<boolean | null>(null);

  const [answers, setAnswers] = useState<InterviewAnswerRecord[]>([]);
  const [overallFeedback, setOverallFeedback] = useState("");
  const [overallScore, setOverallScore] = useState<number | null>(null);
  const [savedSessionId, setSavedSessionId] = useState<string | null>(null);

  const usedQuestionsRef = useRef<string[]>([]);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const recordingMimeRef = useRef<string>("");
  const recordedChunksRef = useRef<Blob[]>([]);
  const videoPreviewRef = useRef<HTMLVideoElement | null>(null);
  const answerStartedAtRef = useRef<number>(Date.now());
  const frameIntervalRef = useRef<number | null>(null);
  const pauseIntervalRef = useRef<number | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const timelineEventsRef = useRef<TimelineEvent[]>([]);
  const localBlobUrlsRef = useRef<string[]>([]);
  const playbackRefs = useRef<Record<number, HTMLMediaElement | null>>({});
  const frameStatsRef = useRef({
    totalSamples: 0,
    visibleFrames: 0,
    centeredFrames: 0,
    alignedFrames: 0,
    lookAwayCount: 0,
    longPauseCount: 0,
    currentlyAway: false,
  });

  const activeRole = customRole.trim() || role;

  const stopMediaHardware = useCallback(() => {
    if (frameIntervalRef.current !== null) {
      window.clearInterval(frameIntervalRef.current);
      frameIntervalRef.current = null;
    }
    if (pauseIntervalRef.current !== null) {
      window.clearInterval(pauseIntervalRef.current);
      pauseIntervalRef.current = null;
    }
    if (audioContextRef.current) {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      try {
        mediaRecorderRef.current.stop();
      } catch {
        // ignore recorder stop errors
      }
    }
    mediaRecorderRef.current = null;
    recordedChunksRef.current = [];
    recordingMimeRef.current = "";
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }
    if (videoPreviewRef.current) {
      videoPreviewRef.current.srcObject = null;
    }
    setIsRecording(false);
  }, []);

  const revokeLocalRecordings = useCallback(() => {
    localBlobUrlsRef.current.forEach((url) => URL.revokeObjectURL(url));
    localBlobUrlsRef.current = [];
  }, []);

  useEffect(() => {
    return () => {
      stopMediaHardware();
      revokeLocalRecordings();
      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, [revokeLocalRecordings, stopMediaHardware]);

  useEffect(() => {
    let active = true;
    apiFetch<{ aiConfigured?: boolean }>("/api/v1/health")
      .then((res) => {
        if (active && typeof res.aiConfigured === "boolean") {
          setAiConfigured(res.aiConfigured);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (stage !== "active") return;
    const id = window.setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => window.clearInterval(id);
  }, [stage]);

  useEffect(() => {
    if (mode !== "video" || !videoAnalysisEnabled || modelsReady) return;
    let active = true;
    (async () => {
      if (!window.faceapi) return;
      try {
        const modelUrl = buildApiUrl("/static/models");
        await Promise.all([
          window.faceapi.nets.tinyFaceDetector.loadFromUri(modelUrl),
          window.faceapi.nets.faceLandmark68TinyNet.loadFromUri(modelUrl),
        ]);
        if (active) setModelsReady(true);
      } catch {
        // gracefully proceed without client framing cues
      }
    })();
    return () => {
      active = false;
    };
  }, [mode, videoAnalysisEnabled, modelsReady]);

  const speakPrompt = useCallback(
    (promptText: string) => {
      if (!voiceOutputEnabled || mode === "text" || !("speechSynthesis" in window)) return;
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(promptText);
      utterance.rate = 0.95;
      window.speechSynthesis.speak(utterance);
    },
    [mode, voiceOutputEnabled]
  );

  const fetchNextQuestion = useCallback(
    async (previousAnswer?: string) => {
      setLoadingQuestion(true);
      setMediaError("");
      try {
        const res = await apiFetch<{ response: string; question: string }>(
          "/api/v1/interviews/generate",
          {
            method: "POST",
            body: JSON.stringify({
              role: activeRole,
              difficulty,
              category,
              branch,
              usedQuestions: usedQuestionsRef.current,
              previousAnswer,
            }),
          }
        );
        const q = (res.question || res.response || "").trim();
        usedQuestionsRef.current = [...usedQuestionsRef.current, q];
        setCurrentQuestion(q);
        answerStartedAtRef.current = Date.now();
        speakPrompt(q);
      } catch (err) {
        notify(
          err instanceof ApiError ? err.message : "Could not fetch interview question.",
          "error"
        );
      } finally {
        setLoadingQuestion(false);
      }
    },
    [activeRole, branch, category, difficulty, notify, speakPrompt]
  );

  async function handleStartInterview() {
    usedQuestionsRef.current = [];
    setAnswers([]);
    setOverallFeedback("");
    setOverallScore(null);
    setSavedSessionId(null);
    setCurrentIndex(0);
    setElapsedSeconds(0);
    setTextAnswer("");
    setStage("active");
    await fetchNextQuestion();
  }

  function resetFrameStats() {
    timelineEventsRef.current = [];
    frameStatsRef.current = {
      totalSamples: 0,
      visibleFrames: 0,
      centeredFrames: 0,
      alignedFrames: 0,
      lookAwayCount: 0,
      longPauseCount: 0,
      currentlyAway: false,
    };
  }

  function pushTimelineEvent(kind: TimelineEvent["kind"], label: string) {
    const second = Math.max(0, Math.round((Date.now() - answerStartedAtRef.current) / 1000));
    const last = timelineEventsRef.current[timelineEventsRef.current.length - 1];
    if (last && last.kind === kind && second - last.second < 3) return;
    if (timelineEventsRef.current.length < 24) {
      timelineEventsRef.current.push({ second, label, kind });
    }
  }

  function collectPresentationMetrics(): PresentationMetrics {
    const stats = frameStatsRef.current;
    const base: PresentationMetrics = {
      videoAnalysisEnabled,
      longPauseCount: stats.longPauseCount,
      timelineEvents: [...timelineEventsRef.current],
    };
    if (!videoAnalysisEnabled || stats.totalSamples === 0) {
      return base;
    }
    const visPct = Math.round((stats.visibleFrames / stats.totalSamples) * 100);
    const framingPct =
      stats.visibleFrames > 0
        ? Math.round((stats.centeredFrames / stats.visibleFrames) * 100)
        : 0;
    const gazePct =
      stats.visibleFrames > 0
        ? Math.round((stats.alignedFrames / stats.visibleFrames) * 100)
        : 0;
    return {
      ...base,
      sampledFrames: stats.totalSamples,
      faceVisibilityPct: visPct,
      cameraFramingPct: framingPct,
      gazeAlignmentPct: gazePct,
      lookAwayCount: stats.lookAwayCount,
      videoAnalysisEnabled: true,
    };
  }

  async function startRecording() {
    setMediaError("");
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setMediaError(
        "Microphone/camera access requires HTTPS or localhost. Switch to Text mode or open over a secure origin."
      );
      return;
    }

    if (typeof MediaRecorder === "undefined") {
      setMediaError(
        "Audio/video recording is not supported in this browser. Switch to Text mode or use a modern browser."
      );
      return;
    }

    stopMediaHardware();

    try {
      const constraints: MediaStreamConstraints =
        mode === "video"
          ? {
              video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" },
              audio: { echoCancellation: true, noiseSuppression: true },
            }
          : { audio: { echoCancellation: true, noiseSuppression: true } };

      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      mediaStreamRef.current = stream;

      if (mode === "video" && videoPreviewRef.current) {
        videoPreviewRef.current.srcObject = stream;
        await videoPreviewRef.current.play();
      }

      const preferredMime = selectSupportedRecordingMime(mode);
      const recorderOptions: MediaRecorderOptions = {
        audioBitsPerSecond: 64000,
        ...(mode === "video" ? { videoBitsPerSecond: 500000 } : {}),
        ...(preferredMime ? { mimeType: preferredMime } : {}),
      };

      let recorder: MediaRecorder;
      try {
        recorder = new MediaRecorder(stream, recorderOptions);
      } catch {
        recorder = preferredMime
          ? new MediaRecorder(stream, { mimeType: preferredMime })
          : new MediaRecorder(stream);
      }

      recordingMimeRef.current = recorder.mimeType || preferredMime;
      recordedChunksRef.current = [];
      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) {
          if (!recordingMimeRef.current && ev.data.type) {
            recordingMimeRef.current = ev.data.type;
          }
          recordedChunksRef.current.push(ev.data);
        }
      };

      mediaRecorderRef.current = recorder;
      answerStartedAtRef.current = Date.now();
      resetFrameStats();
      recorder.start();
      setIsRecording(true);

      try {
        const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
        if (AudioCtx) {
          const ctx = new AudioCtx();
          audioContextRef.current = ctx;
          const src = ctx.createMediaStreamSource(stream);
          const analyser = ctx.createAnalyser();
          analyser.fftSize = 1024;
          src.connect(analyser);
          const samples = new Uint8Array(analyser.fftSize);
          let silentSince: number | null = null;
          let loggedPause = false;
          pauseIntervalRef.current = window.setInterval(() => {
            analyser.getByteTimeDomainData(samples);
            let sum = 0;
            for (let i = 0; i < samples.length; i++) {
              const v = (samples[i] - 128) / 128;
              sum += v * v;
            }
            const rms = Math.sqrt(sum / samples.length);
            if (rms < 0.015) {
              if (silentSince === null) silentSince = Date.now();
              else if (!loggedPause && Date.now() - silentSince > 3500) {
                loggedPause = true;
                frameStatsRef.current.longPauseCount += 1;
                pushTimelineEvent("pause", "Extended pause (>3.5s)");
              }
            } else {
              silentSince = null;
              loggedPause = false;
            }
          }, 400);
        }
      } catch {
        // continue without pause telemetry
      }

      if (mode === "video" && videoAnalysisEnabled && modelsReady && window.faceapi) {
        frameIntervalRef.current = window.setInterval(async () => {
          const videoEl = videoPreviewRef.current;
          if (!videoEl || videoEl.readyState < 2 || !window.faceapi) return;
          const stats = frameStatsRef.current;
          stats.totalSamples += 1;
          try {
            const det = await window.faceapi
              .detectSingleFace(videoEl, new window.faceapi.TinyFaceDetectorOptions())
              .withFaceLandmarks(true);
            if (!det) {
              if (!stats.currentlyAway) {
                stats.lookAwayCount += 1;
                stats.currentlyAway = true;
                pushTimelineEvent("face_lost", "Face outside camera frame");
              }
              return;
            }
            stats.visibleFrames += 1;
            const box = det.detection.box;
            const centerX = (box.x + box.width / 2) / (videoEl.videoWidth || 640);
            const centerY = (box.y + box.height / 2) / (videoEl.videoHeight || 480);
            if (centerX >= 0.28 && centerX <= 0.72 && centerY >= 0.2 && centerY <= 0.78) {
              stats.centeredFrames += 1;
            } else {
              pushTimelineEvent("off_center", "Off-center camera framing");
            }
            const leftEye = avgPoint(det.landmarks.getLeftEye());
            const rightEye = avgPoint(det.landmarks.getRightEye());
            const nose = avgPoint(det.landmarks.getNose());
            const eyeMidX = (leftEye.x + rightEye.x) / 2;
            const eyeSpan = Math.max(1, Math.abs(rightEye.x - leftEye.x));
            const yawRatio = Math.abs(nose.x - eyeMidX) / eyeSpan;
            if (yawRatio < 0.32) {
              stats.alignedFrames += 1;
              stats.currentlyAway = false;
            } else if (!stats.currentlyAway) {
              stats.lookAwayCount += 1;
              stats.currentlyAway = true;
              pushTimelineEvent("look_away", "Looked away from camera");
            }
          } catch {
            // ignore transient frame read errors
          }
        }, 700);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Permission denied.";
      setMediaError(`Could not access ${mode === "video" ? "camera/microphone" : "microphone"}: ${msg}`);
    }
  }

  async function finalizeInterview(allAnswers: InterviewAnswerRecord[]) {
    setStage("analyzing");
    try {
      const overallRes = await apiFetch<{
        feedback: string;
        summary?: {
          averageScore?: number;
          finalScore?: number;
        };
      }>("/api/v1/interviews/overall-feedback", {
        method: "POST",
        body: JSON.stringify({
          role: activeRole,
          category,
          mode,
          feedbacks: allAnswers,
        }),
      });

      const computedAvg =
        overallRes.summary?.averageScore ??
        (allAnswers.filter((a) => a.score !== null).length > 0
          ? Number(
              (
                allAnswers.reduce((acc, a) => acc + (a.score || 0), 0) /
                allAnswers.filter((a) => a.score !== null).length
              ).toFixed(1)
            )
          : null);

      setOverallFeedback(overallRes.feedback);
      setOverallScore(computedAvg);

      if (user) {
        try {
          const saved = await apiFetch<{ status: string; session: { id: string } }>(
            "/api/v1/interviews",
            {
              method: "POST",
              body: JSON.stringify({
                role: activeRole,
                category,
                branch,
                difficulty,
                mode,
                durationSeconds: elapsedSeconds,
                overallFeedback: overallRes.feedback,
                structuredSummary: overallRes.summary || null,
                answers: allAnswers,
              }),
            }
          );
          setSavedSessionId(saved.session.id);
          notify("Interview report saved to your account.", "success");
        } catch {
          notify("Report generated, but saving to history failed.", "error");
        }
      }
    } catch {
      notify("Generated per-question feedback, but executive summary failed.", "error");
    } finally {
      setStage("complete");
    }
  }

  async function recordAndAdvance(newRecord: InterviewAnswerRecord) {
    const updated = [...answers, newRecord];
    setAnswers(updated);
    setTextAnswer("");

    if (currentIndex + 1 >= questionCount) {
      await finalizeInterview(updated);
    } else {
      setCurrentIndex((prev) => prev + 1);
      await fetchNextQuestion(newRecord.transcript || newRecord.answer);
    }
  }

  async function handleSubmitText() {
    const trimmed = textAnswer.trim();
    if (!trimmed) {
      notify("Please write an answer before submitting.", "info");
      return;
    }
    setIsSubmittingAnswer(true);
    const durationSec = Math.max(1, Math.round((Date.now() - answerStartedAtRef.current) / 1000));
    try {
      const res = await apiFetch<{
        feedback: string;
        score: number;
        evaluation: AnswerEvaluation;
      }>("/api/v1/interviews/evaluate/text", {
        method: "POST",
        body: JSON.stringify({
          question: currentQuestion,
          answer: trimmed,
          role: activeRole,
          category,
          durationSeconds: durationSec,
        }),
      });
      await recordAndAdvance({
        questionIndex: currentIndex + 1,
        question: currentQuestion,
        answer: trimmed,
        transcript: trimmed,
        feedback: res.feedback,
        score: res.score ?? res.evaluation?.score ?? null,
        metrics: {
          rubric: res.evaluation?.rubric,
          speechMetrics: res.evaluation?.speechMetrics,
          strengths: res.evaluation?.strengths,
          improvements: res.evaluation?.improvements,
          summary: res.evaluation?.summary,
        },
      });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Evaluation failed.", "error");
    } finally {
      setIsSubmittingAnswer(false);
    }
  }

  async function handleStopAndSubmitMedia() {
    const recorder = mediaRecorderRef.current;
    if (!recorder) return;

    const durationSec = Math.max(1, Math.round((Date.now() - answerStartedAtRef.current) / 1000));
    const presentationMetrics = collectPresentationMetrics();

    const stoppedResult = await new Promise<{ blob: Blob; mimeType: string }>((resolve) => {
      const buildResult = () => {
        const chunks = recordedChunksRef.current;
        const detectedMime = (
          recorder.mimeType ||
          chunks.find((c) => c.type)?.type ||
          recordingMimeRef.current ||
          ""
        ).trim();
        const blob = new Blob(chunks, detectedMime ? { type: detectedMime } : undefined);
        resolve({ blob, mimeType: detectedMime });
      };
      recorder.onstop = buildResult;
      if (recorder.state !== "inactive") {
        recorder.stop();
      } else {
        buildResult();
      }
    });

    const stoppedBlob = stoppedResult.blob;
    const actualMime = stoppedResult.mimeType || stoppedBlob.type || "";
    stopMediaHardware();

    if (stoppedBlob.size < 500) {
      setMediaError("Recording was empty or too short. Please speak clearly for at least 2 seconds and record again.");
      return;
    }

    if (stoppedBlob.size > MAX_WHISPER_UPLOAD_BYTES) {
      setMediaError("Recording exceeds the 25 MB transcription limit. Please record a shorter answer.");
      return;
    }

    const resolvedExt = resolveExtensionForMime(actualMime);
    if (actualMime && !resolvedExt) {
      setMediaError(
        `Your browser recorded an unsupported format (${actualMime.split(";")[0]}). Please try Chrome, Edge, or Firefox, or switch to Text mode.`
      );
      return;
    }

    setIsSubmittingAnswer(true);
    try {
      const formData = new FormData();
      const fieldName = mode === "video" ? "video" : "audio";
      const uploadName = resolvedExt
        ? `answer_${currentIndex + 1}${resolvedExt}`
        : `answer_${currentIndex + 1}`;
      formData.append(fieldName, stoppedBlob, uploadName);
      formData.append("question", currentQuestion);
      formData.append("role", activeRole);
      formData.append("category", category);
      formData.append("duration_seconds", String(durationSec));
      if (mode === "video") {
        formData.append("presentation_metrics", JSON.stringify(presentationMetrics));
      }

      const endpoint =
        mode === "video"
          ? "/api/v1/interviews/evaluate/video"
          : "/api/v1/interviews/evaluate/audio";

      const res = await apiFetch<{
        feedback: string;
        transcript: string;
        score: number;
        evaluation: AnswerEvaluation;
      }>(endpoint, {
        method: "POST",
        body: formData,
      });

      const localUrl = URL.createObjectURL(stoppedBlob);
      localBlobUrlsRef.current.push(localUrl);

      await recordAndAdvance({
        questionIndex: currentIndex + 1,
        question: currentQuestion,
        answer: res.transcript,
        transcript: res.transcript,
        feedback: res.feedback,
        score: res.score ?? res.evaluation?.score ?? null,
        metrics: {
          rubric: res.evaluation?.rubric,
          speechMetrics: res.evaluation?.speechMetrics,
          presentationMetrics: {
            ...(res.evaluation?.presentationMetrics || {}),
            ...presentationMetrics,
          },
          strengths: res.evaluation?.strengths,
          improvements: res.evaluation?.improvements,
          presentationNotes: res.evaluation?.presentationNotes,
          summary: res.evaluation?.summary,
          localRecordingUrl: localUrl,
          localRecordingType: mode === "video" ? "video" : "audio",
        },
      });
    } catch (err) {
      setMediaError(
        err instanceof ApiError
          ? err.message
          : "Media transcription or evaluation failed. You can switch to Text mode if OPENAI_API_KEY is not configured."
      );
    } finally {
      setIsSubmittingAnswer(false);
    }
  }

  function handleRestart() {
    stopMediaHardware();
    revokeLocalRecordings();
    setStage("setup");
    setCurrentQuestion("");
    setAnswers([]);
    setOverallFeedback("");
    setOverallScore(null);
    setElapsedSeconds(0);
    setMediaError("");
  }

  function handleClearLocalRecording(qIndex: number) {
    setAnswers((prev) =>
      prev.map((ans) => {
        if (ans.questionIndex !== qIndex) return ans;
        if (ans.metrics.localRecordingUrl) {
          URL.revokeObjectURL(ans.metrics.localRecordingUrl);
        }
        return {
          ...ans,
          metrics: { ...ans.metrics, localRecordingUrl: undefined },
        };
      })
    );
    notify("Local recording deleted from browser memory.", "info");
  }

  function seekPlayback(qIndex: number, second: number) {
    const el = playbackRefs.current[qIndex];
    if (el) {
      el.currentTime = second;
      el.play().catch(() => {});
    }
  }

  const studioBody = (
    <div className="space-y-6 pp-fade-in">
      {stage === "setup" && (
        <div className="max-w-2xl mx-auto space-y-8">
          <div className="space-y-1.5">
            <h1 className="font-editorial text-3xl sm:text-4xl">Mock Interview Studio</h1>
            <p className="text-sm text-[var(--text-secondary)]">
              Choose your role, round type, and response format for a quiet, timed interview.
            </p>
          </div>

          <div className="pp-surface rounded-xl p-6 sm:p-8 space-y-6">
            <div>
              <label className="block text-sm font-medium mb-2">Response mode</label>
              <div className="grid grid-cols-3 gap-2.5">
                {(
                  [
                    { id: "text" as const, label: "Text", sub: "Written", icon: Type },
                    { id: "audio" as const, label: "Audio", sub: "Voice", icon: Mic },
                    { id: "video" as const, label: "Video", sub: "Camera", icon: Video },
                  ]
                ).map((item) => {
                  const Icon = item.icon;
                  const active = mode === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setMode(item.id)}
                      className={`text-left p-3.5 rounded-lg border transition-colors cursor-pointer ${
                        active
                          ? "bg-[var(--accent-primary-soft)] border-[var(--accent-primary)]"
                          : "bg-[var(--bg-canvas)] border-[var(--border-subtle)] hover:border-[var(--border-strong)]"
                      }`}
                    >
                      <Icon
                        className={`w-4 h-4 mb-1.5 ${
                          active ? "text-[var(--accent-primary)]" : "text-[var(--text-muted)]"
                        }`}
                      />
                      <div className="text-sm font-medium">{item.label}</div>
                      <div className="text-xs text-[var(--text-muted)]">{item.sub}</div>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="int-role" className="block text-sm font-medium mb-1.5">
                  Target role
                </label>
                <select
                  id="int-role"
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="pp-input"
                >
                  {ROLE_LIST.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="int-category" className="block text-sm font-medium mb-1.5">
                  Round type
                </label>
                <select
                  id="int-category"
                  value={category}
                  onChange={(e) => setCategory(e.target.value as InterviewCategory)}
                  className="pp-input"
                >
                  <option value="technical">Technical</option>
                  <option value="hr">HR</option>
                  <option value="behavioral">Behavioral (STAR)</option>
                  <option value="general">General</option>
                  <option value="stress_test">Stress Test</option>
                </select>
              </div>

              <div>
                <label htmlFor="int-diff" className="block text-sm font-medium mb-1.5">
                  Difficulty
                </label>
                <select
                  id="int-diff"
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value)}
                  className="pp-input"
                >
                  <option value="Easy">Easy</option>
                  <option value="Medium">Medium</option>
                  <option value="Hard">Hard</option>
                  <option value="any">Mixed</option>
                </select>
              </div>

              <div>
                <label htmlFor="int-count" className="block text-sm font-medium mb-1.5">
                  Questions
                </label>
                <select
                  id="int-count"
                  value={questionCount}
                  onChange={(e) => setQuestionCount(Number(e.target.value))}
                  className="pp-input"
                >
                  <option value={1}>1 question (quick)</option>
                  <option value={2}>2 questions</option>
                  <option value={3}>3 questions (standard)</option>
                  <option value={5}>5 questions (full)</option>
                </select>
              </div>

              <div>
                <label htmlFor="int-branch" className="block text-sm font-medium mb-1.5">
                  Engineering branch (optional)
                </label>
                <select
                  id="int-branch"
                  value={branch}
                  onChange={(e) => setBranch(e.target.value)}
                  className="pp-input"
                >
                  {BRANCH_LIST.map((b) => (
                    <option key={b || "any"} value={b}>
                      {b || "Any / General"}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="int-custom-role" className="block text-sm font-medium mb-1.5">
                  Custom role (optional)
                </label>
                <input
                  id="int-custom-role"
                  value={customRole}
                  onChange={(e) => setCustomRole(e.target.value)}
                  placeholder="e.g., Embedded Firmware Intern"
                  className="pp-input"
                />
              </div>
            </div>

            {mode !== "text" && aiConfigured === false && (
              <div className="p-3.5 rounded-lg bg-[var(--accent-amber-soft)] border border-[var(--accent-amber-border)] text-xs text-[var(--text-primary)] leading-relaxed">
                <strong>Speech transcription unavailable:</strong>{" "}
                <span className="text-[var(--text-secondary)]">
                  <code>OPENAI_API_KEY</code> is not configured on the backend server yet, so
                  Whisper audio/video transcription cannot run. Add <code>OPENAI_API_KEY</code> in{" "}
                  <code>.env</code> or switch to <strong>Text</strong> mode to practise immediately.
                </span>
              </div>
            )}

            {mode === "video" && (
              <label className="flex items-start gap-3 pt-2 border-t border-[var(--border-subtle)] text-xs cursor-pointer">
                <input
                  type="checkbox"
                  checked={videoAnalysisEnabled}
                  onChange={(e) => setVideoAnalysisEnabled(e.target.checked)}
                  className="mt-0.5"
                />
                <span className="text-[var(--text-secondary)] leading-relaxed">
                  <strong className="text-[var(--text-primary)]">Camera framing cues:</strong>{" "}
                  measure face visibility, centered framing, and looking-away count locally. No
                  emotion or personality claims.
                </span>
              </label>
            )}

            <div className="pt-3 border-t border-[var(--border-subtle)] flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs text-[var(--text-muted)]">
                {user
                  ? "Saved privately to your Progress history."
                  : "Guest mode — sign in to save reports."}
              </span>
              <button
                type="button"
                onClick={handleStartInterview}
                className="pp-btn-primary px-6 py-2.5"
              >
                <Play className="w-4 h-4" />
                Begin Interview
              </button>
            </div>
          </div>
        </div>
      )}

      {(stage === "active" || stage === "analyzing") && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-8 space-y-5">
            <div className="pp-surface rounded-xl p-4 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <span className="pp-badge pp-badge-accent">
                  Question {Math.min(currentIndex + 1, questionCount)} of {questionCount}
                </span>
                <span className="text-xs font-medium text-[var(--text-secondary)]">
                  {activeRole} • <span className="capitalize">{category.replace("_", " ")}</span>
                </span>
              </div>

              <div className="flex items-center gap-3">
                {mode !== "text" && (
                  <button
                    type="button"
                    onClick={() => setVoiceOutputEnabled((v) => !v)}
                    className="pp-btn-ghost text-xs py-1 px-2"
                    title="Toggle AI voice reading question"
                  >
                    {voiceOutputEnabled ? (
                      <Volume2 className="w-4 h-4" />
                    ) : (
                      <VolumeX className="w-4 h-4" />
                    )}
                  </button>
                )}
                <span className="inline-flex items-center gap-1.5 font-mono-num text-xs px-2.5 py-1 rounded-md bg-[var(--bg-subtle)] border border-[var(--border-subtle)]">
                  <Clock className="w-3.5 h-3.5 text-[var(--accent-primary)]" />
                  {formatTimer(elapsedSeconds)}
                </span>
                <button
                  type="button"
                  onClick={handleRestart}
                  className="pp-btn-ghost text-xs py-1 px-2"
                >
                  End
                </button>
              </div>
            </div>

            <div className="h-1.5 rounded-full bg-[var(--bg-muted)] overflow-hidden">
              <div
                className="h-full bg-[var(--accent-primary)] transition-all duration-300"
                style={{ width: `${(answers.length / questionCount) * 100}%` }}
              />
            </div>

            {stage === "analyzing" ? (
              <div className="pp-surface rounded-xl p-10 text-center space-y-3">
                <Loader2 className="w-7 h-7 animate-spin mx-auto text-[var(--accent-primary)]" />
                <div className="text-base font-semibold">Compiling your final interview report...</div>
                <p className="text-xs text-[var(--text-secondary)]">
                  Aggregating scores, consistent strengths, and next preparation steps.
                </p>
              </div>
            ) : (
              <>
                <div className="pp-surface rounded-xl p-6 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Interviewer Prompt
                    </span>
                    {mode !== "text" && currentQuestion && (
                      <button
                        type="button"
                        onClick={() => speakPrompt(currentQuestion)}
                        className="pp-btn-ghost text-xs py-1 px-2"
                      >
                        <Volume2 className="w-3.5 h-3.5" />
                        Replay
                      </button>
                    )}
                  </div>
                  {loadingQuestion ? (
                    <div className="space-y-2 py-2">
                      <div className="pp-skeleton h-5 w-full" />
                      <div className="pp-skeleton h-5 w-3/4" />
                    </div>
                  ) : (
                    <p className="text-base sm:text-lg font-medium leading-relaxed">
                      {currentQuestion}
                    </p>
                  )}
                </div>

                {mediaError && (
                  <div
                    role="alert"
                    className="p-4 rounded-xl text-sm bg-[var(--status-danger-soft)] text-[var(--status-danger)] border border-[var(--status-danger)]/30 flex flex-wrap items-center justify-between gap-3"
                  >
                    <span>{mediaError}</span>
                    {mode !== "text" && (
                      <button
                        type="button"
                        onClick={() => {
                          stopMediaHardware();
                          setMode("text");
                          setMediaError("");
                        }}
                        className="pp-btn-secondary text-xs py-1.5 px-3"
                      >
                        Switch to Text Mode
                      </button>
                    )}
                  </div>
                )}

                {mode === "text" && (
                  <div className="pp-surface rounded-xl p-5 space-y-4">
                    <div className="flex items-center justify-between text-xs text-[var(--text-muted)]">
                      <label htmlFor="text-ans-box" className="font-medium text-[var(--text-primary)]">
                        Your Answer
                      </label>
                      <span className="font-mono-num">
                        {textAnswer.trim() ? textAnswer.trim().split(/\s+/).length : 0} words •
                        Ctrl+Enter to submit
                      </span>
                    </div>
                    <textarea
                      id="text-ans-box"
                      rows={7}
                      disabled={loadingQuestion || isSubmittingAnswer}
                      value={textAnswer}
                      onChange={(e) => setTextAnswer(e.target.value)}
                      onKeyDown={(e) => {
                        if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
                          e.preventDefault();
                          handleSubmitText();
                        }
                      }}
                      placeholder="Structure your answer clearly: state the core principle, walk through your reasoning or example, and explain trade-offs..."
                      className="pp-input leading-relaxed"
                    />
                    <div className="flex justify-end">
                      <button
                        type="button"
                        disabled={loadingQuestion || isSubmittingAnswer || !textAnswer.trim()}
                        onClick={handleSubmitText}
                        className="pp-btn-primary"
                      >
                        {isSubmittingAnswer ? (
                          <>
                            <Loader2 className="w-4 h-4 animate-spin" />
                            Evaluating Answer...
                          </>
                        ) : (
                          <>
                            <Send className="w-4 h-4" />
                            Submit Answer
                          </>
                        )}
                      </button>
                    </div>
                  </div>
                )}

                {mode === "audio" && (
                  <div className="pp-surface rounded-xl p-6 text-center space-y-5">
                    <div
                      className={`w-16 h-16 mx-auto rounded-2xl flex items-center justify-center border ${
                        isRecording
                          ? "bg-[var(--status-danger-soft)] border-[var(--status-danger)] text-[var(--status-danger)]"
                          : "bg-[var(--accent-primary-soft)] border-[var(--accent-primary-border)] text-[var(--accent-primary)]"
                      }`}
                    >
                      {isRecording ? <Mic className="w-7 h-7 animate-pulse" /> : <MicOff className="w-7 h-7" />}
                    </div>
                    <div>
                      <div className="text-sm font-semibold">
                        {isSubmittingAnswer
                          ? "Transcribing with Whisper & evaluating..."
                          : isRecording
                            ? "Recording your spoken response"
                            : "Ready to record your answer"}
                      </div>
                      <p className="text-xs text-[var(--text-secondary)] mt-1">
                        Click Start Recording when ready, speak naturally, then click Stop & Submit
                        Answer.
                      </p>
                    </div>
                    <div className="flex justify-center gap-3">
                      {!isRecording ? (
                        <button
                          type="button"
                          disabled={loadingQuestion || isSubmittingAnswer}
                          onClick={startRecording}
                          className="pp-btn-primary px-6"
                        >
                          <Mic className="w-4 h-4" />
                          Start Recording
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={handleStopAndSubmitMedia}
                          className="pp-btn-danger px-6"
                        >
                          <Square className="w-4 h-4" />
                          Stop & Submit Answer
                        </button>
                      )}
                    </div>
                  </div>
                )}

                {mode !== "text" && aiConfigured === false && (
                  <div className="p-3.5 rounded-lg bg-[var(--accent-amber-soft)] border border-[var(--accent-amber-border)] text-xs text-[var(--text-primary)] leading-relaxed">
                    <strong>Speech transcription unavailable:</strong>{" "}
                    <span className="text-[var(--text-secondary)]">
                      <code>OPENAI_API_KEY</code> is not configured on the backend server yet, so
                      Whisper audio/video transcription cannot run. Switch to <strong>Text</strong>{" "}
                      mode or add <code>OPENAI_API_KEY</code> in <code>.env</code>.
                    </span>
                  </div>
                )}

                {mode === "video" && (
                  <div className="pp-surface rounded-xl p-5 space-y-4">
                    <div className="relative aspect-video rounded-lg overflow-hidden bg-[#0b0f13] flex items-center justify-center border border-[var(--border-subtle)]">
                      <video
                        ref={videoPreviewRef}
                        autoPlay
                        muted
                        playsInline
                        className={`w-full h-full object-cover ${isRecording ? "" : "hidden"}`}
                      />
                      {!isRecording && (
                        <div className="text-center text-[#9ca3af] space-y-2 p-6">
                          {videoAnalysisEnabled ? (
                            <Camera className="w-8 h-8 mx-auto opacity-75" />
                          ) : (
                            <CameraOff className="w-8 h-8 mx-auto opacity-75" />
                          )}
                          <div className="text-xs">
                            Camera activates only while recording your answer
                          </div>
                        </div>
                      )}
                      {isRecording && (
                        <div className="absolute top-3 left-3 flex items-center gap-2 px-2.5 py-1 rounded-md bg-black/70 text-white text-xs font-mono-num">
                          <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
                          REC
                          {videoAnalysisEnabled && modelsReady && (
                            <span className="text-[#5eead4] ml-1">• Framing Active</span>
                          )}
                        </div>
                      )}
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <span className="text-xs text-[var(--text-secondary)]">
                        {isSubmittingAnswer
                          ? "Transcribing video & evaluating..."
                          : isRecording
                            ? "Look toward the camera lens and click Stop & Submit when finished."
                            : "Start recording to capture your answer."}
                      </span>
                      {!isRecording ? (
                        <button
                          type="button"
                          disabled={loadingQuestion || isSubmittingAnswer}
                          onClick={startRecording}
                          className="pp-btn-primary"
                        >
                          <Video className="w-4 h-4" />
                          Start Video Answer
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={handleStopAndSubmitMedia}
                          className="pp-btn-danger"
                        >
                          <Square className="w-4 h-4" />
                          Stop & Submit Answer
                        </button>
                      )}
                    </div>
                  </div>
                )}
              </>
            )}
          </div>

          <aside className="lg:col-span-4 pp-surface rounded-xl p-5 flex flex-col max-h-[75vh]">
            <div className="pb-3 border-b border-[var(--border-subtle)] flex items-center justify-between">
              <h3 className="text-sm font-semibold">Live Question Feedback</h3>
              <span className="text-xs font-mono-num text-[var(--text-muted)]">
                {answers.length}/{questionCount}
              </span>
            </div>
            <div className="flex-1 overflow-y-auto pt-4 space-y-3">
              {answers.length === 0 ? (
                <p className="text-xs text-[var(--text-muted)] leading-relaxed">
                  Structured rubric scores, speech pace metrics, and actionable feedback will appear
                  here after each submitted answer.
                </p>
              ) : (
                answers.map((ans) => (
                  <div
                    key={ans.questionIndex}
                    className="p-3.5 rounded-lg bg-[var(--bg-subtle)] border border-[var(--border-subtle)] space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold">Q{ans.questionIndex}</span>
                      {ans.score !== null && (
                        <span className="pp-badge pp-badge-accent font-mono-num">
                          {ans.score}/10
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                      {ans.metrics.summary || ans.feedback.slice(0, 180)}
                    </p>
                    {ans.metrics.speechMetrics && (
                      <div className="flex flex-wrap gap-1.5 text-[11px] font-mono-num text-[var(--text-muted)]">
                        <span>{ans.metrics.speechMetrics.wordCount} words</span>
                        {ans.metrics.speechMetrics.wordsPerMinute && (
                          <span>• {ans.metrics.speechMetrics.wordsPerMinute} WPM</span>
                        )}
                        <span>• {ans.metrics.speechMetrics.fillerCount} fillers</span>
                      </div>
                    )}
                    {ans.metrics.presentationMetrics?.faceVisibilityPct !== undefined && (
                      <div className="text-[11px] font-mono-num text-[var(--text-muted)]">
                        Face visible {ans.metrics.presentationMetrics.faceVisibilityPct}% • Framing{" "}
                        {ans.metrics.presentationMetrics.cameraFramingPct}%
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </aside>
        </div>
      )}

      {stage === "complete" && (
        <div className="space-y-6">
          <div className="pp-surface rounded-xl p-6 flex flex-wrap items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--status-success)]">
                <CheckCircle2 className="w-4 h-4" />
                Interview Round Complete
              </div>
              <h2 className="text-2xl font-bold">
                {activeRole} — {overallScore !== null ? `${overallScore}/10` : "Evaluated"}
              </h2>
              <p className="text-xs text-[var(--text-secondary)]">
                {answers.length} question(s) • {mode.toUpperCase()} mode •{" "}
                {formatTimer(elapsedSeconds)} total time
              </p>
            </div>

            <div className="flex flex-wrap gap-2.5">
              <button
                type="button"
                onClick={() =>
                  exportInterviewReportPdf({
                    role: activeRole,
                    category,
                    mode,
                    difficulty,
                    candidateName: user?.fullName,
                    overallFeedback,
                    averageScore: overallScore,
                    answers,
                  })
                }
                className="pp-btn-primary"
              >
                <Download className="w-4 h-4" />
                Export PDF Report
              </button>
              {savedSessionId && (
                <Link to={`/app/reports?session=${savedSessionId}`} className="pp-btn-secondary">
                  View in Reports
                </Link>
              )}
              <button type="button" onClick={handleRestart} className="pp-btn-secondary">
                <RotateCcw className="w-4 h-4" />
                New Interview
              </button>
            </div>
          </div>

          {overallFeedback && (
            <div className="pp-surface rounded-xl p-6 space-y-2">
              <h3 className="text-base font-semibold">Executive Assessment</h3>
              <div className="text-sm text-[var(--text-secondary)] whitespace-pre-wrap leading-relaxed">
                {overallFeedback}
              </div>
            </div>
          )}

          <div className="space-y-4">
            {answers.map((ans) => (
              <div key={ans.questionIndex} className="pp-surface rounded-xl p-6 space-y-4">
                <div className="flex items-start justify-between gap-4">
                  <h4 className="text-base font-semibold">
                    Q{ans.questionIndex}. {ans.question}
                  </h4>
                  {ans.score !== null && (
                    <span className="pp-badge pp-badge-accent font-mono-num shrink-0">
                      {ans.score}/10
                    </span>
                  )}
                </div>

                {ans.metrics.rubric && Object.keys(ans.metrics.rubric).length > 0 && (
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    {Object.entries(ans.metrics.rubric).map(([label, val]) => (
                      <div
                        key={label}
                        className="p-3 rounded-lg bg-[var(--bg-subtle)] border border-[var(--border-subtle)]"
                      >
                        <div className="text-[11px] text-[var(--text-muted)] truncate">{label}</div>
                        <div className="font-mono-num text-sm font-bold mt-0.5">{val}/10</div>
                      </div>
                    ))}
                  </div>
                )}

                <div className="p-3.5 rounded-lg bg-[var(--bg-subtle)] text-xs text-[var(--text-secondary)] leading-relaxed">
                  <span className="font-semibold text-[var(--text-primary)] block mb-1">
                    Your Answer
                  </span>
                  {ans.transcript || ans.answer}
                </div>

                {ans.metrics.localRecordingUrl && (
                  <div className="p-4 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold">
                        Local Recording Replay &amp; Timeline (kept in browser only)
                      </span>
                      <button
                        type="button"
                        onClick={() => handleClearLocalRecording(ans.questionIndex)}
                        className="pp-btn-ghost text-xs py-1 px-2 text-[var(--status-danger)]"
                      >
                        Delete Recording
                      </button>
                    </div>
                    {ans.metrics.localRecordingType === "video" ? (
                      <video
                        ref={(el) => {
                          playbackRefs.current[ans.questionIndex] = el;
                        }}
                        src={ans.metrics.localRecordingUrl}
                        controls
                        className="w-full max-h-64 rounded-lg bg-black"
                      />
                    ) : (
                      <audio
                        ref={(el) => {
                          playbackRefs.current[ans.questionIndex] = el;
                        }}
                        src={ans.metrics.localRecordingUrl}
                        controls
                        className="w-full"
                      />
                    )}
                    {ans.metrics.presentationMetrics?.timelineEvents &&
                      ans.metrics.presentationMetrics.timelineEvents.length > 0 && (
                        <div className="flex flex-wrap gap-1.5 pt-1">
                          {ans.metrics.presentationMetrics.timelineEvents.map((ev, i) => (
                            <button
                              key={`${ev.second}-${i}`}
                              type="button"
                              onClick={() => seekPlayback(ans.questionIndex, ev.second)}
                              className="pp-badge text-[11px] font-mono-num hover:border-[var(--accent-primary)] cursor-pointer"
                            >
                              {formatTimer(ev.second)} • {ev.label}
                            </button>
                          ))}
                        </div>
                      )}
                  </div>
                )}

                <div className="text-xs text-[var(--text-secondary)] whitespace-pre-wrap leading-relaxed">
                  {ans.feedback}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );

  if (!guestMode) {
    return studioBody;
  }

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      <header className="sticky top-0 z-40 h-16 border-b border-[var(--border-subtle)] bg-[var(--bg-canvas)]/92 backdrop-blur-md">
        <div className="max-w-6xl mx-auto h-full px-4 sm:px-6 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5 whitespace-nowrap shrink-0">
            <BrandMark size={26} />
            <span className="font-semibold text-[15px] tracking-tight">PrepPilot</span>
          </Link>
          <div className="flex items-center gap-2.5">
            {user ? (
              <Link to="/app" className="pp-btn-primary text-xs sm:text-sm py-2 px-3.5">
                Dashboard
              </Link>
            ) : (
              <>
                <Link to="/login" className="pp-btn-ghost text-xs sm:text-sm">
                  Log in
                </Link>
                <Link to="/register" className="pp-btn-primary text-xs sm:text-sm py-2 px-3.5">
                  Save Progress
                </Link>
              </>
            )}
          </div>
        </div>
      </header>
      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8 sm:py-10">{studioBody}</main>
    </div>
  );
}
