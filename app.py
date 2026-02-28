from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from openai import OpenAI
import os
import tempfile
import re
import random
import threading
import uuid
import time

app = Flask(__name__)

@app.route("/")
def home():
    return "App is running!"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = Flask(__name__)
app.secret_key = os.urandom(24)

# In-memory store for background analysis results
analysis_results = {}

@app.route("/")
def landing():
    return render_template("landing.html")

@app.route("/interview")
def interview():
    return render_template("index.html")

@app.route("/generate", methods=["POST"])
def generate():
    data = request.json
    role = data.get("role", "Software Developer")
    difficulty = data.get("difficulty", "any")
    used_questions = data.get("usedQuestions", [])
    
    # Create prompt to avoid duplicates
    used_str = " | ".join([q[:30] + "..." for q in used_questions[-3:]])  # Last 3 questions
    prompt = f"""Senior {role} interviewer. Generate ONE COMPLETELY NEW interview question DIFFERENT from: {used_str}

Must sound natural: "Can you walk me through...", "How would you approach...", "Tell me about..."

Return ONLY the question text. No markdown, quotes, bullets, asterisks, or numbering."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.9,  # Higher for variety
            max_tokens=70
        )
        
        question = re.sub(r'^\W+|\W+$', '', response.choices[0].message.content.strip())
        question = re.sub(r'[\*#"\'"]', '', question).strip()
        
        return jsonify({"response": question})
    except:
        fallback_questions = {
            "Software Developer": ["How would you optimize a slow API endpoint?", "Walk me through your testing strategy.", "Describe your deployment process."],
            "Data Analyst": ["How do you handle missing data?", "Explain a complex analysis to executives.", "What metrics matter most for our business?"],
            "Frontend Developer": ["How do you optimize page load speed?", "Walk through building a responsive navbar.", "Explain React component lifecycle."],
            "Teacher": ["How do you engage reluctant learners?", "Describe your classroom management approach.", "How do you assess student progress?"]
        }
        fallback = random.choice(fallback_questions.get(role, fallback_questions["Software Developer"]))
        return jsonify({"response": fallback})

@app.route("/evaluate_audio", methods=["POST"])
def evaluate_audio():
    try:
        audio_file = request.files.get('audio')
        question = request.form.get('question', '')
        
        if not audio_file:
            return jsonify({"status": "error", "message": "No audio"}), 400
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp:
            audio_file.save(tmp.name)
            path = tmp.name
        
        try:
            with open(path, "rb") as f:
                transcript = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=f,
                    response_format="text",
                    language="en"
                )
        finally:
            os.unlink(path)
        
        prompt = f"""INTERVIEW FEEDBACK
Question: {question}
Answer: {transcript}

Provide clean, professional feedback with an honest performance score.

Strengths:
- Bullet 1
- Bullet 2

Areas for Improvement:
- Bullet 1
- Bullet 2

Assign a numeric score out of 10 (e.g. "Score: 7/10") based on clarity, relevance, and professionalism.

No markdown symbols (*, **, #). Plain professional text only."""
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=350
        )
        
        feedback = response.choices[0].message.content.strip()
        return jsonify({
            "status": "success",
            "feedback": feedback,
            "transcript": transcript
        })
        
    except Exception as e:
        return jsonify({"status": "error", "message": "Analysis failed"})


def _run_full_analysis(job_id, question, transcript, mode='audio'):
    try:
        if mode == 'video':
            prompt = f"""VIDEO INTERVIEW FEEDBACK
Question: {question}
Spoken Content: {transcript}

Evaluate content and delivery (confidence, clarity, eye contact). Provide an honest numeric score.

Strengths:
- Content strength
- Delivery strength

Areas for Improvement:
- Content area
- Delivery area

Assign a score out of 10 (e.g. "Score: 8/10") reflecting both content and presentation.

Clean professional text. No markdown (*, **, #)."""
        else:
            prompt = f"""INTERVIEW FEEDBACK
Question: {question}
Answer: {transcript}

Provide clean, professional feedback with an honest performance score.

Strengths:
- Bullet 1
- Bullet 2

Areas for Improvement:
- Bullet 1
- Bullet 2

Assign a numeric score out of 10 (e.g. "Score: 7/10") based on clarity, relevance, and professionalism.

No markdown symbols (*, **, #). Plain professional text only."""
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=350
        )
        feedback = response.choices[0].message.content.strip()
        analysis_results[job_id] = {"status": "done", "feedback": feedback, "transcript": transcript}
    except Exception as e:
        analysis_results[job_id] = {"status": "error", "message": str(e), "transcript": transcript}


@app.route('/analysis_result/<job_id>', methods=['GET'])
def analysis_result(job_id):
    return jsonify(analysis_results.get(job_id, {"status": "pending"}))


