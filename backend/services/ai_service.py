import json
import os
import random
import re
from flask import current_app
from openai import BadRequestError, OpenAI
from backend.services.media_service import (
    MAX_TRANSCRIPTION_BYTES,
    MIN_TRANSCRIPTION_BYTES,
    SUPPORTED_FORMATS_LABEL,
    detect_media_format,
)

_client_cache: dict[str, OpenAI] = {}

FILLER_PATTERN = re.compile(
    r"\b(um+|uh+|like|you know|actually|basically|literally|sort of|kind of|i mean)\b",
    re.IGNORECASE,
)

FALLBACK_QUESTION_BANK = {
    "technical": {
        "Software Developer": [
            "Walk through how you would diagnose and optimize an API endpoint whose response time degraded from 120ms to 3 seconds under load.",
            "Explain the trade-offs between a relational database and a document store when designing a college placement portal.",
            "How do hash tables achieve average O(1) lookup, and what happens when collisions increase significantly?",
            "Describe how you structure unit and integration tests for a REST API so regressions are caught early.",
            "What happens step by step when a browser makes an HTTPS request to a web application?",
        ],
        "Frontend Developer": [
            "How would you identify and fix unnecessary re-renders in a complex React dashboard with live filtering?",
            "Explain the browser critical rendering path and three concrete techniques to reduce Largest Contentful Paint.",
            "How do you design accessible keyboard navigation and focus management for modals and dropdown menus?",
            "Compare client-side caching strategies for paginated tables versus real-time status indicators.",
        ],
        "Backend Developer": [
            "How do database indexes speed up queries, and when can adding an index hurt write performance?",
            "Explain idempotency in REST APIs and how you would protect a submission endpoint against duplicate requests.",
            "How do you design authentication and authorization so one user can never access another user's private records?",
            "What causes deadlocks in relational databases, and how can application code prevent or recover from them?",
        ],
        "Data Analyst": [
            "How do you investigate missing values and outliers before building a stakeholder dashboard?",
            "Write or describe a SQL query strategy to find the top 3 performing departments per quarter without losing ties.",
            "How would you explain a statistically insignificant A/B test result to a product manager who wants to ship immediately?",
        ],
        "Mechanical Engineering": [
            "Explain the difference between stress concentration and fatigue failure, and how design geometry reduces both.",
            "How does the second law of thermodynamics constrain the maximum efficiency of a heat engine?",
            "Compare finite element analysis assumptions against physical prototype testing for a load-bearing bracket.",
        ],
        "Electronics and Communication": [
            "Explain the Nyquist sampling theorem and what aliasing looks like when a signal is under-sampled.",
            "How do setup time and hold time violations occur in synchronous digital circuits, and how do you resolve them?",
            "Compare SPI, I2C, and UART when interfacing multiple sensors with a microcontroller.",
        ],
        "Electrical Engineering": [
            "Explain power factor in AC circuits and why industrial facilities install capacitor banks to correct it.",
            "Compare synchronous and induction motors in terms of starting torque, speed regulation, and typical applications.",
        ],
        "Civil Engineering": [
            "Explain the role of water-cement ratio in concrete strength and durability.",
            "How do dead loads, live loads, and seismic loads combine during structural frame design?",
        ],
    },
    "hr": [
        "Tell me about a time you took ownership of a project milestone when your team fell behind schedule.",
        "Describe a technical disagreement you had with a teammate. How did you reach a decision?",
        "What is a specific technical weakness you identified over the past year, and what concrete steps are you taking to close it?",
        "Why are you targeting this role right now, and how do your academic projects prepare you for it?",
        "Tell me about a failure or bug that went wrong in a project or competition. What did you learn from it?",
    ],
    "behavioral": [
        "Describe a situation where you had to learn an unfamiliar technology under a tight deadline. Walk me through your approach.",
        "Tell me about a time you received critical feedback on your work. How did you respond and what changed afterward?",
        "Share an example of when you simplified a complicated process or explanation for someone outside your specialty.",
        "Describe a moment where you had to balance academic deadlines with a team deliverable. How did you prioritize?",
    ],
    "stress_test": [
        "You claimed your project architecture is scalable, yet it relies on a single synchronous API worker. What breaks first at 1,000 concurrent users and how would you redesign it on the spot?",
        "Suppose your preferred framework or third-party AI API goes down ten minutes before a campus placement demo. What exact fallback behavior should the user experience?",
        "If I remove your favorite library or ORM from the stack, how would you implement safe parameterized queries and input validation from scratch?",
    ],
}


