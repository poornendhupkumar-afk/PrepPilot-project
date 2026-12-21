# PrepPilot AI — Your Personal AI Interview Coach

> **Your next opportunity starts with preparation.**

PrepPilot AI is a production-ready AI interview preparation and placement readiness platform built for B.Tech students across engineering branches, graduates, and freshers preparing for internships, campus placements, and off-campus recruitment.

---

## Platform Modules

### Practice Workspace
- **Mock Interview Studio (`/app/interviews`)**: Distraction-free Text, Audio (OpenAI Whisper speech-to-text), and Video interview rounds across Technical, HR, Behavioral, General, and **Interview Stress Test** categories. Tracks measurable speech pace (WPM), filler words, phrase repetition, long pauses, and optional client-side camera framing cues (`face-api.js`) with an interactive timestamped recording replay timeline—explicitly avoiding speculative facial emotion or confidence claims. Exports downloadable PDF assessment reports.
- **Coding Interview Lab (`/app/coding`)**: In-browser CodeMirror 6 editor supporting **Python 3, C++, Java, C, and JavaScript** across 14 placement DSA categories (Arrays, Strings, Linked Lists, Stacks & Queues, Trees, Graphs, Searching, Sorting, Recursion, Backtracking, Dynamic Programming, Greedy, Hashing, Basic Math). Connects to an isolated execution engine (**Judge0 / Piston / Docker**) separating Sample vs Hidden tests, paired with an **AI Coding Coach** (Progressive Hints, Debug Logic, Edge Cases, Complexity Check, and **Explain Approach** interview simulation).
- **AI Project Defence Simulator (`/app/project-defence`)**: Submit real academic/personal projects (details, architecture notes, individual contribution, `.md`/`.txt`/`.pdf` docs, and optional public GitHub URL). Transparently reports only verified inspected sources, runs escalating architectural defence panels, and generates persistent Project Defence Readiness Reports.
- **Resume Analyzer & JD Matcher (`/app/resume`)**: Upload PDF/TXT/MD resumes (or paste text) to factually extract skills, projects, education, and experience without fabricating credentials, compare against any Job Description, identify skill gaps, and generate resume-grounded technical and HR interview questions.

### Learning Workspace
- **Technical Preparation (`/app/technical`)**: Extensible engineering-branch question bank covering **CSE / IT** (all 11 placement subjects: DSA, OOP, DBMS, SQL, OS, Computer Networks, Software Engineering, Computer Architecture, Cybersecurity, Web Dev, Programming Fundamentals) plus **ECE, EEE, Mechanical, and Civil Engineering** with Concept Briefs, difficulty-filtered Interview Q&As, common mistakes, deterministic Topic Quizzes, and inaccuracy reporting.
- **HR & Behavioral Preparation (`/app/hr`)**: 8 campus HR categories with interviewer intent, blueprints, pitfalls, and a private **STAR Story Builder** with automated critique.
- **Adaptive Placement Roadmap (`/app/roadmap`)**: Personalized 2-week study planner that inspects real quiz scores, interview categories, and JD skill gaps to prioritize weak areas automatically, with weekly goals, task completion tracking, and missed-task alerts.
- **Campus & Placement Drives (`/app/campus`)**: Company-specific placement prep packs (TCS Digital/Prime, Zoho, Infosys SP/DSE, Core ECE/VLSI, Product Startups), open and college-scoped mock placement drives, explicit opt-in leaderboards, and a **Coordinator Dashboard** showing strictly anonymous aggregate cohort metrics (never exposing individual student transcripts, recordings, or resumes).

### Progress, Dashboard & Account
- **Personalized Student Dashboard (`/app`)**: Answers *Where you are*, *What to practise next*, and *Recent activity* cleanly with progressive disclosure for detailed charts—zero fabricated statistics.
- **8-Dimension Placement Readiness Analytics (`/app/reports`)**: Tracks DSA Proficiency, Programming Ability, CS Fundamentals, Problem-Solving, Communication, HR Readiness, Project Explanation, and Interview Consistency; separates objectively measured results from AI qualitative feedback; shows Previous vs Current performance deltas; exports Readiness PDF reports.
- **Authentication & Privacy (`/login`, `/register`, `/forgot-password`, `/onboarding`, `/app/settings`)**: Scrypt password hashing, signed bearer + HttpOnly cookie sessions, password reset workflow, per-user data isolation, media consent controls, and password-confirmed permanent account deletion.

---

## Architecture & Tech Stack

- **Backend (`backend/` + `app.py`)**: Python 3.11+, Flask 3.1, SQLAlchemy 2.0 (SQLite locally; PostgreSQL / Supabase in production), OpenAI GPT + Whisper SDK, Gunicorn.
- **Frontend (`frontend/`)**: React 19, TypeScript, Vite 6, Tailwind CSS v4, React Router 7, CodeMirror 6, Lucide Icons, jsPDF.
- **Deployment**: Split **Vercel (Frontend)** + **Render/Railway (Flask API)** + **Managed PostgreSQL**. Flask also serves `frontend/dist/` directly for unified local and single-service runs. See [DEPLOYMENT.md](DEPLOYMENT.md) for complete setup and rollback instructions.

---

## Branding & Naming Direction

**PrepPilot AI** is retained as the active brand name and repository identity (`"Your next opportunity starts with preparation."`). If you later decide to rebrand commercially, strong candidate directions tailored for campus placements include **SkillRoute**, **Prepwise**, **Vervue**, or **Placely**—all compatible with the current editorial teal/ivory design system.

---

## Local Installation & Development

### 1. Backend Setup
```bash
pip install -r requirements.txt
cp .env.example .env
```
Fill in `SECRET_KEY` and `OPENAI_API_KEY` inside `.env` (and optional `JUDGE0_API_URL` / `PISTON_API_URL` for isolated Coding Lab execution).

Initialize or verify database tables:
```bash
python scripts/init_db.py
```

### 2. Frontend Setup & Production Build
```bash
cd frontend
npm install
npm run build
cd ..
```

### 3. Run Locally
Unified server (API + built frontend on `http://localhost:5000`):
```bash
python app.py
```

Or run live frontend hot-reload alongside Flask:
```bash
# Terminal 1
python app.py

# Terminal 2
cd frontend
npm run dev
```

---

## Environment Variables

Backend ([.env.example](.env.example)):
- `FLASK_ENV`, `FLASK_DEBUG`, `PORT`, `SECRET_KEY`
- `DATABASE_URL` (optional locally; defaults to `instance/preppilot.db`)
- `OPENAI_API_KEY`, `OPENAI_MODEL_FAST`, `OPENAI_MODEL_EVAL`, `OPENAI_TIMEOUT_SECONDS`
- `CORS_ORIGINS` (comma-separated allowed frontend origins)
- `CODE_EXECUTION_PROVIDER`, `JUDGE0_API_URL`, `JUDGE0_API_KEY`, `JUDGE0_API_HOST`, `PISTON_API_URL`, `CODE_EXEC_TIMEOUT_SECONDS`, `CODE_EXEC_MEMORY_KB`

Frontend ([frontend/.env.example](frontend/.env.example)):
- `VITE_API_BASE_URL` (leave empty for same-origin Flask; set to your Render/Railway backend URL on Vercel)
