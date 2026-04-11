# PrepPilot - AI Interview Practice Assistant

An AI-powered interview preparation tool that helps you practice and improve your interview skills with personalized feedback.

## 🎯 Features

- **AI-Generated Questions**: Get realistic interview questions for different roles
- **Audio & Video Recording**: Record your practice answers
- **Real-time Transcription**: Automatic speech-to-text using OpenAI Whisper
- **Intelligent Feedback**: AI-powered evaluation of your responses
- **Multi-format Support**: Practice with audio, video, or text answers
- **Dark Mode**: Comfortable UI with light and dark themes
- **Progress Tracking**: View your interview scores and improvements

## 🚀 Quick Start

### Prerequisites

1. **Python 3.8+** installed
2. **FFmpeg** installed (for video processing)
3. **OpenAI API Key** (get at https://platform.openai.com/api-keys)

### Installation

#### 1. Install FFmpeg

**Windows (Chocolatey):**
```bash
choco install ffmpeg -y
```

**Windows (Manual):**
- Download from: https://ffmpeg.org/download.html
- Extract to `C:\ffmpeg\`
- Add `C:\ffmpeg\bin` to system PATH

**Verify installation:**
```bash
ffmpeg -version
```

#### 2. Clone & Setup Project

```bash
cd "d:\btech studies personal\PrepPilot"
pip install -r requirements.txt
```

#### 3. Download ML Models

```bash
python download_face_api_models.py
```

This downloads face-api models (~50MB) for facial detection and expression analysis.

#### 4. Configure API Keys

Create a `.env` file in the project root:
```
OPENAI_API_KEY=your_api_key_here
GROQ_API_KEY=your_api_key_here
REPLICATE_API_TOKEN=your_token_here
```

### 5. Run the Application

```bash
python app.py
```

Open your browser: `http://localhost:5000`

## 💻 Usage

1. **Select Role & Difficulty**: Choose the job title and difficulty level
2. **Get Question**: Click "Generate Question" for an AI interview question
3. **Record Answer**: 
   - Audio: Click microphone icon and speak
   - Video: Allow camera access and record
   - Text: Type your answer directly
4. **Get Feedback**: AI evaluates your answer with:
   - Strengths analysis
   - Areas for improvement
   - Final score (1-10)
5. **Review Overall**: After multiple questions, get comprehensive feedback

## 📋 Project Structure

```
PrepPilot/
├── app.py                          # Main Flask application
├── download_face_api_models.py     # Model downloader script
├── requirements.txt                # Python dependencies
├── .env                            # API keys (create this)
├── static/
│   ├── css/
│   │   └── style.css              # Styling
│   └── models/                     # ML models (auto-downloaded)
├── templates/
│   ├── landing.html               # Home page
│   ├── index.html                 # Interview page
│   └── results.html               # Results page
└── uploads/                        # Generated videos (auto-created)
```

## 🔧 API Routes

| Route | Method | Purpose |
|-------|--------|---------|
| `/` | GET | Landing page |
| `/interview` | GET | Interview interface |
| `/generate` | POST | Generate AI question |
| `/evaluate_audio` | POST | Evaluate audio answer |
| `/evaluate_video` | POST | Evaluate video answer |
| `/evaluate_text` | POST | Evaluate text answer |
| `/overall_feedback` | POST | Get comprehensive feedback |
| `/generate_presenter_video` | POST | Generate lip-synced video |

## 📦 Dependencies

- **flask**: Web framework
- **openai**: AI API client (GPT-4, Whisper, TTS)
- **python-dotenv**: Environment variable management
- **requests**: HTTP client
- **gunicorn**: Production WSGI server

## 🐛 Troubleshooting

### FFmpeg Not Found
```bash
# Verify FFmpeg is in PATH
where ffmpeg

# Add to PATH manually if needed (Windows)
setx PATH "%PATH%;C:\ffmpeg\bin"
```

### Models Not Downloading
```bash
# If download_face_api_models.py fails, download manually from CDN:
# https://unpkg.com/face-api.js@0.22.2/weights/
# Save files to: static/models/
```

### API Key Errors
- Verify `.env` file exists in project root
- Check API keys are valid at:
  - OpenAI: https://platform.openai.com/api-keys
  - Groq: https://console.groq.com

### Out of Memory (torch/heavy packages)
- If you removed `torch` and still get issues, clear pip cache:
```bash
pip cache purge
pip install -r requirements.txt --no-cache-dir
```

## 🎓 Interview Tips

1. **Listen carefully** to the AI question before answering
2. **Structure your response**: Problem → Approach → Solution
3. **Use examples** from your experience
4. **Practice regularly** to see improvements
5. **Review feedback** to target weak areas

## 📄 License

See LICENSE file for details.

## 👨‍💻 Developer Notes

- **Video Processing**: Uses FFmpeg for audio-video syncing
- **Speech Recognition**: OpenAI Whisper for accurate transcription
- **AI Evaluation**: GPT-4 for deep content analysis
- **Models**: Face-api.js for expression detection
- **Frontend**: Tailwind CSS + Vanilla JS (no frameworks)

## 🤝 Contributing

Feel free to submit issues and pull requests!

---

**Happy interviewing! 🚀**