def get_openai_client() -> OpenAI | None:
    api_key = current_app.config.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY", "")
    api_key = api_key.strip()
    if not api_key:
        return None
    if api_key not in _client_cache:
        timeout = current_app.config.get("OPENAI_TIMEOUT_SECONDS", 45.0)
        _client_cache[api_key] = OpenAI(api_key=api_key, timeout=timeout, max_retries=2)
    return _client_cache[api_key]


def analyze_speech_metrics(transcript: str, duration_seconds: float | None = None) -> dict:
    clean_text = (transcript or "").strip()
    words = re.findall(r"\b[\w'-]+\b", clean_text)
    word_count = len(words)
    filler_matches = FILLER_PATTERN.findall(clean_text)
    filler_counts: dict[str, int] = {}
    for match in filler_matches:
        key = match.lower()
        filler_counts[key] = filler_counts.get(key, 0) + 1

    wpm = None
    pace_label = "Not measured"
    if duration_seconds and duration_seconds >= 3 and word_count > 0:
        wpm = round((word_count / duration_seconds) * 60)
        if wpm < 105:
            pace_label = "Measured / slow"
        elif wpm <= 165:
            pace_label = "Balanced conversational pace"
        else:
            pace_label = "Fast pace"

    filler_rate = round((len(filler_matches) / word_count) * 100, 1) if word_count > 0 else 0.0

    lowered = [w.lower() for w in words]
    bigram_counts: dict[str, int] = {}
    for idx in range(len(lowered) - 1):
        bg = f"{lowered[idx]} {lowered[idx + 1]}"
        if len(lowered[idx]) > 2 and len(lowered[idx + 1]) > 2:
            bigram_counts[bg] = bigram_counts.get(bg, 0) + 1
    repeated_phrases = [bg for bg, cnt in bigram_counts.items() if cnt >= 3][:4]

    return {
        "wordCount": word_count,
        "fillerCount": len(filler_matches),
        "fillerRatePct": filler_rate,
        "fillerBreakdown": filler_counts,
        "repeatedPhrases": repeated_phrases,
        "durationSeconds": round(duration_seconds, 1) if duration_seconds else None,
        "wordsPerMinute": wpm,
        "paceAssessment": pace_label,
    }


def _select_fallback_question(role: str, category: str, branch: str | None, used_questions: list[str]) -> str:
    used_lower = {q.strip().lower() for q in used_questions if isinstance(q, str)}
    cat = (category or "technical").lower()

    pool: list[str] = []
    if cat in ("hr", "behavioral", "stress_test"):
        pool = list(FALLBACK_QUESTION_BANK[cat])
    else:
        tech_bank = FALLBACK_QUESTION_BANK["technical"]
        if branch and branch in tech_bank:
            pool.extend(tech_bank[branch])
        if role in tech_bank:
            pool.extend(tech_bank[role])
        if not pool:
            pool.extend(tech_bank["Software Developer"])
            pool.extend(FALLBACK_QUESTION_BANK["behavioral"])

    unused = [q for q in pool if q.lower() not in used_lower]
    candidates = unused or pool
    return random.choice(candidates)


