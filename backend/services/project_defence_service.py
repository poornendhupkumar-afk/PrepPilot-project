import base64
import json
import re
from flask import current_app
import requests
from backend.services.ai_service import get_openai_client

GITHUB_REPO_RE = re.compile(
    r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git|/.*)?$"
)


def inspect_public_github_repo(github_url: str) -> dict:
    url = (github_url or "").strip()
    if not url:
        return {"attempted": False, "accessible": False, "sources": [], "contextText": "", "note": ""}

    match = GITHUB_REPO_RE.match(url)
    if not match:
        return {
            "attempted": True,
            "accessible": False,
            "sources": [],
            "contextText": "",
            "note": "Invalid GitHub URL format. Expected https://github.com/<owner>/<repo>.",
        }

    owner, repo = match.group(1), match.group(2)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "PrepPilot-AI"}
    sources: list[str] = []
    parts: list[str] = []

    try:
        meta_resp = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}",
            headers=headers,
            timeout=6,
        )
        if meta_resp.status_code != 200:
            return {
                "attempted": True,
                "accessible": False,
                "sources": [],
                "contextText": "",
                "note": f"GitHub repository {owner}/{repo} is private, not found, or rate-limited (HTTP {meta_resp.status_code}). Analysis uses only supplied details.",
            }
        meta = meta_resp.json()
        sources.append(f"GitHub repository metadata ({owner}/{repo})")
        parts.append(
            f"Repo: {meta.get('full_name')} | Primary language: {meta.get('language')} | "
            f"Description: {meta.get('description') or 'None'} | Topics: {', '.join(meta.get('topics') or [])}"
        )

        contents_resp = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/contents",
            headers=headers,
            timeout=6,
        )
        if contents_resp.status_code == 200 and isinstance(contents_resp.json(), list):
            file_names = [item.get("name", "") for item in contents_resp.json()[:25] if item.get("name")]
            if file_names:
                sources.append(f"GitHub root file list ({len(file_names)} entries)")
                parts.append(f"Root entries: {', '.join(file_names)}")

        readme_resp = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/readme",
            headers=headers,
            timeout=6,
        )
        if readme_resp.status_code == 200:
            readme_data = readme_resp.json()
            encoded = readme_data.get("content", "")
            if encoded:
                decoded = base64.b64decode(encoded).decode("utf-8", errors="ignore")[:4000]
                sources.append(f"GitHub {readme_data.get('name', 'README.md')}")
                parts.append(f"README excerpt:\n{decoded}")

        return {
            "attempted": True,
            "accessible": True,
            "sources": sources,
            "contextText": "\n".join(parts),
            "note": f"Inspected public GitHub metadata and files for {owner}/{repo}.",
        }
    except Exception as exc:
        return {
            "attempted": True,
            "accessible": False,
            "sources": [],
            "contextText": "",
            "note": f"Could not connect to GitHub API ({exc.__class__.__name__}); analysis is based strictly on supplied project details and uploaded documents.",
        }


def analyze_project_context(
    title: str,
    objective: str,
    tech_stack: list[str],
    architecture_notes: str,
    documentation_text: str,
    individual_contribution: str,
    github_info: dict,
) -> dict:
    primary_stack = ", ".join(tech_stack[:6]) if tech_stack else "the stated stack"
    fallback = {
        "summary": (
            f"{title}: {objective or 'Engineering project'} built with {primary_stack}."
        ),
        "stackHighlights": tech_stack[:10],
        "architectureAreas": [
            "Technology selection & trade-offs",
            "Request/data flow and database schema",
            "Failure handling, security, and validation",
            "Individual implementation ownership",
            "Scalability bottlenecks under concurrent load",
        ],
        "potentialRisks": [
            "External API latency, timeouts, or third-party downtime.",
            "Authentication, authorization boundaries, and input validation.",
            "Database indexing, schema migrations, and stateful local storage limits.",
        ],
        "githubAccessNote": github_info.get("note", ""),
        "aiEnhanced": False,
    }

    client = get_openai_client()
    if client is None:
        return fallback

    prompt = (
        "Analyze this student engineering project strictly from the provided information.\n"
        "NEVER pretend to have seen source files that were not provided or listed in inspected sources.\n"
        f"Title: {title}\n"
        f"Objective: {objective}\n"
        f"Tech Stack: {', '.join(tech_stack)}\n"
        f"Architecture Notes: {architecture_notes[:2500]}\n"
        f"Individual Contribution: {individual_contribution[:1500]}\n"
        f"Documentation / Accessible Repo Context:\n{(documentation_text + chr(10) + github_info.get('contextText', ''))[:4500]}\n\n"
        "Return strict JSON:\n"
        "{\n"
        '  "summary": "2-sentence crisp technical overview",\n'
        '  "architectureAreas": ["4-5 key technical components/decisions to probe"],\n'
        '  "potentialRisks": ["3 realistic bottlenecks, failure modes, or limitations"]\n'
        "}"
    )
    try:
        model = current_app.config.get("OPENAI_MODEL_FAST", "gpt-4o-mini")
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a senior staff engineer preparing a technical project defence panel."},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
            max_tokens=450,
        )
        parsed = json.loads(resp.choices[0].message.content or "{}")
        return {
            "summary": str(parsed.get("summary") or fallback["summary"]),
            "stackHighlights": tech_stack[:10],
            "architectureAreas": list(parsed.get("architectureAreas") or fallback["architectureAreas"])[:5],
            "potentialRisks": list(parsed.get("potentialRisks") or fallback["potentialRisks"])[:4],
            "githubAccessNote": github_info.get("note", ""),
            "aiEnhanced": True,
        }
    except Exception:
        return fallback


