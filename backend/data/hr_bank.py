HR_CATEGORIES = [
    {
        "slug": "strengths-weaknesses",
        "name": "Strengths & Weaknesses",
        "questions": [
            {
                "id": "hr-sw-1",
                "question": "What is one genuine technical or working weakness you noticed recently, and how are you addressing it?",
                "intent": "Tests self-awareness, honesty, and whether you turn gaps into concrete habits instead of reciting clichés like 'I am a perfectionist'.",
                "blueprint": [
                    "Name a real, non-fatal skill gap (e.g., rushing into coding before outlining edge cases).",
                    "Show a brief example where you noticed its impact.",
                    "Explain the specific habit or checklist you now use and the improvement you've seen."
                ],
                "pitfalls": [
                    "Giving disguised strengths ('I work too hard').",
                    "Naming a core job requirement without showing active progress."
                ],
                "followUps": [
                    "How would a teammate notice that you've improved in this area?"
                ]
            },
            {
                "id": "hr-sw-2",
                "question": "What strength makes you effective on an engineering team?",
                "intent": "Checks whether your claimed strength is backed by measurable evidence from projects, labs, or internships.",
                "blueprint": [
                    "Pick one specific strength (e.g., breaking ambiguous problems into debuggable steps).",
                    "Back it up with one concise project example and tangible outcome."
                ],
                "pitfalls": ["Listing five generic adjectives without proof."],
                "followUps": ["Has that strength ever worked against you under a tight deadline?"]
            }
        ]
    },
    {
        "slug": "teamwork",
        "name": "Teamwork",
        "questions": [
            {
                "id": "hr-tw-1",
                "question": "Tell me about a time your project team fell behind schedule. What did you do?",
                "intent": "Evaluates accountability, proactive communication, and collaboration without blaming teammates.",
                "blueprint": [
                    "Situation: project milestone, team size, and what slipped.",
                    "Task: your responsibility and the delivery deadline.",
                    "Action: how you re-scoped, unblocked teammates, or reorganized tasks.",
                    "Result: what shipped on time and what process you improved afterward."
                ],
                "pitfalls": ["Complaining about lazy teammates instead of explaining how you coordinated solutions."],
                "followUps": ["What would you do differently if you ran that sprint again?"]
            }
        ]
    },
    {
        "slug": "leadership",
        "name": "Leadership & Ownership",
        "questions": [
            {
                "id": "hr-ld-1",
                "question": "Describe a time you took initiative on something outside your assigned tasks.",
                "intent": "Looks for ownership mindset—identifying bottlenecks and stepping up without waiting to be asked.",
                "blueprint": [
                    "Explain the gap you spotted (e.g., broken deployment scripts or undocumented API contracts).",
                    "Detail how you aligned with peers before making changes.",
                    "Quantify the time saved or bugs prevented."
                ],
                "pitfalls": ["Acting unilaterally without communicating with the team."],
                "followUps": ["How did you ensure teammates adopted your improvement?"]
            }
        ]
    },
    {
        "slug": "conflict-resolution",
        "name": "Conflict Resolution",
        "questions": [
            {
                "id": "hr-cf-1",
                "question": "Tell me about a technical disagreement you had with a teammate or senior. How was it resolved?",
                "intent": "Measures maturity, ability to debate ideas objectively using data/trade-offs, and willingness to commit once decided.",
                "blueprint": [
                    "Frame the disagreement around engineering trade-offs, not personalities.",
                    "Show how you listened to the other perspective and tested assumptions (prototype, benchmark, or pros/cons).",
                    "State the final decision and outcome objectively."
                ],
                "pitfalls": ["Focusing on 'proving I was right' instead of finding the best solution for the project."],
                "followUps": ["What if the team had chosen the other option instead?"]
            }
        ]
    },
    {
        "slug": "achievements",
        "name": "Achievements",
        "questions": [
            {
                "id": "hr-ac-1",
                "question": "What engineering project or accomplishment are you most proud of, and why?",
                "intent": "Tests passion for building, technical depth, and ability to explain impact clearly.",
                "blueprint": [
                    "Summarize the problem the project solved in one sentence.",
                    "Clearly separate your exact individual contribution.",
                    "Share one tough challenge you solved and a concrete metric or user outcome."
                ],
                "pitfalls": ["Reading off a list of libraries without explaining why the project mattered."],
                "followUps": ["If you had two more weeks on that project, what would you redesign first?"]
            }
        ]
    },
    {
        "slug": "career-goals",
        "name": "Career Goals & Motivation",
        "questions": [
            {
                "id": "hr-cg-1",
                "question": "Why are you targeting this role and what do you hope to learn in your first year?",
                "intent": "Checks realistic career direction, preparation effort, and alignment with entry-level engineering work.",
                "blueprint": [
                    "Connect your coursework/projects to the core problems of this role.",
                    "Mention 1–2 concrete engineering skills you want to deepen in year one (e.g., production reliability, system scale).",
                    "Avoid overly scripted praise—focus on real technical curiosity."
                ],
                "pitfalls": ["Vague answers like 'I want a good package and growth'."],
                "followUps": ["Where do you see your technical strengths developing over the next three years?"]
            }
        ]
    },
    {
        "slug": "situational-judgement",
        "name": "Situational Judgement",
        "questions": [
            {
                "id": "hr-sj-1",
                "question": "You discover a critical bug two hours before a product demo or campus submission. Walk me through your response.",
                "intent": "Assesses composure under pressure, triage priorities, and transparent communication.",
                "blueprint": [
                    "Reproduce and assess severity/blast radius immediately.",
                    "Notify the lead/team early with clear facts and options (quick safe fix vs feature flag/fallback).",
                    "Verify the fix cleanly rather than pushing an untested risky patch."
                ],
                "pitfalls": ["Hiding the bug hoping no one notices during the demo."],
                "followUps": ["How would you prevent that class of bug from reaching demo day again?"]
            }
        ]
    },
    {
        "slug": "behavioral-experiences",
        "name": "Behavioral Experiences",
        "questions": [
            {
                "id": "hr-bh-1",
                "question": "Tell me about a time you had to learn an unfamiliar technology quickly to finish a project.",
                "intent": "Evaluates learning velocity, resourcefulness, and structured debugging.",
                "blueprint": [
                    "Context: why the new tool/framework was necessary and your time constraint.",
                    "Approach: official docs, minimal working prototype, incremental integration.",
                    "Outcome: working deliverable and key concepts retained."
                ],
                "pitfalls": ["Saying 'I just watched tutorials and copied code' without demonstrating understanding."],
                "followUps": ["What part of that technology was hardest to grasp at first?"]
            }
        ]
    }
]


def find_hr_question(question_id: str) -> dict | None:
    for cat in HR_CATEGORIES:
        for q in cat["questions"]:
            if q["id"] == question_id:
                return {"categorySlug": cat["slug"], "categoryName": cat["name"], **q}
    return None