def generate_interview_question(
    role: str,
    difficulty: str = "Medium",
    category: str = "technical",
    branch: str | None = None,
    used_questions: list[str] | None = None,
    previous_answer: str | None = None,
) -> tuple[str, bool]:
    used_list = used_questions or []
    client = get_openai_client()
    if client is None:
        return _select_fallback_question(role, category, branch, used_list), False

    diff_guidelines = {
        "Easy": "Focus on core fundamentals, clear definitions, and fresher-level problem solving.",
        "Medium": "Focus on practical application, trade-offs, debugging, and internship or placement-level depth.",
        "Hard": "Focus on edge cases, architecture, scalability, optimization, and rigorous trade-off justification.",
        "any": "Choose a balanced campus-placement to early-career interview question.",
    }
    category_guidelines = {
        "technical": "Ask a concrete technical question evaluating conceptual accuracy, engineering trade-offs, or problem-solving.",
        "hr": "Ask a realistic HR question about teamwork, ownership, strengths/weaknesses, conflict resolution, or career motivation.",
        "behavioral": "Ask a STAR-format behavioral question grounded in real project, team, or academic experiences.",
        "general": "Ask a balanced role-specific interview question mixing practical problem solving and communication.",
        "stress_test": "Ask a rigorous, respectful pressure-test question that probes assumptions, edge cases, or failure modes without being rude.",
    }

    used_context = " | ".join(used_list[-8:]) if used_list else "None"
    branch_line = f"Engineering Branch / Specialization: {branch}\n" if branch else ""
    follow_up_line = (
        f"Candidate's previous answer (ask a relevant follow-up if natural, otherwise shift to a fresh topic): {previous_answer[:400]}\n"
        if previous_answer
        else ""
    )

    prompt = (
        f"Act as an experienced interviewer hiring for a {role} role.\n"
        f"{branch_line}"
        f"Interview Category: {category} ({category_guidelines.get(category, category_guidelines['technical'])})\n"
        f"Difficulty: {difficulty} ({diff_guidelines.get(difficulty, diff_guidelines['any'])})\n"
        f"{follow_up_line}"
        f"Already asked questions (do NOT repeat topic or wording): [{used_context}]\n\n"
        "Generate ONE concise, realistic spoken-style interview question. "
        "Return ONLY the question text with no numbering, no quotes, and no markdown."
    )

    try:
        model = current_app.config.get("OPENAI_MODEL_FAST", "gpt-4o-mini")
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.85,
            max_tokens=110,
        )
        raw = (response.choices[0].message.content or "").strip()
        question = re.sub(r'^[\d.\-\s"\'*#]+', "", raw).strip().strip('"\'')
        if question:
            return question, True
    except Exception:
        pass

    return _select_fallback_question(role, category, branch, used_list), False


def transcribe_media_file(
    file_path: str,
    filename: str | None = None,
    content_type: str | None = None,
) -> tuple[str | None, str | None]:
    if not file_path or not os.path.exists(file_path):
        return None, "Audio recording file was not found on the server."

    file_size = os.path.getsize(file_path)
    if file_size == 0:
        return None, "Audio recording is empty. Please speak into your microphone and record again."
    if file_size < MIN_TRANSCRIPTION_BYTES:
        return None, "Audio recording is too short or incomplete to transcribe. Please record for at least 1-2 seconds."
    if file_size > MAX_TRANSCRIPTION_BYTES:
        return None, "Recording exceeds the 25 MB transcription limit. Please record a shorter answer."

    with open(file_path, "rb") as probe_fh:
        header = probe_fh.read(64)

    declared_ext = os.path.splitext(filename or file_path)[1].lower()
    detected = detect_media_format(header, declared_ext=declared_ext, declared_mime=content_type or "")
    if detected is None:
        return (
            None,
            f"Unsupported or invalid audio file format. Supported formats: {SUPPORTED_FORMATS_LABEL}.",
        )

    resolved_ext, resolved_mime = detected
    upload_filename = f"recording{resolved_ext}"

    client = get_openai_client()
    if client is None:
        return None, "OpenAI API key is not configured on the server. Set OPENAI_API_KEY in .env to enable Whisper speech-to-text."

    try:
        with open(file_path, "rb") as audio_fh:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=(upload_filename, audio_fh, resolved_mime),
                response_format="text",
                language="en",
            )
        return str(transcript).strip(), None
    except BadRequestError:
        return (
            None,
            "Audio recording could not be transcribed because the media stream was invalid or unreadable. Please record again and speak clearly for at least 2 seconds.",
        )
    except Exception:
        return (
            None,
            "Audio transcription service is temporarily unavailable. Please try again or switch to Text mode.",
        )