DEFENCE_STAGES = [
    ("Tech Choice Justification", "Why did you choose {stack_item} for {title} instead of common alternatives, and what trade-off did that decision introduce?"),
    ("Architecture & Data Flow", "Walk through the end-to-end architecture of {title}: from user input through your backend/API layer to data persistence."),
    ("Failure Modes & Security", "What happens in {title} when an external API fails, times out, or receives malformed input—and how did you protect private user data?"),
    ("Individual Contribution", "Separating your own work from libraries and teammates, what was the hardest component YOU personally designed or debugged in {title}?"),
    ("Scaling & Limitations", "Suppose {title} suddenly gets 10x concurrent users during a campus placement drive. What breaks first, and how would you redesign it?"),
    ("Testing & Reliability", "How did you verify correctness in {title}, and what real-world limitation still exists in your current implementation?"),
]


def generate_defence_question(project: dict, turn_index: int, previous_turns: list[dict], difficulty: str = "Medium") -> dict:
    stage_idx = min(turn_index, len(DEFENCE_STAGES) - 1)
    focus_area, template = DEFENCE_STAGES[stage_idx]
    stack_list = project.get("techStack") or []
    stack_item = stack_list[0] if stack_list else "your primary framework"
    fallback_q = template.format(title=project["title"], stack_item=stack_item)

    client = get_openai_client()
    if client is None:
        return {"focusArea": focus_area, "question": fallback_q, "aiGenerated": False}

    history_text = ""
    for t in previous_turns[-3:]:
        history_text += f"Q ({t.get('focusArea')}): {t.get('question')}\nCandidate Answer: {(t.get('answer') or '')[:450]}\n\n"

    prompt = (
        f"You are a technical panel interviewer conducting a Project Defence ({difficulty} difficulty).\n"
        f"Project: {project['title']}\n"
        f"Objective: {project.get('objective', '')}\n"
        f"Tech Stack: {', '.join(stack_list)}\n"
        f"Architecture Notes: {(project.get('architectureNotes') or '')[:1500]}\n"
        f"Individual Contribution: {(project.get('individualContribution') or '')[:800]}\n"
        f"Inspected Sources: {', '.join(project.get('inspectedSources') or ['User-supplied description'])}\n"
        f"Current Defence Stage ({turn_index + 1}): {focus_area}\n"
        f"Previous Q&A:\n{history_text or 'None (opening question)'}\n\n"
        "Ask ONE sharp, realistic, respectful technical defence question grounded ONLY in the project details above. "
        "If the previous answer had an interesting claim or vague area, probe it specifically; otherwise focus on the Current Defence Stage. "
        "Return ONLY the question text with no markdown or numbering."
    )
    try:
        model = current_app.config.get("OPENAI_MODEL_FAST", "gpt-4o-mini")
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=130,
        )
        q = (resp.choices[0].message.content or "").strip().strip('"\'')
        if q:
            return {"focusArea": focus_area, "question": q, "aiGenerated": True}
    except Exception:
        pass

    return {"focusArea": focus_area, "question": fallback_q, "aiGenerated": False}


