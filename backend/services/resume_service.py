import json
import re
from flask import current_app
from backend.services.ai_service import get_openai_client

SKILL_TAXONOMY = [
    "Python", "C", "C++", "Java", "JavaScript", "TypeScript", "Go", "Rust", "SQL",
    "React", "Next.js", "Vue", "Angular", "HTML", "CSS", "Tailwind CSS",
    "Node.js", "Express", "Flask", "Django", "FastAPI", "Spring Boot", "REST API", "GraphQL",
    "PostgreSQL", "MySQL", "MongoDB", "SQLite", "Redis", "Firebase", "Supabase",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Linux", "Git", "GitHub Actions", "CI/CD",
    "Vercel", "Render", "Nginx",
    "Data Structures", "Algorithms", "OOP", "DBMS", "Operating Systems", "Computer Networks", "System Design",
    "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "Scikit-learn", "Pandas", "NumPy",
    "OpenAI API", "LangChain", "NLP", "Computer Vision",
    "Verilog", "VHDL", "MATLAB", "Embedded C", "Arduino", "Raspberry Pi", "ESP32", "RTOS", "PCB Design",
    "AutoCAD", "SolidWorks", "ANSYS", "Thermodynamics", "FEA", "CAD", "PLC", "STAAD.Pro", "ETABS",
    "Figma", "Unit Testing", "Pytest", "Jest", "Playwright",
]

SECTION_HEADERS = {
    "education": re.compile(r"^(education|academic background|academics|qualifications)\b", re.I),
    "skills": re.compile(r"^(technical skills|skills|core competencies|technologies|tools)\b", re.I),
    "projects": re.compile(r"^(projects|personal projects|academic projects|key projects)\b", re.I),
    "experience": re.compile(r"^(experience|work experience|internships|internship|employment)\b", re.I),
    "certifications": re.compile(r"^(certifications|certificates|licenses|courses)\b", re.I),
    "achievements": re.compile(r"^(achievements|awards|honors|accomplishments|extracurricular)\b", re.I),
}


def detect_skills_in_text(text: str) -> list[str]:
    found: list[str] = []
    seen = set()
    for skill in SKILL_TAXONOMY:
        escaped = re.escape(skill)
        if re.search(rf"(?<![A-Za-z0-9+#]){escaped}(?![A-Za-z0-9+#])", text, flags=re.IGNORECASE):
            if skill.lower() not in seen:
                seen.add(skill.lower())
                found.append(skill)
    return found


def _split_sections(text: str) -> dict[str, list[str]]:
    buckets: dict[str, list[str]] = {
        "education": [],
        "skills": [],
        "projects": [],
        "experience": [],
        "certifications": [],
        "achievements": [],
    }
    current_key: str | None = None
    for raw_line in text.splitlines():
        line = raw_line.strip(" \t•-*–—")
        if not line:
            continue
        matched_header = None
        if len(line) <= 45:
            for key, pattern in SECTION_HEADERS.items():
                if pattern.match(line):
                    matched_header = key
                    break
        if matched_header:
            current_key = matched_header
            remainder = re.sub(SECTION_HEADERS[matched_header], "", line).strip(" :|-")
            if remainder:
                buckets[current_key].append(remainder)
            continue
        if current_key:
            if len(buckets[current_key]) < 12:
                buckets[current_key].append(line[:240])
    return buckets


