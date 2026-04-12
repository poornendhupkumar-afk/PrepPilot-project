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

# Create required directories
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
        
        prompt = f"""INTERVIEW ANSWER EVALUATION
Question: {question}
Candidate's Answer: {transcript}

Evaluate using FAIR and BALANCED criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent, no relevant content
3-4: Vague, mostly irrelevant, minimal understanding shown
5-6: Basic response, somewhat relevant, lacks depth but shows some understanding
7-8: Good response, relevant, well-structured, solid understanding demonstrated
9-10: Excellent response, demonstrates expertise, clear thinking, comprehensive answer

Evaluate:
- Relevance to the question (0-10)
- Technical accuracy and depth (0-10)
- Clarity and structure (0-10)
- Grammar and language proficiency (0-10)
- Professionalism (0-10)

Format exactly as:

Strengths:
- List 1-2 positive aspects of the response
- If answer is poor: Focus on any salvageable elements

Areas for Improvement:
- 2-3 specific suggestions for enhancement
- Be constructive and helpful

Quality Assessment:
- 1-2 sentences on overall content quality and relevance

Final Score: X/10
- Justify score based on above criteria
- Be fair: good answers should score 7-10, poor answers 1-4

No markdown symbols. Plain text only."""
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=400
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
                prompt = f"""VIDEO INTERVIEW ANSWER EVALUATION
Question: {question}
Candidate's Spoken Content: {transcript}

Evaluate using FAIR and BALANCED criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent, no relevant content
3-4: Vague, mostly irrelevant, minimal understanding shown
5-6: Basic response, somewhat relevant, lacks depth but shows some understanding
7-8: Good response, relevant, well-structured, solid understanding demonstrated
9-10: Excellent response, demonstrates expertise, clear communication, comprehensive answer

Evaluate BOTH content and delivery:
- Relevance and accuracy (0-10)
- Depth of understanding (0-10)
- Communication clarity (0-10)
- Grammar and language proficiency (0-10)
- Confidence and professionalism (0-10)

Format exactly as:

Content Quality:
- 1-2 points on the substance of the answer
- Focus on what was said, not how

Delivery Quality:
- 1-2 points on communication effectiveness
- Note confidence, clarity, pacing

Areas for Development:
- 2-3 specific improvements for content and delivery

Quality Assessment:
- 1-2 sentences on overall performance

Final Score: X/10
- Justify based on combined content and delivery
- Be fair: good answers should score 7-10, poor answers 1-4

No markdown. Plain text."""
        else:
            prompt = f"""INTERVIEW ANSWER EVALUATION
Question: {question}
Candidate's Answer: {transcript}

Evaluate using FAIR and BALANCED criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent, no relevant content
3-4: Vague, mostly irrelevant, minimal understanding shown
5-6: Basic response, somewhat relevant, lacks depth but shows some understanding
7-8: Good response, relevant, well-structured, solid understanding demonstrated
9-10: Excellent response, demonstrates expertise, clear thinking, comprehensive answer

Analyze:
- Relevance to question (0-10)
- Technical accuracy (0-10)
- Clarity and structure (0-10)
- Grammar and language proficiency (0-10)
- Professionalism (0-10)

Format exactly as:

Strengths:
- List 1-2 positive aspects of the response
- Focus on what was done well

Areas for Improvement:
- 2-3 specific suggestions for enhancement
- Be constructive and helpful

Quality Assessment:
- 1-2 sentences on content relevance

Final Score: X/10
- Justify fairly based on above criteria
- Be fair: good answers should score 7-10, poor answers 1-4

No markdown. Plain text."""
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=400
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
    
    prompt = f"""VIDEO INTERVIEW ANSWER EVALUATION
Question: {question}
Spoken Content: {transcript}

Evaluate using FAIR and BALANCED criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent, no relevant content
3-4: Vague, mostly irrelevant, minimal understanding shown
5-6: Basic response, somewhat relevant, lacks depth but shows some understanding
7-8: Good response, relevant, well-structured, solid understanding demonstrated
9-10: Excellent response, demonstrates expertise, clear communication, comprehensive answer

Evaluate BOTH content and delivery:
- Relevance and accuracy (0-10)
- Depth of understanding (0-10)
- Communication clarity (0-10)
- Grammar and language proficiency (0-10)
- Confidence and professionalism (0-10)

Format exactly as:

Content Quality:
- 1-2 points on the substance of the answer
- Focus on what was said, not how

Delivery Quality:
- 1-2 points on communication effectiveness
- Note confidence, clarity, pacing

Areas for Development:
- 2-3 specific improvements for content and delivery

Quality Assessment:
- 1-2 sentences on overall performance

Final Score: X/10
- Justify based on combined content and delivery
- Be fair: good answers should score 7-10, poor answers 1-4

No markdown. Plain text."""
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.8,
        max_tokens=400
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
    prompt = f"""TEXT ANSWER EVALUATION
Question: {question}
Candidate's Answer: {answer}

Evaluate using FAIR and BALANCED criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent, no relevant content
3-4: Vague, mostly irrelevant, minimal understanding shown
5-6: Basic response, somewhat relevant, lacks depth but shows some understanding
7-8: Good response, relevant, well-structured, solid understanding demonstrated
9-10: Excellent response, demonstrates expertise, clear thinking, comprehensive answer

Analyze:
- Relevance (0-10)
- Technical accuracy (0-10)
- Structure and clarity (0-10)
- Grammar and language proficiency (0-10)
- Completeness (0-10)

Format exactly as:

Key Strengths:
- List 1-2 positive aspects of the response
- Focus on what was done well

Critical Gaps:
- 2-3 specific areas that need improvement
- Be constructive and specific

Quality Assessment:
- 1-2 sentences on content relevance to the question

Final Score: X/10
- Justify fairly based on above criteria
- Be fair: good answers should score 7-10, poor answers 1-4

No markdown. Plain text."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=400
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
    
    prompt = f"""COMPREHENSIVE INTERVIEW SUMMARY - BALANCED ASSESSMENT

