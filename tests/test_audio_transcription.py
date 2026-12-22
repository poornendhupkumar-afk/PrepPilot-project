import io
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import httpx
from openai import BadRequestError
from backend import create_app
from backend.services.media_service import (
    MAX_TRANSCRIPTION_BYTES,
    detect_media_format,
)


def _make_webm_bytes(size: int = 256) -> bytes:
    header = b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\xf7\x81\x01\x42\xf2\x81\x04\x42\xf3\x81\x08\x42\x82\x84webm"
    return header + b"\x00" * max(0, size - len(header))


def _make_mkv_bytes(size: int = 256) -> bytes:
    header = b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\x82\x88matroska"
    return header + b"\x00" * max(0, size - len(header))


def _make_wav_bytes(size: int = 256) -> bytes:
    header = b"RIFF\x24\x01\x00\x00WAVEfmt \x10\x00\x00\x00"
    return header + b"\x00" * max(0, size - len(header))


def _make_ogg_bytes(size: int = 256) -> bytes:
    header = b"OggS\x00\x02\x00\x00\x00\x00\x00\x00\x00\x00"
    return header + b"\x00" * max(0, size - len(header))


def _make_flac_bytes(size: int = 256) -> bytes:
    header = b"fLaC\x00\x00\x00\x22\x10\x00\x10\x00"
    return header + b"\x00" * max(0, size - len(header))


def _make_mp4_bytes(brand: bytes = b"isom", size: int = 256) -> bytes:
    header = b"\x00\x00\x00\x18ftyp" + brand + b"\x00\x00\x02\x00" + brand
    return header + b"\x00" * max(0, size - len(header))


def _make_mp3_bytes(size: int = 256) -> bytes:
    header = b"ID3\x03\x00\x00\x00\x00\x00\x20"
    return header + b"\x00" * max(0, size - len(header))


def _make_adts_aac_bytes(size: int = 256) -> bytes:
    header = b"\xff\xf1\x50\x80\x02\x1f\xfc"
    return header + b"\x00" * max(0, size - len(header))