def extract_resume_structured(raw_text: str) -> dict:
    clean_text = (raw_text or "").strip()
    skills = detect_skills_in_text(clean_text)
    sections = _split_sections(clean_text)

    fallback = {
        "education": sections["education"][:6],
        "skills": skills,
        "projects": sections["projects"][:8],
        "internshipsAndExperience": sections["experience"][:8],
        "certifications": sections["certifications"][:6],
        "achievements": sections["achievements"][:6],
        "aiEnhanced": False,
    }

    client = get_openai_client()
    if client is None or len(clean_text) < 40:
        return fallback

    prompt = (
        "Extract structured resume information strictly from the text below.\n"
        "CRITICAL RULE: NEVER fabricate, infer, or invent any degree, skill, project, internship, certification, or achievement that is NOT explicitly present in the resume text.\n"
        f"Resume Text:\n{clean_text[:7000]}\n\n"
        "Return strict JSON:\n"
        "{\n"
        '  "education": ["..."],\n'
        '  "skills": ["..."],\n'
        '  "projects": ["Project Name — brief factual summary from resume"],\n'
        '  "internshipsAndExperience": ["Role / Org — brief factual summary from resume"],\n'
        '  "certifications": ["..."],\n'
        '  "achievements": ["..."]\n'
        "}"
    )
    try:
        model = current_app.config.get("OPENAI_MODEL_FAST", "gpt-4o-mini")
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a factual resume parser. Extract only explicitly written facts; never invent credentials.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
            max_tokens=650,
        )
        parsed = json.loads(resp.choices[0].message.content or "{}")
        merged_skills = list(dict.fromkeys([*skills, *(parsed.get("skills") or [])]))[:35]
        return {
            "education": list(parsed.get("education") or fallback["education"])[:6],
            "skills": merged_skills,
            "projects": list(parsed.get("projects") or fallback["projects"])[:8],
            "internshipsAndExperience": list(
                parsed.get("internshipsAndExperience") or fallback["internshipsAndExperience"]
            )[:8],
            "certifications": list(parsed.get("certifications") or fallback["certifications"])[:6],
            "achievements": list(parsed.get("achievements") or fallback["achievements"])[:6],
            "aiEnhanced": True,
        }
    except Exception:
        return fallback