Role: {role}
Individual Scores: {scores}
Average Score: {avg_score:.1f}/10

DETAILED RESPONSES:
{feedback_summary}

GUIDELINES FOR THIS ASSESSMENT:
1. Provide a fair and balanced evaluation based on actual performance
2. Recognize genuine strengths when they exist
3. Offer constructive feedback for improvement
4. Overall score should reflect the average of individual scores
5. If responses show understanding, acknowledge it appropriately

Generate a comprehensive final report:

OVERALL COMPETENCY ASSESSMENT:
- 2-3 sentences reflecting the candidate's actual performance level
- Acknowledge both strengths and areas needing work

Consistent Strengths:
- List key strengths demonstrated across responses
- If responses were poor, focus on any positive elements

Critical Areas for Development:
- 3-4 areas for improvement based on actual response patterns
- Be specific and actionable

INTERVIEW QUALITY SUMMARY:
- 2-3 sentences summarizing overall interview performance
- Reflect the quality shown in responses

Recommendations for Improvement:
- 2-3 concrete next steps for the candidate

Final Overall Score: X/10
RULE: Must closely match average individual scores.
If average is 1-2, overall should be 1-3.
If average is 3-4, overall should be 3-5.
If average is 5-6, overall should be 5-7.
If average is 7-8, overall should be 7-9.
If average is 9-10, overall should be 9-10.
Justify score based on performance shown.

No markdown. Direct, honest assessment."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=500
        )
        return jsonify({"feedback": response.choices[0].message.content.strip()})
    except:
        if avg_score < 3:
            return jsonify({"feedback": f"""OVERALL COMPETENCY ASSESSMENT:
The candidate provided responses that showed limited understanding of the interview topics. While there were attempts to answer, the responses lacked depth and relevance to the questions asked.

Consistent Strengths:
Some effort was made to respond to questions, showing willingness to participate in the interview process.

Critical Areas for Development:
1. Improve fundamental understanding of core concepts in {role} roles
2. Practice providing more specific and relevant examples
3. Work on structuring answers more clearly and comprehensively
4. Focus on directly addressing what the question is asking

INTERVIEW QUALITY SUMMARY:
This interview revealed foundational gaps in knowledge and communication skills that would benefit from additional preparation and practice.

Recommendations for Improvement:
1. Review basic concepts and terminology for {role} positions
2. Practice answering common interview questions with structured responses
3. Consider additional training or coursework to build knowledge base
4. Work with a mentor or coach to improve interview skills

Final Overall Score: {min(max(1, int(avg_score)), 10)}/10
Responses showed basic participation but lacked the depth and accuracy expected for {role} roles."""})
        else:
            return jsonify({"feedback": f"""OVERALL COMPETENCY ASSESSMENT:
The candidate demonstrated moderate understanding of {role} concepts with room for improvement in depth and specificity.

Consistent Strengths:
Good effort in responding to questions and basic understanding of key topics.

Critical Areas for Development:
1. Provide more detailed and specific examples
2. Demonstrate deeper technical knowledge
3. Improve answer structure and clarity
4. Show more confidence in responses

INTERVIEW QUALITY SUMMARY:
Solid foundation with clear opportunities for growth in technical depth and communication effectiveness.

Recommendations for Improvement:
1. Practice with more complex scenarios
2. Build confidence through additional experience
3. Focus on providing concrete examples
4. Work on answer organization and delivery

Final Overall Score: {min(max(1, int(avg_score)), 10)}/10
Good potential shown with clear areas for focused improvement."""})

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
        # Auto-detect ffmpeg from system PATH
        import shutil
        ffmpeg_path = shutil.which("ffmpeg")
        if not ffmpeg_path:
            return {"status": "error", "error": "FFmpeg not found in system PATH. Please install FFmpeg."}
        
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
        return {"status": "error", "error": "FFmpeg not found. Please install FFmpeg and add it to system PATH."}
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
    # Use the PORT environment variable if available (for deployment), otherwise default to 5000
    port = int(os.environ.get("PORT", 5000))
    # host="0.0.0.0" is required for deployment. 
    # Locally, simply access via 'http://localhost:5000' to maintain the Secure Context.
    app.run(host="0.0.0.0", port=port, debug=True)