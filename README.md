<div align="center">

# YouTube Video Summarizer

Paste a YouTube link and get a clear summary in your language, powered by Google Gemini.

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-black.svg)](https://flask.palletsprojects.com/)
[![Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4.svg)](https://aistudio.google.com/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

</div>

---

## Features

- **Works with or without a transcript.** The app uses uploaded subtitles first, then YouTube's auto-generated captions. If the video has neither, Gemini analyzes the video directly.
- **Streaming summaries** that appear as they are generated, rendered as formatted Markdown (bullets, bold text, headings).
- **Summary language of your choice:** same as the transcript (default), English, German, French, Spanish, Japanese or Korean.
- **Readable language names** such as "Brazilian Portuguese" instead of `pt-BR`.
- **Light and dark themes.** The page follows your system setting, and the toggle saves your choice.
- **Copy button** and a collapsible view of the full transcript.

## How it works

1. Paste a YouTube URL or video ID and click **Find video**.
2. Pick the transcript language and the summary language.
3. Click **Summarize**.

| Video has | What the app does |
|---|---|
| Uploaded subtitles | Fetches the transcript and summarizes the text |
| Only auto-generated captions | Fetches the original-language auto captions and summarizes the text |
| No captions | Sends the video URL to Gemini, which summarizes from the audio and visuals |

Direct video analysis works for public videos only. Long videos use more of your Gemini quota than transcript summaries.

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| AI | Google Gemini (`google-genai` SDK), model `models/gemini-3.5-flash-lite` |
| Frontend | HTML, Tailwind CSS (CDN), vanilla JavaScript, `marked` + `DOMPurify` (CDN) |
| Transcripts | `yt-dlp` |

The model name is set in `services/gemini.py`. The frontend loads Tailwind, `marked` and `DOMPurify` from a CDN, so the page needs an internet connection.

## Setup

**Requirements:** Python 3.11+, a [Gemini API key](https://aistudio.google.com/), and optionally [Deno](https://deno.com/) (see the note below).

```bash
git clone https://github.com/adhvaith267/yt-video-summarizer.git
cd yt-video-summarizer

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root. Do not put quotes around the key:

```env
GEMINI_API_KEY=your_key_here
```

**Deno (recommended):** `yt-dlp` uses a JavaScript runtime to read YouTube. Without Deno it prints a warning and some formats may be missing. See [deno.com](https://deno.com/) for installation.

## Run

```bash
python app.py
```

Open http://localhost:5000. To use another port, set `PORT`, for example `PORT=5001 python app.py`.

`app.py` starts Flask in debug mode, which is meant for development. For production, use a WSGI server such as Gunicorn or Waitress.

## API

| Endpoint | Body | Returns |
|---|---|---|
| `POST /get_transcripts` | `{url}` | Title, thumbnail and the available transcripts (empty list if none) |
| `POST /transcript` | `{url, language_code}` | `{transcript}` as plain text |
| `POST /summarize_stream` | `{text, summary_language}` | Streamed JSON lines: `{"summary_chunk": "..."}` or `{"error": "..."}` |
| `POST /summarize_video_stream` | `{url, summary_language}` | Same stream format, for videos without a transcript |

## Project structure

```
├── app.py                 # Flask app factory and entry point
├── routes/
│   └── main.py            # Page and API routes
├── services/
│   ├── gemini.py          # Gemini client and summary streaming
│   └── youtube.py         # URL parsing and transcript fetching (yt-dlp)
├── templates/
│   └── index.html         # Frontend (HTML, CSS and JavaScript)
├── requirements.txt
├── CONTRIBUTING.md
└── README.md
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).
