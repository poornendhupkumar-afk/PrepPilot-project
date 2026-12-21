import json
from flask import current_app
from backend.services.ai_service import get_openai_client


def coach_coding_attempt(
    problem: dict,
    language: str,
    code: str,
    action: str = "hint",
    last_error: str = "",
    explanation: str = "",
) -> dict:
    client = get_openai_client()
    action = (action or "hint").strip().lower()

    if client is not None:
        instructions = {
            "hint": "Give 1-2 progressive hints guiding the student toward the right data structure or invariant WITHOUT giving away the complete code solution.",
            "debug": "Identify likely logical bugs, off-by-one errors, or failing test causes in the student's code without pasting a full solution.",
            "edge_cases": "List 3-4 tricky edge cases (empty/single element, duplicates, negative values, overflow, cycles) the student should test.",
            "complexity": "Analyze the time and space complexity of the student's current code and suggest how to optimize toward the optimal complexity.",
            "explain_approach": (
                "Act as a technical interviewer evaluating the student's verbal/written algorithm explanation and Big-O complexity. "
                "Score clarity & accuracy out of 10, highlight what was explained well, flag any missing edge cases or complexity mistakes, "
                "and ask ONE crisp follow-up interview question."
            ),
        }
        task = instructions.get(action, instructions["hint"])
        prompt = (
            f"Problem: {problem['title']} ({problem['difficulty']} • {problem['topic']})\n"
            f"Description: {problem['description']}\n"
            f"Constraints: {', '.join(problem.get('constraints', []))}\n"
            f"Optimal Complexity Reference: Time {problem.get('complexity', {}).get('time')}, Space {problem.get('complexity', {}).get('space')}\n"
            f"Language: {language}\n"
            f"Student Code:\n```\n{code[:4000]}\n```\n"
            + (f"Recent Execution Error / Failing Output: {last_error[:800]}\n" if last_error else "")
            + (f"Student's Algorithm Explanation: {explanation[:1500]}\n" if explanation else "")
            + f"\nTask: {task}\n"
            "Return strict JSON:\n"
            "{\n"
            '  "headline": "Short title",\n'
            '  "points": ["concise bullet 1", "concise bullet 2", "concise bullet 3"],\n'
            '  "timeComplexity": "estimated Big-O or empty string",\n'
            '  "spaceComplexity": "estimated Big-O or empty string",\n'
            '  "followUpQuestion": "one realistic interviewer follow-up question",\n'
            '  "explanationScore": null or integer 1-10 when action is explain_approach\n'
            "}"
        )
        try:
            model = current_app.config.get("OPENAI_MODEL_EVAL", "gpt-4o-mini")
            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a patient, rigorous DSA interview coach for engineering students. Never spoil full code solutions when asked for hints.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.35,
                max_tokens=450,
            )
            parsed = json.loads(resp.choices[0].message.content or "{}")
            return {
                "action": action,
                "aiGenerated": True,
                "headline": str(parsed.get("headline") or "Coding Coach Guidance"),
                "points": list(parsed.get("points") or [])[:5],
                "timeComplexity": str(parsed.get("timeComplexity") or problem.get("complexity", {}).get("time", "")),
                "spaceComplexity": str(parsed.get("spaceComplexity") or problem.get("complexity", {}).get("space", "")),
                "followUpQuestion": str(parsed.get("followUpQuestion") or ""),
                "explanationScore": parsed.get("explanationScore"),
            }
        except Exception:
            pass

    hints = problem.get("hints", [])
    comp = problem.get("complexity", {})

    if action == "edge_cases":
        return {
            "action": action,
            "aiGenerated": False,
            "headline": f"Edge Cases to Verify for {problem['title']}",
            "points": [
                "Minimum input size from constraints (e.g., n = 1 or 2, or empty/zero target).",
                "Duplicate values, negative numbers, or already-sorted / reverse-sorted inputs.",
                "Large boundary values near 10^9 where 32-bit integer arithmetic could overflow in C/C++/Java.",
                "Trailing whitespace or newline formatting differences in stdout.",
            ],
            "timeComplexity": comp.get("time", ""),
            "spaceComplexity": comp.get("space", ""),
            "followUpQuestion": "Which of these edge cases would break your current loop termination condition?",
            "explanationScore": None,
        }

    if action == "complexity":
        return {
            "action": action,
            "aiGenerated": False,
            "headline": "Complexity Benchmark & Optimization Check",
            "points": [
                f"Target optimal time complexity for {problem['title']}: {comp.get('time', 'See constraints')}.",
                f"Target auxiliary space complexity: {comp.get('space', 'See constraints')}.",
                "Inspect nested loops, repeated sorting, or string concatenation inside loops that might push runtime past O(n log n).",
            ],
            "timeComplexity": comp.get("time", ""),
            "spaceComplexity": comp.get("space", ""),
            "followUpQuestion": "Could you trade extra memory for faster lookup, or optimize space to O(1)?",
            "explanationScore": None,
        }

    if action == "explain_approach":
        word_count = len((explanation or "").split())
        mentions_o = "o(" in (explanation or "").lower()
        score = 4 if word_count < 15 else (7 if mentions_o else 6)
        return {
            "action": action,
            "aiGenerated": False,
            "headline": "Algorithm Explanation Review",
            "points": [
                "Good habit: state the brute-force baseline first, then explain the exact invariant that removes redundant work."
                if word_count >= 15
                else "Your explanation is quite brief—walk step by step through your data structure choice and loop invariant.",
                "Complexity mentioned explicitly." if mentions_o else f"State your Big-O explicitly (target: Time {comp.get('time')}, Space {comp.get('space')}).",
                "Configure OPENAI_API_KEY in .env for deep AI critique tailored to your exact reasoning.",
            ],
            "timeComplexity": comp.get("time", ""),
            "spaceComplexity": comp.get("space", ""),
            "followUpQuestion": "How would your approach change if the input were streamed one item at a time and couldn't fit in RAM?",
            "explanationScore": score,
        }

    return {
        "action": action,
        "aiGenerated": False,
        "headline": f"Structured Hint — {problem['title']}",
        "points": hints or ["Break the problem into a clear invariant and verify it on the smallest example first."],
        "timeComplexity": comp.get("time", ""),
        "spaceComplexity": comp.get("space", ""),
        "followUpQuestion": "Before running code, dry-run your logic on the second example input—what state changes at each step?",
        "explanationScore": None,
    }