def evaluate_defence_answer(project: dict, question: str, focus_area: str, answer: str) -> dict:
    clean_ans = (answer or "").strip()
    words = len(clean_ans.split())

    client = get_openai_client()
    if client is not None and words >= 5:
        prompt = (
            f"Evaluate a student's Project Defence answer.\n"
            f"Project: {project['title']} | Stack: {', '.join(project.get('techStack') or [])}\n"
            f"Focus Area: {focus_area}\n"
            f"Question: {question}\n"
            f"Student Answer: {clean_ans[:2500]}\n\n"
            "Score 0-10 across Architecture Understanding, Technical Accuracy, Implementation Depth, and Trade-off Justification.\n"
            "Return strict JSON:\n"
            "{\n"
            '  "score": 7,\n'
            '  "criteria": {\n'
            '    "Architecture Understanding": 7,\n'
            '    "Technical Accuracy": 7,\n'
            '    "Implementation Depth": 7,\n'
            '    "Trade-off Justification": 7\n'
            "  },\n"
            '  "strengths": ["..."],\n'
            '  "gaps": ["..."],\n'
            '  "summary": "1-2 concise sentences of constructive panel feedback"\n'
            "}"
        )
        try:
            model = current_app.config.get("OPENAI_MODEL_EVAL", "gpt-4o-mini")
            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are an objective technical defence panelist evaluating engineering students fairly."},
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.35,
                max_tokens=420,
            )
            parsed = json.loads(resp.choices[0].message.content or "{}")
            return {
                "score": max(0, min(10, int(round(float(parsed.get("score", 6)))))),
                "criteria": parsed.get("criteria") if isinstance(parsed.get("criteria"), dict) else {},
                "strengths": list(parsed.get("strengths") or [])[:3],
                "gaps": list(parsed.get("gaps") or [])[:3],
                "summary": str(parsed.get("summary") or "").strip(),
                "aiGenerated": True,
            }
        except Exception:
            pass

    mentions_stack = any(s.lower() in clean_ans.lower() for s in (project.get("techStack") or []))
    mentions_tradeoff = any(
        kw in clean_ans.lower()
        for kw in ("because", "trade-off", "tradeoff", "instead", "fallback", "index", "timeout", "scale", "cache", "security", "latency")
    )
    if words < 12:
        score = 4
        gaps = [
            "Answer is too short for a technical project defence—explain concrete components, not just high-level labels.",
            "Justify why you chose your design over an alternative.",
        ]
        strengths = ["Addressed the panel prompt directly."]
    elif words < 40:
        score = 6 + (1 if mentions_tradeoff else 0)
        strengths = ["Clearly referenced relevant aspects of your implementation."]
        gaps = [
            "Walk through a concrete failure mode or bottleneck to demonstrate deeper ownership.",
            "Clarify your exact personal contribution versus libraries or teammates.",
        ]
    else:
        score = 7 + (1 if mentions_stack and mentions_tradeoff else 0)
        strengths = [
            "Provided detailed reasoning grounded in your project context.",
            "Articulated concrete technical decisions or trade-offs." if mentions_tradeoff else "Maintained structured explanation flow.",
        ]
        gaps = [
            "Quantify constraints (latency, payload size, concurrency limits) where known.",
            "Be ready to draw the exact request/database lifecycle if pressed further.",
        ]

    return {
        "score": score,
        "criteria": {
            "Architecture Understanding": score,
            "Technical Accuracy": score,
            "Implementation Depth": max(3, score - (0 if words >= 35 else 1)),
            "Trade-off Justification": min(10, score + (1 if mentions_tradeoff else -1)),
        },
        "strengths": strengths,
        "gaps": gaps,
        "summary": f"Scored {score}/10 on {focus_area}. Strong project defences tie every library choice back to constraints and failure modes.",
        "aiGenerated": False,
    }


def build_defence_readiness_report(project: dict, turns: list[dict]) -> dict:
    scores = [float(t["score"]) for t in turns if t.get("score") is not None]
    avg = round(sum(scores) / len(scores), 1) if scores else 5.0

    if avg >= 8.0:
        band = "Strong Defence Readiness"
    elif avg >= 6.5:
        band = "Solid Baseline — Sharpen Edge Cases"
    else:
        band = "Needs Deeper Architectural Revision"

    weak_stages = [
        f"{t.get('focusArea')} ({t.get('score')}/10)"
        for t in turns
        if t.get("score") is not None and float(t["score"]) < 7.0
    ]
    all_strengths = []
    all_gaps = []
    for t in turns:
        for s in (t.get("strengths") or [])[:1]:
            if s not in all_strengths:
                all_strengths.append(s)
        for g in (t.get("gaps") or [])[:1]:
            if g not in all_gaps:
                all_gaps.append(g)

    return {
        "averageScore": avg,
        "readinessBand": band,
        "projectTitle": project["title"],
        "inspectedSources": project.get("inspectedSources") or [],
        "weakStages": weak_stages,
        "strengths": all_strengths[:4],
        "improvements": all_gaps[:4],
        "recommendations": [
            "Prepare a 90-second architecture diagram walkthrough covering client, API, database, and external services.",
            "Document two concrete trade-offs you made and what you would change if rebuilding for 10x traffic.",
            "Rehearse explaining your individual contribution cleanly without hiding behind 'we'.",
        ],
    }
