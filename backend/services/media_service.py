import os
import shutil
import subprocess
import tempfile
import uuid
from flask import current_app
from backend.services.ai_service import get_openai_client


def merge_video_and_audio(video_path: str, audio_path: str, output_path: str) -> dict:
    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        return {
            "status": "error",
            "error": "FFmpeg not found in system PATH. Please install FFmpeg.",
        }

    cmd = [
        ffmpeg_path,
        "-i",
        video_path,
        "-i",
        audio_path,
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-shortest",
        "-y",
        output_path,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if os.path.exists(output_path) and os.path.getsize(output_path) > 10000:
            return {"status": "success", "path": output_path}
        err_msg = result.stderr[-200:] if result.stderr else "No output"
        return {"status": "error", "error": f"FFmpeg failed: {err_msg}"}
    except subprocess.TimeoutExpired:
        return {"status": "error", "error": "FFmpeg processing timed out"}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


def generate_presenter_video_file(question_text: str) -> tuple[dict, int]:
    base_video = current_app.config["BASE_INTERVIEWER_VIDEO"]
    if not os.path.exists(base_video):
        return {
            "status": "error",
            "message": f"Interviewer base video not found at {base_video}",
        }, 400

    client = get_openai_client()
    if client is None:
        return {
            "status": "error",
            "message": "OpenAI API key is not configured for TTS presenter generation.",
        }, 503

    audio_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp_audio:
            audio_path = tmp_audio.name

        speech_response = client.audio.speech.create(
            model="tts-1",
            voice="alloy",
            input=question_text,
            response_format="mp3",
        )
        with open(audio_path, "wb") as fh:
            fh.write(speech_response.content)

        output_filename = f"synced_{uuid.uuid4().hex}.mp4"
        output_path = os.path.join(current_app.config["UPLOAD_FOLDER"], output_filename)
        result = merge_video_and_audio(base_video, audio_path, output_path)
        if result["status"] == "success":
            return {
                "status": "success",
                "video_url": f"/videos/{output_filename}",
                "message": "Video generated successfully",
            }, 200
        return {
            "status": "error",
            "message": result.get("error", "Video processing failed"),
        }, 500
    except Exception as exc:
        return {"status": "error", "message": f"Video generation failed: {exc}"}, 500
    finally:
        if audio_path and os.path.exists(audio_path):
            try:
                os.unlink(audio_path)
            except OSError:
                pass
