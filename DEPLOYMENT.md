# PrepPilot AI — Production Deployment & Migration Guide

This guide covers deploying PrepPilot AI using the recommended split architecture:
- **Frontend (`frontend/`)** on **Vercel** (global CDN, SPA routing, preview deployments).
- **Backend API (`backend/` + `app.py`)** on **Render** or **Railway** (persistent Gunicorn Flask server for Whisper uploads, GPT calls, and optional FFmpeg jobs).
- **Database** on **Managed PostgreSQL** (Supabase PostgreSQL or Render PostgreSQL).

---

## 1. Why Split Vercel (Frontend) + Render/Railway (Flask Backend)

| Concern | Vercel Python Serverless | Render / Railway Persistent Flask (`gunicorn`) |
| --- | --- | --- |
| Request Payload Limit | 4.5 MB cap (breaks WebM video/audio uploads) | Up to `MAX_UPLOAD_MB` (default 100 MB) |
| Request Duration | Short serverless execution limit | 120s Gunicorn timeout for Whisper + GPT evaluation |
| Media / FFmpeg Jobs | Fragile binary bundling | Native support |
| Frontend Delivery | Global Edge CDN, instant GitHub PR previews | Slower static delivery |

---

## 2. Environment Variables Reference

### Backend — Required in Production (`FLASK_ENV=production`)
| Variable | Purpose |
| --- | --- |
| `FLASK_ENV` | Set to `production`. Enables strict `SECRET_KEY` guard and secure cookies. |
| `SECRET_KEY` | Strong random signing secret (>= 24 characters). Production startup is intentionally blocked if missing or left as the dev default. |
| `DATABASE_URL` | PostgreSQL connection string (`postgresql://...` or `postgres://...`, auto-normalized by `backend/database.py`). |
| `OPENAI_API_KEY` | Server-side OpenAI key for GPT question generation, rubric evaluations, AI Coach, and Whisper audio/video transcription. |
| `CORS_ORIGINS` | Comma-separated allowed frontend URLs (e.g. `https://preppilot.vercel.app,https://preppilot.in`). Trailing slashes are stripped automatically. |

### Backend — Optional / Feature-Specific
| Variable | Default | Purpose |
| --- | --- | --- |
| `FLASK_DEBUG` | `false` | Keep `false` in production. |
| `PORT` | `5000` | Injected automatically by Render/Railway. |
| `OPENAI_MODEL_FAST` | `gpt-4o-mini` | Model for question generation and fast parsing. |
| `OPENAI_MODEL_EVAL` | `gpt-4o-mini` | Model for interview & project defence rubric evaluation. |
| `OPENAI_TIMEOUT_SECONDS` | `45` | Per-request timeout for OpenAI API calls. |
| `TOKEN_MAX_AGE_SECONDS` | `604800` | Signed session token lifetime (7 days). |
| `MAX_UPLOAD_MB` | `100` | Max upload size for audio/video recordings. |
| `CODE_EXECUTION_PROVIDER` | `auto` | `judge0`, `piston`, `docker`, or `auto`. Student code is **never** executed on the Flask host. |
| `JUDGE0_API_URL` | *(empty)* | Base URL for Judge0 CE or RapidAPI Judge0. |
| `JUDGE0_API_KEY` | *(empty)* | Judge0 auth token or RapidAPI key. |
| `JUDGE0_API_HOST` | *(empty)* | Set when using RapidAPI Judge0 (`X-RapidAPI-Host`). |
| `PISTON_API_URL` | `https://emkc.org/api/v2/piston` | Piston isolated execution endpoint (self-hosted or managed). |
| `CODE_EXEC_TIMEOUT_SECONDS` | `5` | Per-test execution CPU time limit. |
| `CODE_EXEC_MEMORY_KB` | `131072` | Per-test memory limit (128 MB). |
| `RESEND_API_KEY` | *(empty)* | Resend API key for production password reset emails. If unset in production, reset requests honestly return HTTP `503`. |
| `MAIL_FROM_EMAIL` | *(empty)* | Verified sender email address for Resend (e.g. `PrepPilot <no-reply@yourdomain.com>`). |
| `APP_BASE_URL` | *(empty)* | Public frontend URL included inside password reset emails. |

### Frontend (`frontend/` on Vercel)
| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | Full HTTPS URL of your deployed Flask backend (e.g. `https://preppilot-api.onrender.com`). Leave empty only when Flask serves `frontend/dist` on the same origin. |