def _format_evaluation_text(evaluation: dict, mode: str) -> str:
    rubric = evaluation.get("rubric", {})
    strengths = evaluation.get("strengths", [])
    improvements = evaluation.get("improvements", [])
    summary = evaluation.get("summary", "")
    score = evaluation.get("score", 5)

    lines = ["Strengths:"]
    for item in strengths or ["Attempted to address the question."]:
        lines.append(f"- {item}")

    lines.append("")
    lines.append("Areas for Improvement:")
    for item in improvements or ["Add more concrete examples and structure your response clearly."]:
        lines.append(f"- {item}")

    if rubric:
        lines.append("")
        lines.append("Rubric Breakdown:")
        for label, val in rubric.items():
            lines.append(f"- {label}: {val}/10")

    if mode in ("audio", "video") and evaluation.get("presentationNotes"):
        lines.append("")
        lines.append("Delivery & Presentation Notes:")
        for note in evaluation["presentationNotes"]:
            lines.append(f"- {note}")

    lines.append("")
    lines.append("Quality Assessment:")
    lines.append(summary or "Evaluated against structured interview criteria.")
    lines.append("")
    lines.append(f"Final Score: {score}/10")
    return "\n".join(lines)


def _deterministic_fallback_evaluation(
    question: str,
    answer: str,
    mode: str,
    speech_metrics: dict,
    presentation_metrics: dict | None = None,
    category: str = "technical",
) -> dict:
    word_count = speech_metrics.get("wordCount", 0)
    filler_count = speech_metrics.get("fillerCount", 0)

    if word_count < 8:
        score = 3
        relevance, depth, clarity = 3, 2, 4
        strengths = ["Provided an initial response to the prompt."]
        improvements = [
            "Expand your answer beyond a single phrase with concrete reasoning.",
            "Use a clear structure: context, approach, trade-offs, and outcome.",
        ]
        summary = "Response is too brief to demonstrate solid understanding. Add specific technical or experiential detail."
    elif word_count < 35:
        score = 6
        relevance, depth, clarity = 6, 5, 6
        strengths = ["Directly addressed the question concisely."]
        improvements = [
            "Include a specific example, edge case, or metric to deepen the explanation.",
            "Explain why you chose your approach over alternatives.",
        ]
        summary = "Reasonable foundational response with room for deeper examples and clearer step-by-step reasoning."
    else:
        score = 7
        relevance, depth, clarity = 7, 7, 7
        strengths = [
            "Provided a substantive response with sufficient detail to evaluate.",
            "Maintained readable structure throughout the explanation.",
        ]
        improvements = [
            "Highlight measurable outcomes or complexity trade-offs explicitly.",
            "Tighten filler phrases to make key points stand out faster.",
        ]
        summary = "Solid baseline answer evaluated with deterministic checks (configure OPENAI_API_KEY for full AI coaching)."

    presentation_notes: list[str] = []
    if mode in ("audio", "video"):
        if speech_metrics.get("wordsPerMinute"):
            presentation_notes.append(
                f"Speaking pace: {speech_metrics['wordsPerMinute']} WPM ({speech_metrics['paceAssessment']})."
            )
        presentation_notes.append(
            f"Filler words detected: {filler_count} across {word_count} words ({speech_metrics.get('fillerRatePct', 0)}%)."
        )
    if mode == "video" and presentation_metrics:
        vis = presentation_metrics.get("faceVisibilityPct")
        gaze = presentation_metrics.get("gazeAlignmentPct")
        framing = presentation_metrics.get("cameraFramingPct")
        if vis is not None:
            presentation_notes.append(f"Face visibility in frame: {vis}% of sampled frames.")
        if gaze is not None:
            presentation_notes.append(f"Camera-facing alignment estimate: {gaze}% of visible frames.")
        if framing is not None:
            presentation_notes.append(f"Centered camera framing: {framing}% of visible frames.")

    rubric_map = {
        "Relevance & Accuracy": relevance,
        "Technical Depth": depth,
        "Structure & Clarity": clarity,
        "Communication": max(3, min(9, 8 - min(3, filler_count // 3))),
    }
    if category == "stress_test":
        rubric_map["Clarity Under Pressure"] = max(3, min(9, clarity))

    evaluation = {
        "score": score,
        "rubric": rubric_map,
        "strengths": strengths,
        "improvements": improvements,
        "presentationNotes": presentation_notes,
        "summary": summary,
        "aiGenerated": False,
        "speechMetrics": speech_metrics,
        "presentationMetrics": presentation_metrics or {},
    }
    evaluation["formattedText"] = _format_evaluation_text(evaluation, mode)
    return evaluation


def evaluate_interview_answer(
    question: str,
    answer: str,
    mode: str = "text",
    role: str = "Software Developer",
    category: str = "technical",
    duration_seconds: float | None = None,
    presentation_metrics: dict | None = None,
    non_verbal_legacy: str = "",
) -> dict:
    speech_metrics = analyze_speech_metrics(answer, duration_seconds)
    client = get_openai_client()
    if client is None:
        return _deterministic_fallback_evaluation(
            question, answer, mode, speech_metrics, presentation_metrics, category
        )

    presentation_context = ""
    if mode in ("audio", "video"):
        presentation_context += (
            f"Measured Speech Metrics: {json.dumps(speech_metrics)}\n"
        )
    if mode == "video":
        if presentation_metrics:
            presentation_context += (
                f"Measured Video Framing Metrics (observable geometry only, NOT emotion detection): "
                f"{json.dumps(presentation_metrics)}\n"
            )
        elif non_verbal_legacy:
            presentation_context += f"Client Presentation Summary: {non_verbal_legacy}\n"

    system_msg = (
        "You are an objective, constructive technical and career interview evaluator for college students and early-career engineers. "
        "CRITICAL ETHICAL RULE: Never claim to detect internal emotions, honesty, intelligence, personality, or true confidence from facial data. "
        "Only reference observable speech metrics (pace, filler words, clarity) and measurable framing cues (face visibility, camera framing, looking away). "
        "Return strict valid JSON matching the requested schema."
    )

    user_msg = (
        f"Role: {role}\n"
        f"Category: {category}\n"
        f"Mode: {mode}\n"
        f"Question: {question}\n"
        f"Candidate Answer: {answer}\n"
        f"{presentation_context}\n"
        "Evaluate fairly using a 0-10 rubric (0-2 off-topic/empty, 3-4 vague, 5-6 basic, 7-8 strong, 9-10 exceptional).\n"
        "Respond ONLY with valid JSON using this exact shape:\n"
        "{\n"
        '  "score": 7,\n'
        '  "rubric": {\n'
        '    "Relevance & Accuracy": 7,\n'
        '    "Technical Depth": 7,\n'
        '    "Structure & Clarity": 8,\n'
        '    "Communication": 7\n'
        "  },\n"
        '  "strengths": ["point 1", "point 2"],\n'
        '  "improvements": ["specific suggestion 1", "specific suggestion 2"],\n'
        '  "presentationNotes": ["measurable delivery note if audio/video, else empty array"],\n'
        '  "summary": "1-2 clear sentences summarizing content quality and next focus."\n'
        "}"
    )

    try:
        model = current_app.config.get("OPENAI_MODEL_EVAL", "gpt-4o-mini")
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg},
            ],
            response_format={"type": "json_object"},
            temperature=0.4,
            max_tokens=500,
        )
        raw = response.choices[0].message.content or "{}"
        parsed = json.loads(raw)
        score = max(0, min(10, int(round(float(parsed.get("score", 5))))))
        rubric = parsed.get("rubric") if isinstance(parsed.get("rubric"), dict) else {}
        evaluation = {
            "score": score,
            "rubric": rubric,
            "strengths": list(parsed.get("strengths") or [])[:4],
            "improvements": list(parsed.get("improvements") or [])[:4],
            "presentationNotes": list(parsed.get("presentationNotes") or [])[:4],
            "summary": str(parsed.get("summary") or "").strip(),
            "aiGenerated": True,
            "speechMetrics": speech_metrics,
            "presentationMetrics": presentation_metrics or {},
        }
        evaluation["formattedText"] = _format_evaluation_text(evaluation, mode)
        return evaluation
    except Exception:
        return _deterministic_fallback_evaluation(
            question, answer, mode, speech_metrics, presentation_metrics, category
        )


