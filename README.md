# Video to Guide

Turn a YouTube video's available captions or a local video's speech into a structured Markdown guide. The Streamlit app shows the transcript, generates a summary and key takeaways with Gemini, and lets you download both files.

## Features

- Paste a YouTube watch, Shorts, live, or `youtu.be` link. The app reads available captions (including auto-generated ones); it does not download the YouTube video.
- Upload an MP4, MOV, AVI, or MKV file when captions are unavailable. FFmpeg extracts mono audio, and Whisper Tiny transcribes it locally. The speech model loads only when this path is used.
- Long transcripts are processed in bounded sections before the final guide. If a transcript is too long, the app asks for a shorter source instead of silently dropping the end.
- View or download the Markdown guide and full transcript.

## Run locally

Use Python 3.10 or newer, FFmpeg **and FFprobe** on your PATH, and a Gemini API key. FFmpeg is only needed for local uploads.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set GEMINI_API_KEY in .env
streamlit run app.py
```

Set `GEMINI_MODEL` in `.env` if your account uses a different available Gemini text model. The default is `gemini-3.8-flash`, shown in Google's current SDK examples. The first local transcription downloads `openai/whisper-tiny`; subsequent uses reuse the cached model. A local upload can be up to 250 MB and 45 minutes. The app processes uploaded media in a temporary directory and removes it afterward.

YouTube videos must have accessible captions. Private, restricted, or captionless videos may fail; upload a local copy that you are permitted to use instead. The app sends captions/transcribed text to Gemini to write a guide. Check the result against the original video, especially steps or technical details. Provider usage may be subject to account quotas or charges.

## Tests

Run `python -m unittest discover -s tests -v`. These tests cover URL validation, caption selection, transcript chunking, API orchestration, and local file cleanup without downloading a model or contacting Gemini.

## Configuration

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Required for guide generation. Keep it in the ignored `.env` file or your environment. |
| `GEMINI_MODEL` | Optional Gemini text model override. |
| `FFMPEG_PATH` | Optional full path to FFmpeg when it is not on PATH. FFprobe must also be available. |

The uploaded version accepted only local files, loaded the speech model on every app startup, used a platform-specific FFmpeg path, truncated long transcripts, and displayed API failures through a fragile text check. Those flows have been replaced in this version.