def review_hr_story(question_text: str, situation: str, task: str, action: str, result: str) -> dict:
    parts = {
        "Situation": situation.strip(),
        "Task": task.strip(),
        "Action": action.strip(),
        "Result": result.strip(),
    }
    filled = {k: v for k, v in parts.items() if v}
    missing = [k for k, v in parts.items() if not v]

    client = get_openai_client()
    if client is not None and len(filled) >= 2:
        prompt = (
            f"HR Interview Question: {question_text}\n"
            f"Situation: {parts['Situation']}\n"
            f"Task: {parts['Task']}\n"
            f"Action: {parts['Action']}\n"
            f"Result: {parts['Result']}\n\n"
            "Evaluate this STAR answer for a B.Tech / fresher campus interview. Return strict JSON:\n"
            '{"score": 7, "strengths": ["..."], "improvements": ["..."], "followUp": "..."}'
        )
        try:
            model = current_app.config.get("OPENAI_MODEL_EVAL", "gpt-4o-mini")
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.4,
                max_tokens=350,
            )
            parsed = json.loads(resp.choices[0].message.content or "{}")
            return {
                "score": max(1, min(10, int(round(float(parsed.get("score", 6)))))),
                "strengths": list(parsed.get("strengths") or [])[:3],
                "improvements": list(parsed.get("improvements") or [])[:3],
                "followUp": str(parsed.get("followUp") or ""),
                "aiGenerated": True,
            }
        except Exception:
            pass

    total_words = sum(len(v.split()) for v in filled.values())
    score = 3 if len(filled) < 2 else (6 if missing or total_words < 45 else 8)
    strengths = [f"Covered {len(filled)} of 4 STAR sections ({', '.join(filled.keys())})."] if filled else []
    improvements = []
    if missing:
        improvements.append(f"Fill in the missing STAR section(s): {', '.join(missing)}.")
    if len(parts["Action"].split()) < 15:
        improvements.append("Spend ~60% of your answer in Action explaining YOUR specific steps rather than what 'we' did.")
    if not any(ch.isdigit() for ch in parts["Result"]):
        improvements.append("Add a concrete outcome or number in Result (e.g., latency reduced, bugs fixed, milestone met).")

    return {
        "score": score,
        "strengths": strengths or ["Started drafting your personal example."],
        "improvements": improvements or ["Practice delivering this answer aloud in 60–90 seconds."],
        "followUp": "What is the single hardest decision you had to make during that situation?",
        "aiGenerated": False,
    }