class AudioTranscriptionTests(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(self.db_fd)
        self.app = create_app(
            {
                "TESTING": True,
                "DATABASE_URL": f"sqlite:///{self.db_path}",
                "SECRET_KEY": "test-secret-key-for-audio-transcription-tests",
                "OPENAI_API_KEY": "sk-test-never-expose-this-secret-value-12345",
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        if os.path.exists(self.db_path):
            try:
                os.unlink(self.db_path)
            except OSError:
                pass

    def _mock_openai_client(self, transcript_text: str = "I used indexing to optimize SQL queries."):
        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.return_value = transcript_text
        mock_choice = MagicMock()
        mock_choice.message.content = (
            '{"score": 8, "rubric": {"Relevance & Accuracy": 8, "Technical Depth": 8, '
            '"Structure & Clarity": 8, "Communication": 8}, "strengths": ["Clear reasoning"], '
            '"improvements": ["Add metrics"], "presentationNotes": ["Balanced pace"], '
            '"summary": "Strong concise response."}'
        )
        mock_chat_resp = MagicMock()
        mock_chat_resp.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_chat_resp
        return mock_client

    def test_detect_media_format_supported_containers(self):
        self.assertEqual(
            detect_media_format(_make_webm_bytes(), ".webm", "audio/webm;codecs=opus"),
            (".webm", "audio/webm"),
        )
        self.assertEqual(
            detect_media_format(_make_webm_bytes(), ".webm", "video/webm;codecs=vp8,opus"),
            (".webm", "video/webm"),
        )
        self.assertEqual(
            detect_media_format(_make_mp4_bytes(b"isom"), ".mp4", "audio/mp4"),
            (".mp4", "audio/mp4"),
        )
        self.assertEqual(
            detect_media_format(_make_mp4_bytes(b"M4A "), ".m4a", "audio/x-m4a"),
            (".m4a", "audio/mp4"),
        )
        self.assertEqual(
            detect_media_format(_make_ogg_bytes(), ".ogg", "audio/ogg;codecs=opus"),
            (".ogg", "audio/ogg"),
        )
        self.assertEqual(
            detect_media_format(_make_ogg_bytes(), ".oga", "audio/ogg"),
            (".oga", "audio/ogg"),
        )
        self.assertEqual(
            detect_media_format(_make_wav_bytes(), ".wav", "audio/wav"),
            (".wav", "audio/wav"),
        )
        self.assertEqual(
            detect_media_format(_make_flac_bytes(), ".flac", "audio/flac"),
            (".flac", "audio/flac"),
        )
        self.assertEqual(
            detect_media_format(_make_mp3_bytes(), ".mp3", "audio/mpeg"),
            (".mp3", "audio/mpeg"),
        )

    def test_detect_media_format_rejects_unsupported_and_renamed_bytes(self):
        self.assertIsNone(detect_media_format(b"plain text disguised as webm" * 4, ".webm", "audio/webm"))
        self.assertIsNone(detect_media_format(_make_mkv_bytes(), ".webm", "video/webm"))
        self.assertIsNone(detect_media_format(_make_mp4_bytes(b"qt  "), ".mov", "video/quicktime"))
        self.assertIsNone(detect_media_format(_make_mp4_bytes(b"3gp4"), ".3gp", "audio/3gpp"))
        self.assertIsNone(detect_media_format(_make_adts_aac_bytes(), ".aac", "audio/aac"))
        self.assertIsNone(detect_media_format(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, ".webm", "audio/webm"))

    def test_supported_audio_formats_sent_with_matching_filename_and_mime(self):
        cases = [
            ("answer_1.webm", _make_webm_bytes(), "audio/webm;codecs=opus", "recording.webm", "audio/webm"),
            ("answer_2.mp4", _make_mp4_bytes(b"isom"), "audio/mp4", "recording.mp4", "audio/mp4"),
            ("answer_3.m4a", _make_mp4_bytes(b"M4A "), "audio/x-m4a", "recording.m4a", "audio/mp4"),
            ("answer_4.ogg", _make_ogg_bytes(), "audio/ogg;codecs=opus", "recording.ogg", "audio/ogg"),
            ("answer_5.wav", _make_wav_bytes(), "audio/wav", "recording.wav", "audio/wav"),
            ("answer_6.flac", _make_flac_bytes(), "audio/flac", "recording.flac", "audio/flac"),
            ("answer_7.mp3", _make_mp3_bytes(), "audio/mpeg", "recording.mp3", "audio/mpeg"),
            ("answer_safari.webm", _make_mp4_bytes(b"isom"), "audio/webm", "recording.mp4", "audio/mp4"),
        ]

        for upload_name, payload, upload_mime, expected_name, expected_mime in cases:
            with self.subTest(upload_name=upload_name):
                mock_client = self._mock_openai_client()
                captured_tmp_paths: list[str] = []

                def _capture_create(**kwargs):
                    file_tuple = kwargs["file"]
                    self.assertIsInstance(file_tuple, tuple)
                    self.assertEqual(file_tuple[0], expected_name)
                    self.assertEqual(file_tuple[2], expected_mime)
                    captured_tmp_paths.append(file_tuple[1].name)
                    return "I used B-tree indexing to reduce query latency."

                mock_client.audio.transcriptions.create.side_effect = _capture_create

                with patch("backend.services.ai_service.get_openai_client", return_value=mock_client):
                    resp = self.client.post(
                        "/api/v1/interviews/evaluate/audio",
                        data={
                            "audio": (io.BytesIO(payload), upload_name, upload_mime),
                            "question": "Explain database indexing.",
                            "role": "Backend Developer",
                            "category": "technical",
                            "duration_seconds": "12",
                        },
                        content_type="multipart/form-data",
                    )

                self.assertEqual(resp.status_code, 200, resp.get_json())
                body = resp.get_json()
                self.assertEqual(body["status"], "success")
                self.assertIn("B-tree indexing", body["transcript"])
                self.assertEqual(len(captured_tmp_paths), 1)
                self.assertFalse(os.path.exists(captured_tmp_paths[0]))

    def test_video_webm_endpoint_transcribes_and_cleans_up_temp_file(self):
        mock_client = self._mock_openai_client()
        captured_paths: list[str] = []

        def _capture_create(**kwargs):
            file_tuple = kwargs["file"]
            self.assertEqual(file_tuple[0], "recording.webm")
            self.assertEqual(file_tuple[2], "video/webm")
            captured_paths.append(file_tuple[1].name)
            return "My project uses Flask and PostgreSQL."

        mock_client.audio.transcriptions.create.side_effect = _capture_create

        with patch("backend.services.ai_service.get_openai_client", return_value=mock_client):
            resp = self.client.post(
                "/api/v1/interviews/evaluate/video",
                data={
                    "video": (io.BytesIO(_make_webm_bytes()), "answer_1.webm", "video/webm;codecs=vp8,opus"),
                    "question": "Explain your backend stack.",
                    "role": "Software Developer",
                    "category": "technical",
                },
                content_type="multipart/form-data",
            )

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(captured_paths), 1)
        self.assertFalse(os.path.exists(captured_paths[0]))

    def test_invalid_empty_and_unsupported_uploads_rejected_without_calling_openai(self):
        invalid_cases = [
            ("empty.webm", b"", "audio/webm", "empty"),
            ("tiny.webm", b"\x1a\x45\xdf\xa3\x00\x01", "audio/webm", "too short"),
            ("renamed_text.webm", b"not actually audio bytes " * 10, "audio/webm", "unsupported"),
            ("disguised.mkv", _make_mkv_bytes(), "video/x-matroska", "unsupported"),
            ("quicktime.mov", _make_mp4_bytes(b"qt  "), "video/quicktime", "unsupported"),
            ("raw.aac", _make_adts_aac_bytes(), "audio/aac", "unsupported"),
        ]

        mock_client = self._mock_openai_client()
        with patch("backend.services.ai_service.get_openai_client", return_value=mock_client):
            missing_resp = self.client.post("/api/v1/interviews/evaluate/audio", data={})
            self.assertEqual(missing_resp.status_code, 400)

            for fname, payload, mime, expected_substr in invalid_cases:
                with self.subTest(fname=fname):
                    resp = self.client.post(
                        "/api/v1/interviews/evaluate/audio",
                        data={
                            "audio": (io.BytesIO(payload), fname, mime),
                            "question": "Tell me about yourself.",
                        },
                        content_type="multipart/form-data",
                    )
                    self.assertEqual(resp.status_code, 400)
                    body = resp.get_json()
                    self.assertIn(expected_substr, body["message"].lower())

        mock_client.audio.transcriptions.create.assert_not_called()

    def test_oversized_upload_rejected_before_openai(self):
        oversized = _make_webm_bytes(size=64) + b"\x00" * (MAX_TRANSCRIPTION_BYTES + 1)
        mock_client = self._mock_openai_client()
        with patch("backend.services.ai_service.get_openai_client", return_value=mock_client):
            resp = self.client.post(
                "/api/v1/interviews/evaluate/audio",
                data={
                    "audio": (io.BytesIO(oversized), "huge.webm", "audio/webm"),
                    "question": "Describe your system design.",
                },
                content_type="multipart/form-data",
            )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("25 mb", resp.get_json()["message"].lower())
        mock_client.audio.transcriptions.create.assert_not_called()

    def test_openai_bad_request_cleans_up_temp_file_and_never_leaks_api_key(self):
        mock_client = self._mock_openai_client()
        captured_paths: list[str] = []

        def _raise_bad_request(**kwargs):
            captured_paths.append(kwargs["file"][1].name)
            req = httpx.Request("POST", "https://api.openai.com/v1/audio/transcriptions")
            res = httpx.Response(400, request=req)
            raise BadRequestError(
                "Invalid file format for key sk-test-never-expose-this-secret-value-12345",
                response=res,
                body={"error": {"message": "Invalid file format"}},
            )

        mock_client.audio.transcriptions.create.side_effect = _raise_bad_request

        with patch("backend.services.ai_service.get_openai_client", return_value=mock_client):
            resp = self.client.post(
                "/api/v1/interviews/evaluate/audio",
                data={
                    "audio": (io.BytesIO(_make_webm_bytes()), "corrupt_stream.webm", "audio/webm"),
                    "question": "Explain REST APIs.",
                },
                content_type="multipart/form-data",
            )

        self.assertEqual(resp.status_code, 400)
        body = resp.get_json()
        self.assertNotIn("sk-test-never-expose", body["message"])
        self.assertIn("could not be transcribed", body["message"].lower())
        self.assertEqual(len(captured_paths), 1)
        self.assertFalse(os.path.exists(captured_paths[0]))


if __name__ == "__main__":
    unittest.main()