def extract_score_from_feedback(feedback_text: str) -> float | None:
    if not feedback_text:
        return None
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*/\s*10", feedback_text)
    if not matches:
        return None
    try:
        val = float(matches[-1])
        return max(0.0, min(10.0, val))
    except ValueError:
        return None


def generate_overall_interview_summary(
    role: str,
    mode: str,
    feedbacks: list[dict],
    category: str = "technical",
) -> tuple[str, dict]:
    scores: list[float] = []
    summary_chunks: list[str] = []

    for idx, item in enumerate(feedbacks, start=1):
        q = item.get("question", "")
        t = item.get("transcript") or item.get("answer") or ""
        fb = item.get("feedback", "")
        explicit_score = item.get("score")
        parsed_score = (
            float(explicit_score)
            if explicit_score is not None
            else extract_score_from_feedback(fb)
        )
        if parsed_score is not None:
            scores.append(parsed_score)
        summary_chunks.append(
            f"Question {idx}: {q}\nAnswer: {t[:500]}\nEvaluation: {fb[:500]}"
        )

    avg_score = round(sum(scores) / len(scores), 1) if scores else 5.0
    rounded_score = max(1, min(10, int(round(avg_score))))

    client = get_openai_client()
    if client is not None and feedbacks:
        prompt = (
            f"Create a structured final interview report for a {role} ({category}, {mode} mode) session.\n"
            f"Mathematical average score across answers: {avg_score}/10 (rounded: {rounded_score}/10).\n"
            "Do NOT claim to detect emotions or confidence from facial expressions; keep presentation feedback strictly tied to observable speech/framing metrics if present.\n\n"
            f"Session Records:\n{chr(10).join(summary_chunks)}\n\n"
            "Return strict JSON with this shape:\n"
            "{\n"
            '  "competencySummary": "2-3 sentence overall evaluation",\n'
            '  "consistentStrengths": ["strength 1", "strength 2"],\n'
            '  "developmentAreas": ["area 1", "area 2", "area 3"],\n'
            '  "recommendations": ["next step 1", "next step 2", "next step 3"],\n'
            f'  "finalScore": {rounded_score}\n'
            "}"
        )
        try:
            model = current_app.config.get("OPENAI_MODEL_EVAL", "gpt-4o-mini")
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.4,
                max_tokens=600,
            )
            parsed = json.loads(response.choices[0].message.content or "{}")
            structured = {
                "averageScore": avg_score,
                "finalScore": rounded_score,
                "competencySummary": parsed.get("competencySummary", ""),
                "consistentStrengths": list(parsed.get("consistentStrengths") or []),
                "developmentAreas": list(parsed.get("developmentAreas") or []),
                "recommendations": list(parsed.get("recommendations") or []),
                "aiGenerated": True,
            }
            return _format_overall_report(structured, role, mode), structured
        except Exception:
            pass

    category_label = (category or "technical").replace("_", " ")
    structured = {
        "averageScore": avg_score,
        "finalScore": rounded_score,
        "competencySummary": (
            f"Completed {len(feedbacks)} {category_label} interview question(s) for {role} in {mode} mode "
            f"with an average score of {avg_score}/10."
        ),
        "consistentStrengths": [
            "Completed the full practice flow and articulated responses under interview structure.",
            "Demonstrated baseline engagement with role-relevant prompts.",
        ],
        "developmentAreas": [
            f"Deepen technical specificity and concrete examples tailored to {role}.",
            "Structure multi-part answers using clear problem, approach, trade-off, and result steps.",
            "Review any questions scoring below 7/10 and practice a tighter follow-up explanation.",
        ],
        "recommendations": [
            "Re-attempt weak topics in focused practice sessions.",
            "Prepare 2-3 project stories with measurable outcomes and architectural justifications.",
            "Practice timed spoken responses while minimizing filler phrases.",
        ],
        "aiGenerated": False,
    }
    return _format_overall_report(structured, role, mode), structured


def _format_overall_report(structured: dict, role: str, mode: str) -> str:
    lines = [
        "1. OVERALL COMPETENCY ASSESSMENT:",
        structured.get("competencySummary", ""),
        "",
        "2. CONSISTENT STRENGTHS:",
    ]
    for s in structured.get("consistentStrengths", []):
        lines.append(f"- {s}")
    lines.append("")
    lines.append("3. CRITICAL AREAS FOR DEVELOPMENT:")
    for d in structured.get("developmentAreas", []):
        lines.append(f"- {d}")
    lines.append("")
    lines.append("4. ACTIONABLE RECOMMENDATIONS:")
    for r in structured.get("recommendations", []):
        lines.append(f"- {r}")
    lines.append("")
    lines.append(f"5. Final Overall Score: {structured.get('finalScore', 5)}/10")
    return "\n".join(lines)
