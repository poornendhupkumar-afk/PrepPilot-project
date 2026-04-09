from flask import Flask, render_template, request, jsonify, send_file
from dotenv import load_dotenv
from openai import OpenAI
import os
import tempfile
import re
import random
import threading
import uuid
import time
import subprocess
import shutil
from pathlib import Path

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = Flask(__name__)
app.secret_key = os.urandom(24)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Fixed path to the interviewer video (you'll provide this file)
BASE_INTERVIEWER_VIDEO = "base_interviewer_video.mp4"  # Place your HeyGen video here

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
        
        prompt = f"""CRITICAL INTERVIEW EVALUATION
Question: {question}
Candidate's Answer: {transcript}

Evaluate using STRICT criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent, no relevant content
3-4: Vague, mostly irrelevant, minimal understanding
5-6: Basic response, somewhat relevant, lacks depth
7-8: Good response, relevant, well-structured, solid understanding
9-10: Excellent response, demonstrates deep expertise, clear thinking

CRITICAL RULE: If answer is gibberish or off-topic, score 1-3. Never reward poor content with high scores.

Evaluate:
- Relevance to the question (0-10)
- Technical accuracy and depth (0-10)
- Clarity and structure (0-10)
- Professionalism (0-10)

Format exactly as:

Strengths:
- Maximum 2 points if any exist
- If answer is poor/off-topic: None - response was off-topic or incoherent

Areas for Improvement:
- 2-3 specific criticisms
- Be direct about gaps

Quality Assessment:
- 1-2 sentences on content relevance

Final Score: X/10
- Justify score based on above criteria
- Be strict: gibberish gets 1-3, not 7+

No markdown symbols. Plain text only."""
        response = client.chat.completions.create(
            model="gpt-4o",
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
            prompt = f"""CRITICAL VIDEO INTERVIEW EVALUATION
Question: {question}
Candidate's Spoken Content: {transcript}

Evaluate using STRICT criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent, no relevant content
3-4: Vague, mostly irrelevant, minimal understanding
5-6: Basic response, somewhat relevant, lacks delivery quality
7-8: Good response, relevant, well-structured, confident delivery
9-10: Excellent response, demonstrates expertise, clear communication

CRITICAL RULE: If answer is gibberish or off-topic, score 1-3. Never reward poor content.

Evaluate BOTH content and delivery:
- Relevance and accuracy (0-10)
- Depth of understanding (0-10)
- Communication clarity (0-10)
- Confidence and professionalism (0-10)

Format exactly as:

Content Quality:
- 1-2 points if on-topic and correct
- If off-topic or gibberish: None - response was incoherent

Delivery Quality:
- 1-2 points on communication
- Specific criticism if weak

Areas for Development:
- 2-3 specific improvements

Quality Assessment:
- 1-2 sentences on overall relevance

Final Score: X/10
- Justify based on content and delivery
- Be strict with poor responses

No markdown. Plain text."""
        else:
            prompt = f"""CRITICAL INTERVIEW EVALUATION
Question: {question}
Candidate's Answer: {transcript}

Evaluate using STRICT criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent
3-4: Vague, mostly irrelevant
5-6: Basic, somewhat relevant, lacks depth
7-8: Good, relevant, well-structured
9-10: Excellent, demonstrates expertise

CRITICAL RULE: If answer is gibberish or off-topic, score 1-3. Never reward poor content with high scores.

Analyze:
- Relevance to question (0-10)
- Technical accuracy (0-10)  
- Clarity and structure (0-10)
- Professionalism (0-10)

Format exactly as:

Strengths:
- Maximum 2 points if any exist
- If poor: None - response was off-topic or incoherent

Areas for Improvement:
- 2-3 specific criticisms
- Be direct about gaps

Quality Assessment:
- 1-2 sentences on content relevance

Final Score: X/10
- Justify strictly
- Gibberish gets 1-3, not 7+

No markdown. Plain text."""
        response = client.chat.completions.create(
            model="gpt-4o",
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
    
    prompt = f"""CRITICAL VIDEO INTERVIEW EVALUATION
Question: {question}
Spoken Content: {transcript}

Evaluate using STRICT criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent
3-4: Vague, mostly irrelevant, minimal understanding
5-6: Basic, somewhat relevant, lacks delivery quality
7-8: Good, relevant, well-structured, confident
9-10: Excellent, demonstrates expertise and clear communication

CRITICAL RULE: If answer is gibberish or off-topic, score 1-3.

Evaluate BOTH content and delivery:
- Relevance and accuracy (0-10)
- Depth of understanding (0-10)
- Communication clarity (0-10)
- Confidence and professionalism (0-10)

Format exactly as:

Content Quality:
- 1-2 points if on-topic
- If off-topic or gibberish: None - incoherent or irrelevant

Delivery Quality:
- 1-2 points on communication
- Specific feedback if weak

Areas for Development:
- 2-3 specific improvements

Quality Assessment:
- 1-2 sentences on overall performance

Final Score: X/10
- Justify based on combined content and delivery
- Be strict with poor responses

No markdown. Plain text."""
    response = client.chat.completions.create(
        model="gpt-4o",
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
    prompt = f"""CRITICAL TEXT ANSWER EVALUATION
Question: {question}
Candidate's Answer: {answer}

Evaluate using STRICT criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent
3-4: Vague, mostly irrelevant
5-6: Basic, somewhat relevant, lacks depth
7-8: Good, relevant, well-structured
9-10: Excellent, demonstrates expertise

CRITICAL RULE: If answer is gibberish or off-topic, score 1-3. Never give high scores for low quality.

Analyze:
- Relevance (0-10)
- Technical accuracy (0-10)
- Structure and clarity (0-10)
- Completeness (0-10)

Format exactly as:

Key Strengths:
- 2 points max if any exist
- If poor quality: None

Critical Gaps:
- 2-3 specific weaknesses
- Be direct about relevance issues

Quality Assessment:
- 1-2 sentences on content relevance to the question

Final Score: X/10
- Justify strictly
- Gibberish gets 1-3, not 7+

No markdown. Plain text."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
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
    
    # Build detailed summary including transcripts and individual feedback
    feedback_summary = ""
    scores = []
    import re
    
    for i, f in enumerate(feedbacks):
        question = f.get('question', '')[:50]
        transcript = f.get('transcript', '')[:150]
        individual_feedback = f.get('feedback', '')[:200]
        feedback_summary += f"\nQ{i+1}: {question}\nAnswer said: {transcript}\nAnalysis: {individual_feedback}\n"
        
        # Extract numeric score from feedback
        score_match = re.search(r'(\d+)/10', individual_feedback)
        if score_match:
            scores.append(int(score_match.group(1)))
    
    avg_score = sum(scores) / len(scores) if scores else 5
    
    prompt = f"""COMPREHENSIVE INTERVIEW SUMMARY - CRITICAL ASSESSMENT

Role: {role}
Individual Scores: {scores}
Average Score: {avg_score:.1f}/10

DETAILED RESPONSES:
{feedback_summary}

CRITICAL RULES FOR THIS ASSESSMENT:
1. If most individual scores are 1-3 (gibberish/off-topic), overall score MUST be 1-3
2. If individual scores are consistently low, do NOT create positive analysis
3. Never contradict individual poor scores with "showed understanding" phrasing
4. If candidate gave same/similar answer to all questions, flag this
5. Overall score must align with average of individual scores

Generate STRICT final report:

OVERALL COMPETENCY ASSESSMENT:
- 2-3 sentences reflecting ACTUAL performance
- If scores are 1-3: State explicitly that responses were incoherent or off-topic
- Do not hallucinate strengths not demonstrated in responses

Consistent Strengths:
- List ONLY if clearly demonstrated in transcripts
- If majority of answers were gibberish/incoherent: Write "None - responses were largely incoherent"

Critical Areas for Development:
- 3-4 areas based on actual transcript quality
- Be specific about what was missing or wrong

INTERVIEW QUALITY SUMMARY:
- 2-3 sentences matching individual score patterns
- If low scores: state this clearly

Recommendations for Improvement:
- 2-3 concrete next steps

Final Overall Score: X/10
RULE: Must closely match average individual scores.
If average is 1-2, overall MUST be 1-3.
If average is 3-4, overall MUST be 3-5.
Never deviate more than 1 point from average.
Justify score strictly based on performance shown.

No markdown. Direct, honest assessment."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500
        )
        return jsonify({"feedback": response.choices[0].message.content.strip()})
    except:
        if avg_score < 3:
            return jsonify({"feedback": f"""OVERALL COMPETENCY ASSESSMENT:
The candidate provided largely incoherent or off-topic responses throughout the interview. Responses did not demonstrate understanding of key {role} competencies.

Consistent Strengths:
None - responses were largely incoherent or off-topic.

Critical Areas for Development:
1. Fundamentally improve answer relevance and coherence
2. Demonstrate basic understanding of technical concepts
3. Practice listening to and directly addressing questions
4. Build foundational knowledge in core competencies

INTERVIEW QUALITY SUMMARY:
This interview demonstrated critical issues with coherence and relevance. Most answers were off-topic or difficult to parse, indicating substantial preparation needed.

Recommendations for Improvement:
1. Review job description and prepare relevant examples
2. Practice common interview questions with structured responses
3. Consider coaching before next interview

Final Overall Score: 1/10
Responses were primarily incoherent or not substantive."""})
        else:
            return jsonify({"feedback": f"Final Overall Score: {min(max(1, int(avg_score)), 10)}/10"})

@app.route("/generate_presenter_video", methods=["POST"])
def generate_presenter_video():
    """Generate AI presenter video by lip-syncing the base interviewer video to question audio using FFmpeg"""
    
    if not os.path.exists(BASE_INTERVIEWER_VIDEO):
        return jsonify({"status": "error", "message": f"Interviewer video not found at {BASE_INTERVIEWER_VIDEO}"}), 400
    
    data = request.json
    question = data.get("text", "")
    
    if not question:
        return jsonify({"status": "error", "message": "No question provided"}), 400
    
    try:
        print(f"[VIDEO GEN] Starting video generation for: {question[:50]}...")
        
        # Step 1: Generate audio for the question using TTS
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as audio_file:
            audio_path = audio_file.name
        
        print(f"[VIDEO GEN] Generating TTS audio to: {audio_path}")
        response = client.audio.speech.create(
            model="tts-1",
            voice="alloy",
            input=question,
            response_format="mp3"
        )
        
        with open(audio_path, "wb") as f:
            f.write(response.content)
        print(f"[VIDEO GEN] Audio file size: {os.path.getsize(audio_path)} bytes")
        
        # Step 2: Merge video with audio using FFmpeg
        output_video_path = os.path.join(
            app.config['UPLOAD_FOLDER'], 
            f"synced_{uuid.uuid4()}.mp4"
        )
        
        print(f"[VIDEO GEN] Calling FFmpeg to merge video + audio")
        result = apply_wav2lip(BASE_INTERVIEWER_VIDEO, audio_path, output_video_path)
        
        if result["status"] == "success":
            print(f"[VIDEO GEN] Success! Video saved to: {output_video_path}")
            return jsonify({
                "status": "success", 
                "video_url": f"/videos/{os.path.basename(output_video_path)}",
                "message": "Video generated successfully"
            })
        else:
            print(f"[VIDEO GEN] Failed: {result.get('error')}")
            return jsonify({"status": "error", "message": result.get("error", "Video processing failed")}), 500
            
    except Exception as e:
        print(f"[VIDEO GEN] Exception: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": f"Video generation failed: {str(e)}"}), 500

def apply_wav2lip(video_path, audio_path, output_path):
    """Combine video with audio using FFmpeg"""
    try:
        # Use full path to ffmpeg.exe
        ffmpeg_path = r"C:\ProgramData\chocolatey\bin\ffmpeg.exe"
        
        cmd = [
            ffmpeg_path,
            "-i", video_path,
            "-i", audio_path,
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            "-y",
            output_path
        ]
        
        print(f"[FFMPEG] Running: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        print(f"[FFMPEG] Return code: {result.returncode}")
        if result.stdout:
            print(f"[FFMPEG] STDOUT: {result.stdout[:300]}")
        if result.stderr:
            print(f"[FFMPEG] STDERR: {result.stderr[:300]}")
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 10000:
            print(f"[FFMPEG] Success! Size: {os.path.getsize(output_path)} bytes")
            return {"status": "success", "path": output_path}
        else:
            err_msg = result.stderr[-200:] if result.stderr else "No output"
            return {"status": "error", "error": f"FFmpeg failed: {err_msg}"}
            
    except subprocess.TimeoutExpired:
        return {"status": "error", "error": "FFmpeg processing timed out"}
    except FileNotFoundError as e:
        return {"status": "error", "error": f"FFmpeg not found at {ffmpeg_path}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}

@app.route("/videos/<filename>")
def serve_video(filename):
    """Serve generated lip-synced videos"""
    try:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(filepath):
            return send_file(filepath, mimetype="video/mp4")
        else:
            return "Video not found", 404
    except Exception as e:
        return str(e), 500

if __name__ == "__main__":
    app.run(debug=True)