@app.route('/evaluate_audio_quick', methods=['POST'])
def evaluate_audio_quick():
    try:
        audio_file = request.files.get('audio')
        question = request.form.get('question', '')
        if not audio_file:
            return jsonify({"status": "error", "message": "No audio"}), 400

        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp:
            audio_file.save(tmp.name)
            path = tmp.name

        try:
            with open(path, "rb") as f:
                transcript = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=f,
                    response_format="text",
                    language="en"
                )
        finally:
            os.unlink(path)

        # quick heuristics
        words = len(re.findall(r"\w+", transcript))
        fillers = len(re.findall(r"\b(um|uh|like|you know|so)\b", transcript, flags=re.IGNORECASE))
        quick_feedback = f"Quick: {words} words detected • Fillers: {fillers} • Full professional feedback is being generated and will be available shortly."

        job_id = str(uuid.uuid4())
        analysis_results[job_id] = {"status": "pending"}
        thread = threading.Thread(target=_run_full_analysis, args=(job_id, question, transcript, 'audio'))
        thread.start()

        return jsonify({"status": "queued", "job_id": job_id, "quick_feedback": quick_feedback, "transcript": transcript})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})


@app.route('/evaluate_video_quick', methods=['POST'])
def evaluate_video_quick():
    video_file = request.files.get('video') or request.files.get('audio')
    question = request.form.get('question', '')
    if not video_file:
        return jsonify({"status": "error", "message": "No video"}), 400

    with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp:
        video_file.save(tmp.name)
        path = tmp.name

    try:
        with open(path, "rb") as f:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                response_format="text",
                language="en"
            )
    finally:
        os.unlink(path)

    words = len(re.findall(r"\w+", transcript))
    fillers = len(re.findall(r"\b(um|uh|like|you know|so)\b", transcript, flags=re.IGNORECASE))
    quick_feedback = f"Quick: {words} words detected • Fillers: {fillers} • Full professional feedback is being generated and will be available shortly."

    job_id = str(uuid.uuid4())
    analysis_results[job_id] = {"status": "pending"}
    thread = threading.Thread(target=_run_full_analysis, args=(job_id, question, transcript, 'video'))
    thread.start()

    return jsonify({"status": "queued", "job_id": job_id, "quick_feedback": quick_feedback, "transcript": transcript})

@app.route("/evaluate_video", methods=["POST"])
def evaluate_video():
    # Same as audio but mention video delivery
    video_file = request.files.get('video') or request.files.get('audio')
    question = request.form.get('question', '')
    
    if not video_file:
        return jsonify({"status": "error", "message": "No video"}), 400
    
    with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp:
        video_file.save(tmp.name)
        path = tmp.name
    
    try:
        with open(path, "rb") as f:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                response_format="text",
                language="en"
            )
    finally:
        os.unlink(path)
    
    prompt = f"""VIDEO INTERVIEW FEEDBACK
Question: {question}
Spoken Content: {transcript}

Evaluate content and delivery (confidence, clarity, eye contact). Provide an honest numeric score.

Strengths:
- Content strength
- Delivery strength

Areas for Improvement:
- Content area
- Delivery area

Assign a score out of 10 (e.g. "Score: 8/10") reflecting both content and presentation.

Clean professional text. No markdown (*, **, #)."""
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=350
    )
    
    return jsonify({
        "status": "success",
        "feedback": response.choices[0].message.content.strip(),
        "transcript": transcript
    })

@app.route("/evaluate_text", methods=["POST"])
def evaluate_text():
    data = request.json
    question = data.get("question", "")
    answer = data.get("answer", "")
    prompt = f"""INTERVIEW FEEDBACK
Question: {question}
Answer: {answer}

Provide clean, professional feedback with an honest performance score.

Strengths:
- Bullet 1
- Bullet 2

Areas for Improvement:
- Bullet 1
- Bullet 2

Assign a numeric score out of 10 (e.g. "Score: 7/10") based on clarity, relevance, and professionalism.

No markdown symbols (*, **, #). Plain professional text only."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=350
        )
        feedback = response.choices[0].message.content.strip()
        return jsonify({"status": "success", "feedback": feedback})
    except Exception as e:
        return jsonify({"status": "error", "message": "Analysis failed"})

@app.route("/overall_feedback", methods=["POST"])
def overall_feedback():
    data = request.json
    role = data.get("role", "Professional")
    feedbacks = data.get("feedbacks", [])
    
    feedback_summary = "\n".join([f"Q{i+1}: {f.get('question', '')[:40]}... Score mentioned" for i, f in enumerate(feedbacks)])
    
    prompt = f"""PROFESSIONAL INTERVIEW SUMMARY for {role}

Interview Performance:
{feedback_summary}

Generate clean final report with an overall numeric score.

Overall Strengths:
• Point 1
• Point 2

Key Areas for Improvement:
• Point 1
• Point 2

Provide a final score out of 10 (e.g. "Final Score: 8/10").

Recommendations:
• Action 1
• Action 2

Clean professional format. NO markdown symbols (*, **, #). Plain text only."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=450
        )
        return jsonify({"feedback": response.choices[0].message.content.strip()})
    except:
        return jsonify({"feedback": """Overall Strengths:
• Completed full interview process
• Clear communication demonstrated

Final Score: 8/10

Recommendations:
• Practice with different question types
• Record and review your responses"""})

if __name__ == "__main__":
    app.run(debug=True)