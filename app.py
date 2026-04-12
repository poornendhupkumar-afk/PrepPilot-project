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
    
    # Define difficulty constraints for the AI
    diff_guidelines = {
        "Easy": "Focus on fundamental concepts, basic definitions, and entry-level terminology.",
        "Medium": "Focus on practical applications, situational scenarios, and mid-level problem solving.",
        "Hard": "Focus on advanced architecture, system design, complex edge cases, and senior-level optimization/strategy.",
        "any": "Focus on a balanced mix of technical and situational concepts."
    }
    
    # Provide context of what has already been asked
    used_context = " | ".join(used_questions) if used_questions else "None"
    
    prompt = f"""Act as a Senior {role} Interviewer.
Difficulty Level: {difficulty}
Guideline: {diff_guidelines.get(difficulty, diff_guidelines['any'])}

Task: Generate ONE unique and realistic interview question. 
CRITICAL: The question must be COMPLETELY DIFFERENT in topic and theme from these previous questions: [{used_context}].

Variety Instruction: Randomly choose between technical, situational, or behavioral categories. Ensure it sounds like a natural conversation. 
Return ONLY the question text. No quotes, no markdown, no numbering."""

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

BEHAVIORAL & EQ ANALYSIS:
Rate the following parameters (0-100%) and provide exactly two lines of analysis for each, concluding if the trait is "Good Enough" or "Needs Improvement" based on vocal confidence and linguistic markers:
1. Confidence
2. Nervousness
3. Interest
4. Engagement
5. Emotional Intelligence (EQ)
6. Energy Level
7. Stress Level

SCORING:
- Relevance to the question (0-10)
- Technical accuracy and depth (0-10)
- Clarity and structure (0-10)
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


def _run_full_analysis(job_id, question, transcript, mode='audio', non_verbal=''):
    try:
        if mode == 'video':
            prompt = f"""VIDEO INTERVIEW ANSWER EVALUATION
Question: {question}
Candidate's Spoken Content: {transcript}
Non-verbal Signals (Facial Tracking): {non_verbal}

Evaluate using FAIR and BALANCED criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent, no relevant content
3-4: Vague, mostly irrelevant, minimal understanding shown
5-6: Basic response, somewhat relevant, lacks depth but shows some understanding
7-8: Good response, relevant, well-structured, solid understanding demonstrated
9-10: Excellent response, demonstrates expertise, clear communication, comprehensive answer

DETAILED BEHAVIORAL ANALYSIS:
Using the provided Non-verbal signals, rate the following parameters (0-100%) and provide exactly two lines of analysis for each. 
CRITICAL JUDGMENT RULE: Mark as "Good Enough" if Positive traits (Confidence, Interest, Engagement, EQ, Energy) are > 45% OR if Negative traits (Nervousness, Stress) are < 25%. 
Note: A high 'Neutral' percentage (>60%) indicates high professional composure and focus; it is a STRENGTH, not a lack of interest.

1. Confidence: Percentage and 2-line assessment.
2. Nervousness: Percentage and 2-line assessment.
3. Interest: Percentage and 2-line assessment.
4. Engagement: Percentage and 2-line assessment.
5. Emotional Intelligence (EQ): Percentage and 2-line assessment.
6. Energy Level: Percentage and 2-line assessment.
7. Stress Level: Percentage and 2-line assessment.

SCORING:
- Content Relevance & Accuracy (0-10)
- Communication Clarity (0-10)
- Emotional Intelligence & Engagement (0-10)
- Confidence Level (0-10)
- Professionalism (0-10)

Format exactly as:

Content Quality:
- 1-2 points on the substance of the answer
- Focus on what was said, not how

Delivery Quality:
- Provide the Behavioral Ratings (0-100%) for all 7 parameters.
- For each parameter, include the required two-line qualitative assessment.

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

BEHAVIORAL & EQ ANALYSIS:
Rate the following parameters (0-100%) and provide exactly two lines of analysis for each (Good Enough / Needs Improvement) based on vocal confidence and clarity:
1. Confidence, 2. Nervousness, 3. Interest, 4. Engagement, 5. EQ, 6. Energy Level, 7. Stress Level.

SCORING:
- Relevance to question (0-10)
- Technical accuracy (0-10)
- Clarity and structure (0-10)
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
    non_verbal = request.form.get('non_verbal', 'No visual data provided')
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
    thread = threading.Thread(target=_run_full_analysis, args=(job_id, question, transcript, 'video', non_verbal))
    thread.start()

    return jsonify({"status": "queued", "job_id": job_id, "quick_feedback": quick_feedback, "transcript": transcript})

@app.route("/evaluate_video", methods=["POST"])
def evaluate_video():
    # Same as audio but mention video delivery
    video_file = request.files.get('video') or request.files.get('audio')
    question = request.form.get('question', '')
    non_verbal = request.form.get('non_verbal', 'No visual data provided')
    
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
Non-verbal Data: {non_verbal}

Evaluate using FAIR and BALANCED criteria:

SCORING RUBRIC:
0-2: Off-topic, gibberish, incoherent, no relevant content
3-4: Vague, mostly irrelevant, minimal understanding shown
5-6: Basic response, somewhat relevant, lacks depth but shows some understanding
7-8: Good response, relevant, well-structured, solid understanding demonstrated
9-10: Excellent response, demonstrates expertise, clear communication, comprehensive answer

DETAILED BEHAVIORAL ANALYSIS:
Rate the following parameters (0-100%) and provide exactly two lines of analysis for each, concluding if the trait is "Good Enough" or "Needs Improvement".
JUDGMENT THRESHOLD: Mark "Good Enough" if Positive traits are > 45% or Negative traits are < 25%. 
A dominant 'Neutral' state is a sign of stability and professional presence.
1. Confidence
2. Nervousness
3. Interest
4. Engagement
5. Emotional Intelligence (EQ)
6. Energy Level
7. Stress Level
Justify your findings using the Non-verbal Data percentages.

Format exactly as:

Content Quality:
- 1-2 points on the substance of the answer
- Focus on what was said, not how

Delivery Quality:
- List the 7 Behavioral Ratings (0-100%).
- For each, provide the two-line assessment (Good Enough / Needs Improvement).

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
    mode = data.get("mode", "audio")
    
    # Build detailed summary including transcripts and individual feedback
    feedback_summary = ""
    scores = []
    
    for i, f in enumerate(feedbacks):
        question = f.get('question', '')
        transcript = f.get('transcript', '')
        individual_feedback = f.get('feedback', '')
        feedback_summary += f"\n--- Question {i+1} ---\nQ: {question}\nAnswer: {transcript}\nAnalysis: {individual_feedback}\n"
        
        # Extract numeric score from feedback
        score_matches = re.findall(r'(\d+)/10', individual_feedback)
        if score_matches:
            # Take the last match as it's usually the 'Final Score'
            scores.append(int(score_matches[-1]))
    
    avg_score = sum(scores) / len(scores) if scores else 5
    rounded_score = int(round(avg_score))

    if mode == "text":
        report_structure = """1. OVERALL COMPETENCY ASSESSMENT: 2-3 sentences on technical/content performance.
