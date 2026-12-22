import os
import shutil
import subprocess
import tempfile
import uuid
from flask import current_app

SUPPORTED_TRANSCRIPTION_EXTENSIONS = (
    ".flac",
    ".m4a",
    ".mp3",
    ".mp4",
    ".mpeg",
    ".mpga",
    ".oga",
    ".ogg",
    ".wav",
    ".webm",
)
SUPPORTED_FORMATS_LABEL = ", ".join(ext.lstrip(".") for ext in SUPPORTED_TRANSCRIPTION_EXTENSIONS)
MIN_TRANSCRIPTION_BYTES = 64
MAX_TRANSCRIPTION_BYTES = 25 * 1024 * 1024

_MP4_ALLOWED_BRANDS = {
    b"isom",
    b"iso2",
    b"iso4",
    b"iso5",
    b"iso6",
    b"mp41",
    b"mp42",
    b"avc1",
    b"dash",
    b"msnv",
    b"f4v ",
}
_M4A_BRANDS = {b"M4A ", b"M4B ", b"M4P "}


def normalize_mime_type(raw_mime: str | None) -> str:
    if not raw_mime:
        return ""
    return raw_mime.split(";", 1)[0].strip().lower()


def detect_media_format(
    header: bytes,
    declared_ext: str = "",
    declared_mime: str = "",
) -> tuple[str, str] | None:
    if not header or len(header) < 12:
        return None

    ext = (declared_ext or "").strip().lower()
    mime = normalize_mime_type(declared_mime)

    if header[:4] == b"\x1a\x45\xdf\xa3":
        probe = header[:64].lower()
        if b"matroska" in probe and b"webm" not in probe:
            return None
        if b"webm" in probe or ext == ".webm" or mime in ("audio/webm", "video/webm"):
            resolved_mime = "video/webm" if mime == "video/webm" else "audio/webm"
            return ".webm", resolved_mime
        return None

    if header[:4] == b"RIFF" and header[8:12] == b"WAVE":
        return ".wav", "audio/wav"

    if header[:4] == b"fLaC":
        return ".flac", "audio/flac"

    if header[:4] == b"OggS":
        resolved_ext = ".oga" if ext == ".oga" else ".ogg"
        return resolved_ext, "audio/ogg"

    if header[4:8] == b"ftyp":
        brand = header[8:12]
        if brand == b"qt  " or brand.lower().startswith(b"3gp"):
            return None
        if brand in _M4A_BRANDS:
            return ".m4a", "audio/mp4"
        if brand in _MP4_ALLOWED_BRANDS:
            if ext == ".m4a" or mime in ("audio/m4a", "audio/x-m4a"):
                return ".m4a", "audio/mp4"
            resolved_mime = "video/mp4" if mime == "video/mp4" else "audio/mp4"
            return ".mp4", resolved_mime
        return None

    if header[:3] == b"ID3":
        resolved_ext = ext if ext in (".mp3", ".mpga", ".mpeg") else ".mp3"
        return resolved_ext, "audio/mpeg"

    if header[0] == 0xFF and (header[1] & 0xE0) == 0xE0 and (header[1] & 0x06) != 0x00:
        resolved_ext = ext if ext in (".mp3", ".mpga", ".mpeg") else ".mp3"
        return resolved_ext, "audio/mpeg"

    if header[:4] == b"\x00\x00\x01\xba" and (ext == ".mpeg" or mime in ("audio/mpeg", "video/mpeg")):
        return ".mpeg", "audio/mpeg"

    return None


def cleanup_temp_file(file_path: str | None) -> None:
    if not file_path:
        return
    if os.path.exists(file_path):
        try:
            os.unlink(file_path)
        except OSError:
            pass


def save_validated_media_upload(file_storage) -> tuple[dict | None, str | None]:
    raw_filename = (getattr(file_storage, "filename", None) or "").strip()
    declared_ext = os.path.splitext(raw_filename)[1].lower()
    declared_mime = normalize_mime_type(
        getattr(file_storage, "mimetype", None) or getattr(file_storage, "content_type", None)
    )

    stream = getattr(file_storage, "stream", None)
    if stream is None:
        return None, "Uploaded recording stream is missing or unreadable."

    try:
        if hasattr(stream, "seek"):
            stream.seek(0)
        chunks: list[bytes] = []
        total_bytes = 0
        while True:
            chunk = stream.read(65536)
            if not chunk:
                break
            total_bytes += len(chunk)
            if total_bytes > MAX_TRANSCRIPTION_BYTES:
                return (
                    None,
                    "Recording exceeds the 25 MB transcription limit. Please record a shorter answer.",
                )
            chunks.append(chunk)
    except Exception:
        return None, "Failed to read the uploaded audio recording. Please try again."

    if total_bytes == 0:
        return None, "Audio recording is empty. Please speak into your microphone and record again."

    raw_bytes = b"".join(chunks)
    if total_bytes < MIN_TRANSCRIPTION_BYTES:
        return (
            None,
            "Audio recording is too short or incomplete to transcribe. Please record for at least 1-2 seconds.",
        )

    detected = detect_media_format(raw_bytes[:64], declared_ext=declared_ext, declared_mime=declared_mime)
    if detected is None:
        return (
            None,
            f"Unsupported or invalid audio file format. Supported formats: {SUPPORTED_FORMATS_LABEL}.",
        )

    resolved_ext, resolved_mime = detected
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=resolved_ext) as tmp:
            tmp_path = tmp.name
            tmp.write(raw_bytes)
        return (
            {
                "path": tmp_path,
                "filename": f"recording{resolved_ext}",
                "extension": resolved_ext,
                "mime_type": resolved_mime,
                "size": total_bytes,
            },
            None,
        )
    except Exception:
        cleanup_temp_file(tmp_path)
        return None, "Failed to buffer the uploaded recording for transcription."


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
    from backend.services.ai_service import get_openai_client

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