def match_resume_with_jd(raw_text: str, extracted: dict, jd_text: str) -> dict:
    clean_jd = (jd_text or "").strip()
    resume_skills = detect_skills_in_text(raw_text)
    for s in extracted.get("skills") or []:
        if isinstance(s, str) and s.lower() not in {x.lower() for x in resume_skills}:
            resume_skills.append(s)

    jd_skills = detect_skills_in_text(clean_jd)
    resume_lower = {s.lower() for s in resume_skills}

    matched_skills = [s for s in jd_skills if s.lower() in resume_lower]
    missing_skills = [s for s in jd_skills if s.lower() not in resume_lower]

    stop_words = {
        "the", "and", "for", "with", "that", "this", "from", "will", "have", "your",
        "work", "team", "role", "experience", "strong", "skills", "knowledge", "ability",
        "using", "build", "good", "years", "including", "looking", "candidate", "required",
        "preferred", "responsibilities", "requirements", "about", "join", "must",
    }
    jd_words = re.findall(r"\b[A-Za-z][A-Za-z0-9+#.-]{2,}\b", clean_jd)
    freq: dict[str, int] = {}
    for w in jd_words:
        lw = w.lower()
        if lw in stop_words or lw.isdigit():
            continue
        freq[w] = freq.get(w, 0) + 1
    top_keywords = [k for k, _ in sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:12]]

    match_pct = (
        round((len(matched_skills) / len(jd_skills)) * 100)
        if jd_skills
        else (min(100, round(len([k for k in top_keywords if k.lower() in raw_text.lower()]) / max(1, len(top_keywords)) * 100)))
    )

    projects = extracted.get("projects") or []
    tech_questions: list[str] = []
    for proj in projects[:2]:
        clean_proj = proj[:110].rstrip(". ")
        tech_questions.append(
            f"Walk me through the architecture and biggest technical challenge in your project: {clean_proj}."
        )
    for skill in matched_skills[:3]:
        tech_questions.append(
            f"Your resume lists {skill}, which this role requires. Describe a concrete problem you solved using {skill} and a trade-off you had to manage."
        )
    for gap in missing_skills[:2]:
        tech_questions.append(
            f"This job description emphasizes {gap}, which is underrepresented on your resume. How does your existing experience transfer, and how would you ramp up on {gap}?"
        )
    if not tech_questions:
        tech_questions = [
            "Walk through your strongest technical project from your resume and explain your individual contribution.",
            "How did you test, debug, and measure the performance of the systems listed on your resume?",
        ]

    hr_questions = [
        "Which project or internship on your resume best demonstrates ownership under a tight deadline?",
        "Why does this specific role match the engineering skills you have been building?",
        "Tell me about a mistake or bug in one of your listed projects and what you changed afterward.",
    ]

    suggestions = []
    if missing_skills:
        suggestions.append(
            f"If you genuinely have coursework or project experience with {', '.join(missing_skills[:5])}, surface it explicitly in your Skills or Project bullets (never list skills you cannot defend)."
        )
    if not re.search(r"\b\d+%|\b\d+x|\b\d+\s*(ms|s|users|students|requests)\b", raw_text, re.I):
        suggestions.append(
            "Add concrete, truthful metrics to project bullets (e.g., query latency, dataset size, test count, or user count) rather than listing libraries alone."
        )
    if not projects:
        suggestions.append(
            "Add a dedicated Projects section detailing objective, your personal implementation, and technologies used."
        )
    suggestions.append(
        "Mirror exact terminology from the job description where it accurately reflects your real work."
    )

    prep_recs = []
    if missing_skills:
        prep_recs.append(f"Prioritize targeted fundamentals review in: {', '.join(missing_skills[:4])}.")
    if matched_skills:
        prep_recs.append(f"Prepare deep-dive follow-up answers for matched skills: {', '.join(matched_skills[:4])}.")
    prep_recs.append("Run a Project Defence Simulator session on your top resume project before the interview.")

    result = {
        "matchScorePct": match_pct,
        "matchedSkills": matched_skills,
        "missingSkills": missing_skills,
        "importantKeywords": top_keywords,
        "improvementSuggestions": suggestions,
        "likelyTechnicalQuestions": tech_questions[:6],
        "likelyHrQuestions": hr_questions,
        "preparationRecommendations": prep_recs,
        "aiEnhanced": False,
    }

    client = get_openai_client()
    if client is None:
        return result

    prompt = (
        "Compare this student's actual resume against the pasted job description.\n"
        "RULES: Never suggest fabricating skills, internships, or metrics. Base interview questions strictly on what is actually in the resume + gaps vs JD.\n"
        f"Matched skills detected: {matched_skills}\n"
        f"Missing JD skills detected: {missing_skills}\n"
        f"Resume:\n{raw_text[:4500]}\n\n"
        f"Job Description:\n{clean_jd[:3000]}\n\n"
        "Return strict JSON:\n"
        "{\n"
        '  "improvementSuggestions": ["3-4 truthful, concrete resume improvements"],\n'
        '  "likelyTechnicalQuestions": ["4-5 technical questions grounded in this resume and JD"],\n'
        '  "likelyHrQuestions": ["3 realistic HR/behavioral questions"],\n'
        '  "preparationRecommendations": ["3 targeted study actions"]\n'
        "}"
    )
    try:
        model = current_app.config.get("OPENAI_MODEL_EVAL", "gpt-4o-mini")
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are an honest technical recruiter and placement coach. Never fabricate resume qualifications.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.35,
            max_tokens=650,
        )
        parsed = json.loads(resp.choices[0].message.content or "{}")
        result["improvementSuggestions"] = list(parsed.get("improvementSuggestions") or suggestions)[:5]
        result["likelyTechnicalQuestions"] = list(parsed.get("likelyTechnicalQuestions") or tech_questions)[:6]
        result["likelyHrQuestions"] = list(parsed.get("likelyHrQuestions") or hr_questions)[:4]
        result["preparationRecommendations"] = list(parsed.get("preparationRecommendations") or prep_recs)[:4]
        result["aiEnhanced"] = True
    except Exception:
        pass

    return result