2. CONSISTENT STRENGTHS: Bullet points of key performance wins.
3. CRITICAL AREAS FOR DEVELOPMENT: Bullet points of specific growth areas.
4. INTERVIEW QUALITY SUMMARY: 2-3 sentences of concluding thoughts.
5. RECOMMENDATIONS: 2-3 actionable next steps.
6. Final Overall Score: {rounded_score}/10"""
        behavioral_instruction = "This is a TEXT ONLY interview. You are STRICTLY FORBIDDEN from including a 'BEHAVIORAL & EQ PROFILE' section or mentioning any non-verbal signals (confidence, stress, energy, etc.). Use only the 6 sections listed in the REPORT STRUCTURE."
    else:
        report_structure = f"""1. OVERALL COMPETENCY ASSESSMENT: 2-3 sentences on technical/content performance.
2. BEHAVIORAL & EQ PROFILE: Aggregate 0-100% ratings for Confidence, Nervousness, Interest, Engagement, EQ, Energy, and Stress based on non-verbal data. Provide exactly 2 lines for each stating 'Good Enough' or 'Needs Improvement'.
3. CONSISTENT STRENGTHS: Bullet points of key performance wins.
4. CRITICAL AREAS FOR DEVELOPMENT: Bullet points of specific growth areas.
5. INTERVIEW QUALITY SUMMARY: 2-3 sentences of concluding thoughts.
6. RECOMMENDATIONS: 2-3 actionable next steps.
7. Final Overall Score: {rounded_score}/10"""
        behavioral_instruction = "Summarize the candidate's confidence and engagement levels based on non-verbal data provided."

    prompt = f"""You are a professional hiring manager. Create a final interview summary report.

ROLE: {role}
INTERVIEW MODE: {mode}
INDIVIDUAL PERFORMANCE DATA:
{feedback_summary}

MATHEMATICAL SCORE REQUIREMENT:
Individual scores average to {avg_score:.1f}/10.
You MUST output the 'Final Overall Score' as EXACTLY {rounded_score}/10.

REPORT STRUCTURE:
{report_structure}

STRICT RULES:
- {behavioral_instruction}
- DO NOT create any sections or headers that are not explicitly listed in the REPORT STRUCTURE above.
- The Final Overall Score MUST BE {rounded_score}/10.
- No markdown symbols. Plain text only."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=600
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