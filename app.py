"""Streamlit interface for YouTube captions and local video guides."""

import os

import streamlit as st
from dotenv import load_dotenv

from guide import (
    GuideError, ffmpeg_binary, generate_guide, local_video_transcript,
    youtube_captions, youtube_video_id,
)

st.set_page_config(page_title="Video to Guide", page_icon="🎬", layout="centered")
load_dotenv()


@st.cache_resource(show_spinner="Loading the local speech model…")
def load_speech_model():
    """Download/load Whisper only when a local video needs transcription."""
    from transformers import pipeline
    return pipeline("automatic-speech-recognition", model="openai/whisper-tiny")


st.title("🎬 Video to Guide")
st.write("Turn YouTube captions or a local video's speech into a structured, downloadable guide.")
source = st.radio("Choose a source", ["YouTube link", "Local video"], horizontal=True)

video_url = ""
video_file = None
if source == "YouTube link":
    video_url = st.text_input("YouTube video URL", placeholder="https://www.youtube.com/watch?v=…")
    st.caption("Uses available captions, including auto-generated captions. Videos without accessible captions need a local upload.")
    source_key = (source, video_url.strip())
else:
    video_file = st.file_uploader("Upload a video", type=["mp4", "mov", "avi", "mkv"],
                                  help="Up to 250 MB and 45 minutes. Audio is processed locally.")
    st.caption("Local transcription uses Whisper Tiny on this computer. Large videos can take several minutes.")
    source_key = (source, video_file.name, video_file.size) if video_file else (source, None)

model_name = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash"
api_key = os.getenv("GEMINI_API_KEY", "").strip()
if not api_key:
    st.info("Set GEMINI_API_KEY in your environment or a local .env file to generate a guide.")

ready = bool(video_url.strip()) if source == "YouTube link" else video_file is not None
if st.button("Create guide", type="primary", disabled=not ready or not api_key):
    st.session_state.pop("guide_result", None)
    try:
        if source == "YouTube link":
            video_id = youtube_video_id(video_url)
            with st.spinner("Fetching video captions…"):
                transcript = youtube_captions(video_id)
        else:
            executable = ffmpeg_binary()
            def transcribe(path, **options):
                return load_speech_model()(path, **options)
            with st.spinner("Extracting and transcribing audio…"):
                transcript = local_video_transcript(video_file, transcribe, ffmpeg=executable)

        from google import genai
        with st.spinner("Writing your guide…"):
            with genai.Client(api_key=api_key) as client:
                guide = generate_guide(transcript, client, model_name)
        st.session_state["guide_result"] = (source_key, transcript, guide)
    except GuideError as exc:
        st.error(str(exc))
    except Exception:
        st.error("The guide could not be created. Check the configured model, API access, and connection.")

result = st.session_state.get("guide_result")
if result and result[0] == source_key:
    _, transcript, guide = result
    st.success("Guide ready")
    st.caption(f"Transcript source: {transcript.source} · Language: {transcript.language}"
               + (" · Auto-generated captions" if transcript.generated else ""))
    st.subheader("Your guide")
    st.markdown(guide)
    left, right = st.columns(2)
    with left:
        st.download_button("Download guide", guide, file_name="video-guide.md", mime="text/markdown")
    with right:
        st.download_button("Download transcript", transcript.text, file_name="transcript.txt", mime="text/plain")
    with st.expander("View transcript"):
        st.text(transcript.text)