---

## 3. Database Initialization & PostgreSQL Migration

1. Provision a managed PostgreSQL database (Supabase PostgreSQL or Render Postgres) and copy its connection URI:
   ```text
   postgresql://postgres:<password>@db.<project>.supabase.co:5432/postgres
   ```
2. Install dependencies (`psycopg2-binary>=2.9.9` is included in `requirements.txt`) and run the idempotent initializer:
   ```bash
   DATABASE_URL="postgresql://..." SECRET_KEY="<your-32-char-secret>" python scripts/init_db.py
   ```
3. `init_db()` idempotently creates all **19 tables** (`activity_logs`, `coding_drafts`, `coding_submissions`, `colleges`, `drive_enrollments`, `hr_stories`, `interview_answers`, `interview_sessions`, `password_reset_tokens`, `placement_drives`, `project_defence_sessions`, `project_records`, `question_reports`, `quiz_attempts`, `resume_records`, `roadmap_tasks`, `study_roadmaps`, `user_profiles`, `users`) with foreign keys and cascade deletes, and applies safe column checks (`_ensure_schema_columns`) on existing databases.
4. For future multi-developer schema changes beyond initial launch, adopt Alembic migrations against the same SQLAlchemy `Base.metadata`.

---

## 4. Backend Deployment (Render / Railway)

Keep the existing legacy deployment (`https://preppilot-wimz.onrender.com/`) operational until the new deployment passes all checks.

1. Connect the GitHub repo on Render (or import [render.yaml](render.yaml)).
2. Verify build/start settings:
   - **Runtime**: Python `3.11.11` (configured in `runtime.txt` and `render.yaml`)
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120`
   - **Health Check Path**: `/api/v1/health`
3. Set all required production environment variables from Section 2.
4. Probe `GET https://<your-backend>/api/v1/health` and confirm:
   - `"status": "ok"`
   - `"database": "connected"`
   - `"aiConfigured": true`
   - `"emailConfigured": true` (if Resend is configured)
   - `"codeExecution": { "configured": true, ... }`

---

## 5. Frontend Deployment (Vercel)

1. Import the GitHub repository in the Vercel dashboard.
2. Configure Project Settings:
   - **Root Directory**: `frontend`
   - **Framework Preset**: `Vite`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
3. Set Environment Variable (Production & Preview):
   - `VITE_API_BASE_URL=https://<your-backend>.onrender.com`
4. [frontend/vercel.json](frontend/vercel.json) automatically applies SPA rewrites (`/(.*) -> /index.html`) and security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
5. Add your resulting Vercel production URL (and any custom domain) to the backend's `CORS_ORIGINS` env var and redeploy/restart the backend.

---

## 6. Pre-Cutover Verification Checklist

Complete every item against the live Vercel + Backend deployment before retiring the legacy URL:

- [ ] Registration, login, refresh persistence, logout, and account deletion work across origins.
- [ ] Password reset sends email (when `RESEND_API_KEY` + `MAIL_FROM_EMAIL` are set) and updates password.
- [ ] Onboarding profile and interview sessions persist across a backend redeploy on PostgreSQL.
- [ ] Mock Interview works in Text, Audio (Whisper), and Video modes and exports PDF reports.
- [ ] Coding Lab runs Sample Tests and Hidden Tests via Judge0/Piston (confirming isolated execution).
- [ ] Technical Preparation quizzes grade accurately and update Readiness Analytics.
- [ ] Resume Analyzer parses uploaded PDF resumes and computes JD skill gaps.
- [ ] Project Defence Simulator runs a full panel and saves a Readiness Report.
- [ ] Adaptive Roadmap generates tasks and persists completion state.
- [ ] Campus Drives enforce coordinator RBAC (`403` for students) and show zero private student transcripts.
- [ ] Mobile (`390px`), tablet (`768px`), and desktop (`1280px`) layouts have zero horizontal overflow.

---

## 7. Rollback Procedure

The original hackathon baseline is preserved in Git:
- **Tag**: `checkpoint-v0-original` (commit `71ea5a0`)
- **Branch**: `backup/pre-transformation`

To roll back immediately:
1. Keep the legacy Render service live during cutover and repoint public links/DNS back to it if needed.
2. Use Vercel/Render one-click deployment rollback to return to the previous healthy build.
3. To inspect or restore the original pre-transformation code in Git:
   ```bash
   git checkout checkpoint-v0-original
   ```
