import os
import logging
from google import genai
from google.genai import types

_client = None


def get_client():
    """Create the Gemini client lazily so a missing key doesn't break import."""
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set. Add it to the .env file.")
        _client = genai.Client(api_key=api_key)
    return _client

def generate_summary_stream(transcript_text: str, summary_language: str = "English"):
    """
    Streams a summary using Gemini 3.5 Flash-Lite.
    """
    prompt = f"""
    Summarize the following video transcript in {summary_language}.
    Format: a one or two sentence overview, then the key points as a short bulleted list
    (use **bold** for key terms). Use Markdown, no headings deeper than "##".

    Transcript:
    {transcript_text}
    """

    try:
        stream = get_client().models.generate_content_stream(
            model="models/gemini-3.5-flash-lite",
            contents=prompt,
        )

        for chunk in stream:
            if chunk.text:
                yield chunk.text

    except Exception:
        logging.exception("Gemini streaming failed")
        raise


def generate_video_summary_stream(video_url: str, summary_language: str = "English"):
    """
    Streams a summary by giving Gemini the YouTube URL directly.
    Used when a video has no usable transcript; Gemini analyzes the audio and visuals.
    Works for public videos only.
    """
    contents = types.Content(
        parts=[
            types.Part(file_data=types.FileData(file_uri=video_url)),
            types.Part(
                text=(
                    f"Summarize this video in {summary_language}. "
                    "Format: a one or two sentence overview, then the key points as a short bulleted list "
                    "(use **bold** for key terms). Use Markdown, no headings deeper than \"##\"."
                )
            ),
        ]
    )

    try:
        stream = get_client().models.generate_content_stream(
            model="models/gemini-3.5-flash-lite",
            contents=contents,
        )
        for chunk in stream:
            if chunk.text:
                yield chunk.text
    except Exception:
        logging.exception("Gemini video streaming failed")
        raise
