<div align="center">

# YouTube Video Summarizer

Paste a YouTube link and get a clear summary in your language, powered by Google Gemini.

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-black.svg)](https://flask.palletsprojects.com/)
[![Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4.svg)](https://aistudio.google.com/)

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

## Architecture

The app is a small Flask server with no database. Nothing is stored between requests. The browser talks to four JSON endpoints, and the server talks to two outside services: YouTube (through `yt-dlp`) and the Gemini API.

```
                 ┌────────────────────────── Flask server ──────────────────────────┐
                 │                                                                  │
 Browser         │  routes/main.py              services/youtube.py                 │      YouTube
 (index.html) ───┼─ /get_transcripts ─────────► get_video_id()                      │
                 │                              yt-dlp extract_info() ──────────────┼────► metadata, caption lists
                 │  /transcript ──────────────► fetch_transcript()                  │
                 │                              yt-dlp + requests download ─────────┼────► caption file (VTT/JSON3)
                 │                              VTT/JSON3 parser → plain text       │
                 │                                                                  │      Gemini API
                 │  /summarize_stream ────────► services/gemini.py                  │
                 │  /summarize_video_stream ──► generate_summary_stream() ──────────┼────► text prompt
                 │                              generate_video_summary_stream() ────┼────► video URL prompt
                 └──────────────────────────────────────────────────────────────────┘
        ▲                                                   │
        └──────── streamed JSON lines (summary chunks) ─────┘
```

### Files and what they do

| File | Role |
|---|---|
| `app.py` | Creates the Flask app (app factory), loads `.env` with `python-dotenv`, warns if `GEMINI_API_KEY` is missing, registers the routes. |
| `routes/main.py` | The Flask blueprint. Validates requests, calls the services, and returns JSON or a stream. Contains no YouTube or Gemini logic. |
| `services/youtube.py` | Everything about YouTube: parsing links, downloading captions, cleaning caption text. |
| `services/gemini.py` | Everything about Gemini: the client, the prompts, and the streaming calls. |
| `templates/index.html` | The whole frontend: markup, CSS, and JavaScript in one file. |

### What each library does

| Library | Used for |
|---|---|
| `flask` | Web server, routing, and streaming responses (`stream_with_context`). |
| `yt-dlp` | Reads video information from YouTube without downloading the video: title, thumbnail, and the lists of available subtitles and auto captions, each with a download URL. |
| `requests` | Downloads the caption file from the URL that `yt-dlp` found. |
| `google-genai` | Official Gemini SDK. Sends prompts and receives the response in chunks. |
| `python-dotenv` | Reads `GEMINI_API_KEY` from `.env` into the environment. |
| Tailwind CSS (CDN) | Styling. |
| `marked` (CDN) | Turns Gemini's Markdown into HTML in the browser. |
| `DOMPurify` (CDN) | Removes anything unsafe from that HTML before it is shown. |
| Deno (optional) | JavaScript runtime that `yt-dlp` uses to read some YouTube data. |

### Request flow, step by step

**1. Find the video (`POST /get_transcripts`)**

1. `get_video_id()` accepts a full `youtube.com/watch?v=...` link, a `youtu.be/...` short link, or a bare 11-character ID. Anything else returns 400.
2. `yt-dlp` fetches the video's information with `skip_download` set, so no video file is downloaded.
3. The server builds the list of available transcripts from two fields in that information:
   - `subtitles`: transcripts uploaded by the creator. All languages are listed.
   - `automatic_captions`: YouTube's speech-to-text. YouTube lists about 160 machine-translated tracks here, so only the original-language track is kept (the `-orig` entry, or the video's own language). It is dropped if the creator already uploaded a transcript in that language.
4. The response contains the title, thumbnail, and the transcript list. The list is empty when the video has no captions at all. That is not an error.

**2. Get the transcript (`POST /transcript`)**

1. `fetch_transcript()` asks `yt-dlp` for the chosen language, with both uploaded and auto-generated subtitles allowed and the format set to `vtt/json3`.
2. `yt-dlp` returns a URL for that caption file. The server downloads it with `requests`.
3. The file is converted to plain text:
   - **VTT** (the usual format): timestamps, headers and inline timing tags such as `<00:00:10.440><c>` are removed. Auto captions repeat each line in rolling windows, so consecutive duplicate lines are dropped.
   - **JSON3** (fallback format): the text pieces are joined together.

**3. Summarize a transcript (`POST /summarize_stream`)**

1. The browser sends the transcript text and the summary language.
2. `generate_summary_stream()` builds a prompt that asks for a short overview followed by bulleted key points in Markdown, then calls `generate_content_stream` on `models/gemini-3.5-flash-lite`.
3. As Gemini produces text, each piece is sent to the browser as one line of JSON: `{"summary_chunk": "..."}`. If anything fails, a line like `{"error": "..."}` is sent instead.

The whole transcript is sent to Gemini in one prompt. The app does not split long transcripts.

**4. Summarize a video with no transcript (`POST /summarize_video_stream`)**

1. The browser sends only the link and the summary language.
2. `generate_video_summary_stream()` passes the YouTube URL to Gemini as a video input (`file_data`). Gemini reads the video itself, so it uses the audio and visuals instead of text.
3. The output stream has the same format as step 3.

This route works for public videos only.

**5. Showing the result (in `index.html`)**

1. The browser reads the response as a stream and splits it into lines. A partial line is kept until the rest arrives, so a JSON line is never parsed in half.
2. Each `summary_chunk` is added to the text received so far. The page converts it with `marked`, cleans it with `DOMPurify`, and redraws the summary, so the formatted text grows as it is generated.
3. If a line contains `error`, the page shows it as a message above the summary.

### Design decisions

- **Three sources, in order of cost.** Uploaded subtitles and auto captions only need a small text download. Direct video analysis uses many more Gemini tokens, so it is only the last resort.
- **Transcript endpoints are separate from summary endpoints.** The frontend can show the transcript and the summary independently, and each route has one job.
- **Streaming as JSON lines.** Each line is a complete JSON object, which is easy to parse in the browser while the response is still arriving.
- **Lazy Gemini client.** The client is created on first use. A missing key gives a clear error at that point instead of crashing the app on startup.
- **Sanitized output.** Model output is treated as untrusted. It goes through `DOMPurify` before it is added to the page.
- **Theme colors as CSS variables.** Light and dark themes are two sets of variables, so switching themes does not change any markup.

### Limits

- Nothing is cached. Every click fetches from YouTube and Gemini again.
- Very long transcripts are sent in a single prompt and could exceed the model's limits.
- Some videos have no downloadable captions (disabled by the creator, or blocked in your region). Those fall back to direct video analysis.
- Direct video analysis does not work for private or age-restricted videos.
- Flask runs in debug mode through `python app.py`. Use a production server for any real deployment.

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
└── README.md
```
